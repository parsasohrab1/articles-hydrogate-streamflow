"""Chronological, gauge-held-out evaluation for a read-only seven-day discharge forecast.

Forecast origin is t, target t+7 calendar days. Site scale and high-flow threshold
use only 2010-2012 observations; held-out sites never contribute model/calibration
labels. No imputed target or forward-filled observations. Intervals are empirical
split-conformal comparisons, not a guarantee under serial or distribution shift.
"""
from pathlib import Path
import argparse, json, hashlib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, HistGradientBoostingClassifier
from sklearn.metrics import mean_absolute_error
import joblib

H = 7
FIT_END = pd.Timestamp("2017-01-01")
CAL_END = pd.Timestamp("2020-01-01")
FEATURES = ["q0","q1","q2","q3","q7","q14","mean7","mean30","delta3","sin","cos"]
REGIMES = ("rising","falling","stable")

def prepare(path):
    d = pd.read_csv(path, parse_dates=["date"])
    if "approval_status" in d:
        d=d[d.approval_status.astype(str).str.lower().eq("approved")]
    if "unit_of_measure" in d:
        assert set(d.unit_of_measure.dropna()) == {"ft^3/s"}
    q=d.sort_values("date").drop_duplicates("date").set_index("date").streamflow.astype(float)
    q=q.where(q>=0).reindex(pd.date_range("2010-01-01","2024-12-31",freq="D"))
    hist=q.loc[:"2012-12-31"]
    if hist.notna().mean()<.95 or q.notna().mean()<.95:
        return None, {"site":path.name.split(".")[0],"reason":"less than 95% approved history/full-period completeness","rows":int(q.notna().sum())}
    scale=max(float(hist.median()),1.)
    high=float(hist.quantile(.9))
    z=np.log1p(q/scale)
    f=pd.DataFrame(index=q.index)
    for lag in (0,1,2,3,7,14): f[f"q{lag}"]=z.shift(lag)
    f["mean7"]=z.rolling(7).mean(); f["mean30"]=z.rolling(30).mean();f["delta3"]=z-z.shift(3)
    angle=2*np.pi*q.index.dayofyear/365.25
    f["sin"]=np.sin(angle);f["cos"]=np.cos(angle)
    f["target"]=z.shift(-H);f["target_q"]=q.shift(-H);f["persistence"]=q
    # calendar seasonal climatology derived only from initial history, smoothed with
    # +/- 15-day circular day-of-year windows mapped to target date.
    hidx=hist.dropna().index.dayofyear.to_numpy(); hv=hist.dropna().to_numpy()
    clim = np.array([np.median(hv[np.minimum(abs(hidx-i),366-abs(hidx-i))<=15]) for i in range(1,367)])
    f["seasonal"]=clim[(f.index+pd.Timedelta(days=H)).dayofyear-1]
    f["regime"]=np.select([f.delta3>.15,f.delta3<-.15],["rising","falling"],"stable")
    f["target_date"]=f.index+pd.Timedelta(days=H)
    f["scale"]=scale; f["high"]=high; f["site"]=path.name.split(".")[0]
    f=f.dropna().loc["2013-01-01":]
    return f,{"site":path.name.split(".")[0],"approved_rows":int(q.notna().sum()),"scale":scale,"high":high}

def split(f):
    train=f[f.target_date<FIT_END]
    cal=f[(f.index>=FIT_END)&(f.target_date<CAL_END)]
    test=f[f.index>=CAL_END]
    assert train.target_date.max()<cal.index.min() and cal.target_date.max()<test.index.min()
    return train,cal,test

def quantile(scores, alpha=.1):
    scores=np.sort(np.asarray(scores,float)); n=len(scores)
    k=int(np.ceil((n+1)*(1-alpha)))
    if k>n: return float("inf")
    return float(scores[k-1])

def calibrate(cal,pred):
    errors=np.abs(cal.target.to_numpy()-pred)
    return {"pooled":quantile(errors), **{r:quantile(errors[cal.regime.to_numpy()==r]) if (cal.regime==r).sum()>=100 else quantile(errors) for r in REGIMES}}

def interval(pred,scale,radius):
    return np.maximum(0,np.expm1(pred-radius))*scale,np.maximum(0,np.expm1(pred+radius))*scale

def metrics(frame,pred,lo=None,hi=None):
    y=frame.target_q.to_numpy(); scale=frame.scale.to_numpy(); threshold=frame.high.to_numpy()
    actual=y>threshold; alarm=pred>threshold
    out={"n":len(y),"normalized_mae":float(np.mean(np.abs(y-pred)/scale)),
         "mae_ft3s":float(mean_absolute_error(y,pred)),
         "nse":float(1-np.sum((y-pred)**2)/np.sum((y-y.mean())**2)) if np.var(y)>0 else None,
         "high_flow_n":int(actual.sum()),"high_flow_recall":float(alarm[actual].mean()) if actual.any() else None,
         "false_alarm_rate":float(alarm[~actual].mean()) if (~actual).any() else None}
    if lo is not None:
        out.update(coverage=float(((lo<=y)&(y<=hi)).mean()),normalized_width=float(((hi-lo)/scale).mean()),
                   high_flow_coverage=float(((lo<=y)&(y<=hi))[actual].mean()) if actual.any() else None)
    return out

def alarm_threshold(actual,prob,budget=.10):
    neg = np.sort(np.asarray(prob)[~np.asarray(actual,dtype=bool)])
    if not len(neg): raise ValueError("no negative calibration labels")
    # strict greater-than ensures calibration false-positive fraction <= budget
    return float(neg[min(len(neg)-1, int(np.ceil((1-budget)*len(neg)))-1)])

def warning_metrics(frame, alarm):
    y=frame.target_q.to_numpy()>frame.high.to_numpy()
    alarm=np.asarray(alarm,dtype=bool)
    return dict(n=len(y),positive=int(y.sum()),alerts=int(alarm.sum()),
                recall=float(alarm[y].mean()) if y.any() else None,
                false_alarm_rate=float(alarm[~y].mean()) if (~y).any() else None,
                precision=float(y[alarm].mean()) if alarm.any() else None)

def run(root,output):
    output.mkdir(parents=True,exist_ok=True)
    records=[]; sets={"development":[],"external":[]}
    for group,folder in [("development","usgs_daily"),("external","usgs_external")]:
        for p in sorted((root/folder).glob("USGS_*.csv*")):
            f,m=prepare(p);m["group"]=group;records.append(m)
            if f is not None: sets[group].append(split(f))
    if len(sets["development"])<5 or len(sets["external"])<3: raise RuntimeError("insufficient gauges")
    tr=pd.concat([x[0] for x in sets["development"]]); ca=pd.concat([x[1] for x in sets["development"]])
    model=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=15,min_samples_leaf=40,learning_rate=.06,random_state=42,l2_regularization=1).fit(tr[FEATURES],tr.target)
    radii=calibrate(ca,model.predict(ca[FEATURES]))
    classifier=HistGradientBoostingClassifier(max_iter=150,max_leaf_nodes=15,min_samples_leaf=40,learning_rate=.06,random_state=42,l2_regularization=1).fit(tr[FEATURES],tr.target_q>tr.high)
    threshold=alarm_threshold(ca.target_q>ca.high,classifier.predict_proba(ca[FEATURES])[:,1])
    rows=[]; strata=[]; samples=[]; warnings=[]
    for group,gauges in sets.items():
        for _,_,te in gauges:
            p=model.predict(te[FEATURES]); scale=te.scale.to_numpy()
            point=np.maximum(0,np.expm1(p))*scale
            r=np.array([radii[x] for x in te.regime])
            lo,hi=interval(p,scale,r); l0,h0=interval(p,scale,radii["pooled"])
            for name,yp,l,h in [("persistence",te.persistence.to_numpy(),None,None),("seasonal_climatology",te.seasonal.to_numpy(),None,None),("boosted_pooled",point,l0,h0),("boosted_regime",point,lo,hi)]:
                rows.append(dict(group=group,site=te.site.iloc[0],model=name,**metrics(te,yp,l,h)))
            prob=classifier.predict_proba(te[FEATURES])[:,1]
            for name,alarm in [("persistence",te.persistence>te.high),("point_forecast",point>te.high),("calibrated_classifier",prob>threshold)]:
                warnings.append(dict(group=group,site=te.site.iloc[0],model=name,**warning_metrics(te,alarm)))
            for regime in REGIMES:
                mask=te.regime.eq(regime).to_numpy()
                if mask.any():
                    for name,l,h in [("boosted_pooled",l0,h0),("boosted_regime",lo,hi)]:
                        strata.append(dict(group=group,site=te.site.iloc[0],regime=regime,model=name,**metrics(te[mask],point[mask],l[mask],h[mask])))
            samples.append(pd.DataFrame({"site":te.site.to_numpy(),"group":group,"origin":te.index,"target_date":te.target_date.to_numpy(),"actual":te.target_q.to_numpy(),"forecast":point,"lower":lo,"upper":hi,"high_threshold":te.high.to_numpy(),"regime":te.regime.to_numpy(),"alert_probability":prob,"advisory_alert":prob>threshold}))
    df=pd.DataFrame(rows); df.to_csv(output/"per_gauge.csv",index=False);pd.DataFrame(strata).to_csv(output/"per_regime.csv",index=False)
    pd.concat(samples).to_csv(output/"replay.csv",index=False)
    warning_df=pd.DataFrame(warnings); warning_df.to_csv(output/"warning_by_gauge.csv",index=False)
    artifact=output/"model.joblib";joblib.dump({"model":model,"classifier":classifier,"warning_threshold":threshold,"features":FEATURES,"radii":radii,"horizon":H,"site_reference":records},artifact,compress=3)
    summary=df.groupby(["group","model"]).median(numeric_only=True).reset_index().to_dict("records")
    result={"site_records":records,"development_gauges":len(sets["development"]),"external_gauges":len(sets["external"]),
            "train_rows":len(tr),"calibration_rows":len(ca),"test_rows":int(sum(len(x[2]) for g in sets.values() for x in g)),
            "train_target_max":str(tr.target_date.max()),"calibration_target_max":str(ca.target_date.max()),
            "radii":radii,"warning_threshold":threshold,"warnings_median_by_gauge":warning_df.groupby(["group","model"]).median(numeric_only=True).reset_index().to_dict("records"),"median_per_gauge":summary,"model_sha256":hashlib.sha256(artifact.read_bytes()).hexdigest(),
            "limitations":["External means gauge-held-out relative to this fit; overlap with the separate 120-gauge paper has not been verified.","No meteorological forcing, no independent operator review; not a TRL5 or real-time warning claim.","Serial dependence and distribution shift invalidate unconditional finite-sample exchangeability guarantees."]}
    (output/"summary.json").write_text(json.dumps(result,indent=2,default=str))
    print(df.groupby(["group","model"])[["normalized_mae","nse","coverage","normalized_width","high_flow_recall","false_alarm_rate"]].median().to_string())
    print(warning_df.groupby(["group","model"])[["recall","false_alarm_rate","precision"]].median().to_string())
    print(json.dumps({k:result[k] for k in ["development_gauges","external_gauges","train_rows","calibration_rows","test_rows","radii"]},indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,default=Path("data/real"));p.add_argument("--out",type=Path,default=Path("results/external_replay"));a=p.parse_args();run(a.data,a.out)

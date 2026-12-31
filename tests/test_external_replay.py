import numpy as np
import pandas as pd
from hydrogate.external_replay import split, quantile, interval, alarm_threshold, warning_metrics

def test_purge_target_calendar_at_boundaries():
    idx=pd.date_range("2015-01-01","2021-01-01")
    f=pd.DataFrame({"target_date":idx+pd.Timedelta(days=7)},index=idx)
    tr,ca,te=split(f)
    assert tr.target_date.max()<ca.index.min()
    assert ca.target_date.max()<te.index.min()

def test_finite_sample_quantile():
    assert quantile(np.arange(1,11),.2)==9
    assert np.isinf(quantile([1,2],.1))

def test_interval_positive_and_ordered():
    lo,hi=interval(np.array([0.,1.]),np.array([10.,20.]),.5)
    assert (lo>=0).all() and (hi>=lo).all()

def test_alarm_calibration_budget_including_ties():
    actual=np.array([False]*10+[True]*2)
    p=np.array([.01,.02,.03,.04,.05,.06,.07,.08,.09,.10,.9,.95])
    threshold=alarm_threshold(actual,p)
    assert (p[~actual]>threshold).mean()<=.10

def test_warning_metrics_denominators():
    f=pd.DataFrame({"target_q":[0,3,5,0],"high":[2]*4})
    m=warning_metrics(f,[False,True,False,True])
    assert m["recall"]==.5 and m["false_alarm_rate"]==.5

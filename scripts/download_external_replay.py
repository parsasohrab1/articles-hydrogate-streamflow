"""Re-download the external gauge snapshot from USGS; do not overwrite a frozen
benchmark without recording a new manifest. Usage: python scripts/download_external_replay.py.
"""
from pathlib import Path
import gzip,hashlib,json
from datetime import datetime,timezone
from download_usgs_daily import fetch_station
SITES=("01573560","01013500","02177000","02358000","09380000","11447650")
def main():
    out=Path("data/real/usgs_external_refresh");out.mkdir(parents=True,exist_ok=True)
    records=[]
    for site in SITES:
        frame,metadata=fetch_station("USGS-"+site,"2010-01-01","2024-12-31",None)
        raw=frame.to_csv(index=False).encode()
        cols=["date","streamflow","approval_status","unit_of_measure"]
        compact=frame[cols].to_csv(index=False).encode()
        name=f"USGS_{site}.csv.gz"; compressed=gzip.compress(compact,mtime=0)
        (out/name).write_bytes(compressed)
        metadata.update(file=name,raw_csv_sha256=hashlib.sha256(raw).hexdigest(),
                        csv_sha256=hashlib.sha256(compact).hexdigest(),sha256=hashlib.sha256(compressed).hexdigest(),committed_columns=cols)
        records.append(metadata)
    (out/"manifest.json").write_text(json.dumps({"source":"https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items","retrieved":datetime.now(timezone.utc).isoformat(),"stations":records},indent=2))
if __name__=="__main__":main()

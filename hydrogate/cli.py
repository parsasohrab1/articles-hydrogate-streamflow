"""python -m hydrogate usgs data/usgs --out results/usgs   |   python -m hydrogate csv station.csv --out results/station"""

import argparse
import json

from .evaluate import run_csv, run_usgs


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hydrogate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("usgs")
    u.add_argument("data_dir")
    u.add_argument("--out", default="results/usgs")
    c = sub.add_parser("csv")
    c.add_argument("path")
    c.add_argument("--out", default="results/csv")
    for p in (u, c):
        p.add_argument("--split", default="2015-01-01")
        p.add_argument("--horizon", type=int, default=7)
    a = ap.parse_args(argv)
    kw = {"split_date": a.split, "horizon": a.horizon}
    if a.cmd == "usgs":
        run_usgs(a.data_dir, a.out, **kw)
        print(open(f"{a.out}/report.txt", encoding="utf8").read())
    else:
        print(json.dumps(run_csv(a.path, a.out, **kw), indent=1))


if __name__ == "__main__":
    main()

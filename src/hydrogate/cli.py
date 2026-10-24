import argparse
import pathlib

from . import benchmark, data


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hydrogate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="compare persistence, global, hard-gated and soft-gated models")
    r.add_argument("--csv", nargs="*", help="station CSVs with columns date,streamflow (default: synthetic stations)")
    r.add_argument("--stations", type=int, default=5)
    r.add_argument("--years", type=int, default=4)
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--out", default="results")
    a = ap.parse_args(argv)
    st = {pathlib.Path(p).stem: data.load_csv(p) for p in a.csv} if a.csv else data.synthetic_stations(a.stations, 365 * a.years, a.seed)
    t, s, v = benchmark.run(st)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / "per_station.csv", index=False)
    s.to_csv(out / "summary.csv")
    v.to_csv(out / "verdict.csv")
    print(s.round(3).to_string())
    print(v.to_string())
    print(benchmark.report(s, v))


if __name__ == "__main__":
    main()

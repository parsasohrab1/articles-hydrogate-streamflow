#!/usr/bin/env python3
"""Download reproducible daily mean streamflow records from the modern USGS Water Data OGC API.

USGS parameter 00060 is discharge; statistic 00003 is daily mean.
Outputs one CSV per gauge and a manifest containing request provenance and quality notes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

import pandas as pd

BASE = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items"
SITES = {
    "USGS-01491000": "Delaware River at Trenton, New Jersey",
    "USGS-01646500": "Potomac River at Point of Rocks, Maryland",
    "USGS-05587450": "Mississippi River at St. Louis, Missouri",
    "USGS-02035000": "James River at Cartersville, Virginia",
    "USGS-03353000": "Wabash River at Lafayette, Indiana",
    "USGS-07020500": "Current River at Van Buren, Missouri",
    "USGS-06765500": "Platte River at Louisville, Nebraska",
    "USGS-01100000": "Connecticut River at Montague City, Massachusetts",
}


def _get_json(url: str, api_key: str | None, retries: int = 4) -> dict:
    headers = {
        "Accept": "application/geo+json, application/json",
        "User-Agent": "HydroGate-reproducible-research/0.1 (USGS daily mean discharge)",
    }
    if api_key:
        headers["X-Api-Key"] = api_key

    for attempt in range(retries):
        try:
            request = Request(url, headers=headers)
            with urlopen(request, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 429 or 500 <= exc.code < 600:
                if attempt + 1 == retries:
                    raise
                delay = min(60, 2 ** (attempt + 1))
                time.sleep(delay)
                continue
            raise
        except (URLError, TimeoutError):
            if attempt + 1 == retries:
                raise
            time.sleep(min(60, 2 ** (attempt + 1)))
    raise RuntimeError(f"Unable to retrieve {url}")


def fetch_station(site_id: str, start: str, end: str, api_key: str | None) -> tuple[pd.DataFrame, dict]:
    params = {
        "f": "json",
        "limit": 10000,
        "monitoring_location_id": site_id,
        "parameter_code": "00060",
        "statistic_id": "00003",
        "time": f"{start}T00:00:00Z/{end}T23:59:59Z",
    }
    next_url = BASE + "?" + urlencode(params)
    seen_urls: set[str] = set()
    rows: list[dict] = []
    matched = None
    page_count = 0

    while next_url:
        if next_url in seen_urls:
            raise RuntimeError(f"Pagination loop detected for {site_id}")
        parsed = urlparse(next_url)
        if parsed.scheme != "https" or parsed.netloc != "api.waterdata.usgs.gov":
            raise RuntimeError(f"Unexpected pagination host for {site_id}: {next_url}")
        seen_urls.add(next_url)
        payload = _get_json(next_url, api_key)
        page_count += 1
        matched = payload.get("numberMatched", matched)

        for feature in payload.get("features", []):
            prop = feature.get("properties") or {}
            value = prop.get("value")
            try:
                q = float(value)
            except (TypeError, ValueError):
                continue
            if q < 0:
                continue
            approval = prop.get("approval_status", prop.get("approvals_status"))
            if isinstance(approval, list):
                approval = ";".join(str(x) for x in approval)
            rows.append({
                "date": prop.get("time"),
                "streamflow": q,
                "site_id": prop.get("monitoring_location_id", site_id),
                "parameter_code": prop.get("parameter_code"),
                "statistic_id": prop.get("statistic_id"),
                "unit_of_measure": prop.get("unit_of_measure"),
                "approval_status": approval or "not_reported",
                "qualifier": prop.get("qualifier"),
                "last_modified": prop.get("last_modified"),
                "time_series_id": prop.get("time_series_id", prop.get("timeseries_id")),
            })

        next_link = next(
            (link.get("href") for link in payload.get("links", []) if link.get("rel") == "next"),
            None,
        )
        next_url = next_link
        if page_count > 100:
            raise RuntimeError(f"Unexpectedly large pagination count for {site_id}")

    if not rows:
        raise RuntimeError(f"No daily mean discharge observations returned for {site_id}")

    frame = pd.DataFrame(rows)
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce", utc=True).dt.tz_convert(None)
    frame = frame.dropna(subset=["date", "streamflow"])
    frame = frame.sort_values(
        ["date", "approval_status", "last_modified"],
        ascending=[True, True, True],
        kind="stable",
    )
    # Multiple time series can exist at one location. Prefer the latest approved
    # observation deterministically, while keeping the selected series metadata.
    frame["_approved"] = frame["approval_status"].astype(str).str.lower().str.contains("approved")
    frame = (
        frame.sort_values(["date", "_approved", "last_modified"], kind="stable")
        .drop_duplicates("date", keep="last")
        .drop(columns=["_approved"])
        .reset_index(drop=True)
    )
    units = sorted(set(frame["unit_of_measure"].dropna().astype(str)))
    if len(units) > 1:
        raise RuntimeError(f"Mixed units for {site_id}: {units}")

    info = {
        "site_id": site_id,
        "site_name": SITES.get(site_id, site_id),
        "requested_start": start,
        "requested_end": end,
        "parameter_code": "00060",
        "statistic_id": "00003",
        "unit_of_measure": units[0] if units else "unknown",
        "number_matched_api": matched,
        "number_downloaded_deduplicated": int(len(frame)),
        "number_pages": page_count,
        "first_observation": frame["date"].min().date().isoformat(),
        "last_observation": frame["date"].max().date().isoformat(),
        "approved_observations": int(frame["approval_status"].astype(str).str.lower().str.contains("approved").sum()),
        "provisional_or_other_observations": int((~frame["approval_status"].astype(str).str.lower().str.contains("approved")).sum()),
        "time_series_ids": sorted(set(frame["time_series_id"].dropna().astype(str))),
    }
    return frame, info


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="2010-01-01")
    parser.add_argument("--end", default="2024-12-31")
    parser.add_argument("--out", default="data/real/usgs_daily")
    parser.add_argument("--min-days", type=int, default=1800)
    parser.add_argument("--min-stations", type=int, default=5)
    parser.add_argument("--sites", nargs="*", default=list(SITES))
    args = parser.parse_args(argv)

    start = datetime.strptime(args.start, "%Y-%m-%d").date()
    end = datetime.strptime(args.end, "%Y-%m-%d").date()
    if start >= end:
        parser.error("--start must precede --end")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    api_key = os.getenv("USGS_API_KEY")

    manifest = {
        "dataset": "USGS Daily Values — mean discharge",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "api_base": BASE,
        "api_documentation": "https://api.waterdata.usgs.gov/docs/ogcapi/",
        "parameter_code": "00060",
        "statistic_id": "00003",
        "date_range_requested": [args.start, args.end],
        "approval_policy": "Approved and provisional rows are retained; approval_status is included for filtering/robustness checks.",
        "source_note": "USGS public water observations; values are subject to revision where approval_status is Provisional. No synthetic observations are mixed into this directory.",
        "stations": [],
        "failed_stations": [],
    }

    for site_id in args.sites:
        try:
            frame, info = fetch_station(site_id, args.start, args.end, api_key)
            if len(frame) < args.min_days:
                raise RuntimeError(f"Only {len(frame)} valid daily observations (< min-days={args.min_days})")
            path = out / f"{site_id.replace('-', '_')}.csv"
            frame[["date", "streamflow", "approval_status", "unit_of_measure", "qualifier", "last_modified"]].to_csv(path, index=False)
            info["file"] = path.name
            manifest["stations"].append(info)
            print(f"{site_id}: {len(frame)} rows, {info['first_observation']} to {info['last_observation']} -> {path}")
        except Exception as exc:
            manifest["failed_stations"].append({"site_id": site_id, "error": str(exc)})
            print(f"WARNING: {site_id}: {exc}", file=sys.stderr)

    manifest_path = out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Downloaded {len(manifest['stations'])} qualifying stations; failures={len(manifest['failed_stations'])}.")
    if len(manifest["stations"]) < args.min_stations:
        raise RuntimeError(
            f"Need at least {args.min_stations} stations for the planned multi-gauge evaluation; "
            f"obtained {len(manifest['stations'])}."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

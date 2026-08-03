#!/usr/bin/env python3
"""Small, dependency-free command-line client for the NES-LTER API."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

BASE_URL = os.environ.get("NES_LTER_API_BASE_URL", "https://nes-lter-api.whoi.edu").rstrip("/")
SEASONS = {
    "winter": {12, 1, 2},
    "spring": {3, 4, 5},
    "summer": {6, 7, 8},
    "fall": {9, 10, 11},
    "autumn": {9, 10, 11},
}
ALIASES = {
    "oxygen": ["sbox0mm_kg", "sbox1mm_kg"],
    "dissolved oxygen": ["sbox0mm_kg", "sbox1mm_kg"],
    "o2": ["sbox0mm_kg", "sbox1mm_kg"],
    "temperature": ["t090c", "t190c", "potemp090c", "potemp190c"],
    "temp": ["t090c", "t190c", "potemp090c", "potemp190c"],
    "salinity": ["sal00", "sal11"],
    "sal": ["sal00", "sal11"],
    "density": ["sigma_00", "sigma_11"],
    "fluorescence": ["fleco_afl"],
    "par": ["par"],
    "transmissometer": ["cstartr0", "cstarat0"],
}
DATASETS = {
    "underway": "/api/underway/{cruise}.csv",
    "bottles": "/api/ctd/bottles/{cruise}.csv",
    "bottle_summary": "/api/ctd/bottle_summary/{cruise}.csv",
    "nutrients": "/api/nut/{cruise}.csv",
    "hplc": "/api/hplc/{cruise}.csv",
    "chlorophyll": "/api/chl/{cruise}.csv",
    "events": "/api/events/{cruise}.csv",
    "event_history": "/api/events/history/{cruise}",
}


def source(path: str) -> dict[str, str]:
    return {"source_url": f"{BASE_URL}{path}", "retrieved_at": datetime.now(timezone.utc).isoformat()}


def request(path: str) -> str:
    req = Request(f"{BASE_URL}{path}", headers={"User-Agent": "awesome-data-skills/nes-lter-data"})
    try:
        with urlopen(req, timeout=60) as response:
            return response.read().decode("utf-8")
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"NES-LTER request failed for {path}: {exc}") from exc


def get_json(path: str):
    return json.loads(request(path))


def get_json_or_text(path: str):
    text = request(path)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw": text, "columns": [line.strip() for line in text.splitlines() if line.strip()]}


def get_csv(path: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(request(path))))


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def in_season(value: str | None, year: int, season: str | None) -> bool:
    dt = parse_time(value)
    if dt is None:
        return False
    if not season:
        return dt.year == year
    if season.lower() not in SEASONS:
        raise ValueError("season must be winter, spring, summer, fall, or autumn")
    if season.lower() == "winter":
        return (dt.year == year and dt.month in {1, 2}) or (dt.year == year - 1 and dt.month == 12)
    return dt.year == year and dt.month in SEASONS[season.lower()]


def number(value):
    try:
        number_value = float(value)
        return None if math.isnan(number_value) else number_value
    except (TypeError, ValueError):
        return None


def page(rows: list[dict], offset: int, limit: int) -> tuple[list[dict], bool]:
    offset = max(0, offset)
    limit = max(1, min(limit, 10_000))
    selected = rows[offset : offset + limit]
    return selected, len(rows) > offset + len(selected)


def cruises(year: int, season: str | None, cruise_type: str | None) -> dict:
    path = "/api/ctd/cruises/all"
    records = []
    for record in get_json(path):
        if not in_season(record.get("start_time"), year, season):
            continue
        if cruise_type and record.get("type", "").lower() != cruise_type.lower():
            continue
        records.append(record)
    return {"year": year, "season": season, "cruise_type": cruise_type, "count": len(records), "cruises": records, **source(path)}


def cast_rows(cruise: str, station: str | None, distance: float) -> tuple[str, list[dict]]:
    path = f"/api/ctd/metadata/{quote(cruise, safe='')}.csv"
    rows = []
    for row in get_csv(path):
        nearest = (row.get("nearest_station") or "").upper()
        row_distance = number(row.get("distance_km"))
        if station and (nearest != station.upper() or (row_distance is not None and row_distance > distance)):
            continue
        rows.append({**row, "distance_km": row_distance})
    return path, rows


def casts(args) -> dict:
    path, rows = cast_rows(args.cruise, args.station, args.max_distance_km)
    selected, more = page(rows, args.offset, args.limit)
    return {"cruise": args.cruise, "offset": args.offset, "limit": args.limit, "has_more": more, "count": len(selected), "casts": selected, **source(path)}


def profile(cruise: str, cast: str, variable: str, include_points: bool, depth_min: float | None, depth_max: float | None) -> dict:
    path = f"/api/ctd/cast/{quote(cruise, safe='')}/{quote(str(cast), safe='')}.csv"
    rows = get_csv(path)
    if not rows:
        return {"cruise": cruise, "cast": str(cast), "point_count": 0, "points": [], **source(path)}
    headers = list(rows[0])
    candidates = ALIASES.get(variable.lower(), [variable])
    column = next((candidate for candidate in candidates if candidate in headers), None)
    if column is None:
        raise ValueError(f"variable {variable!r} not found; available columns include {', '.join(headers[:80])}")
    depth_column = "depsm" if "depsm" in headers else "prdm"
    points = []
    for row in rows:
        depth, value = number(row.get(depth_column)), number(row.get(column))
        if depth is not None and value is not None and (depth_min is None or depth >= depth_min) and (depth_max is None or depth <= depth_max):
            points.append({"depth_m": depth, column: value, "date": row.get("date")})
    depths = [point["depth_m"] for point in points]
    values = [point[column] for point in points]
    result = {"cruise": cruise, "cast": str(cast), "variable_requested": variable, "value_column": column, "depth_column": depth_column, "units_note": "Confirm units from the cruise variable schema; oxygen sbox*mm_kg is commonly mmol/kg and temperature t*c is commonly degrees C.", "point_count": len(points), "depth_range_m": [min(depths), max(depths)] if depths else None, "value_range": [min(values), max(values)] if values else None, **source(path)}
    result["points"] = points if include_points else None
    return result


def query_ctd(args) -> dict:
    if not args.cruise and args.year is None:
        raise ValueError("provide --cruise or --year")
    cruise_records = [{"name": args.cruise}] if args.cruise else cruises(args.year, args.season, args.cruise_type)["cruises"]
    targets = []
    for cruise in cruise_records:
        _, rows = cast_rows(cruise["name"], args.station, args.max_distance_km)
        for row in rows:
            targets.append((cruise["name"], row))
    targets = targets[: max(1, min(args.limit, 1000))]
    profiles = [profile(name, row["cast"], args.variable, args.include_points, args.depth_min, args.depth_max) for name, row in targets]
    for result, (_, row) in zip(profiles, targets):
        result["station_match"] = row
    return {"station": args.station.upper() if args.station else None, "variable": args.variable, "year": args.year, "season": args.season, "profile_count": len(profiles), "profiles": profiles, **source("/api/ctd/cast/{cruise}/{cast}.csv")}


def rows(args) -> dict:
    dataset = args.dataset.lower()
    if dataset not in DATASETS:
        raise ValueError(f"dataset must be one of: {', '.join(sorted(DATASETS))}")
    path = DATASETS[dataset].format(cruise=quote(args.cruise, safe=""))
    raw = get_json(path) if dataset == "event_history" else get_csv(path)
    records = raw if isinstance(raw, list) else [raw]
    filtered = []
    for row in records:
        text = " ".join(str(value) for value in row.values()).lower()
        timestamp = next((parse_time(row.get(key)) for key in ("date", "datetime", "timestamp", "time") if row.get(key)), None)
        start, end = parse_time(args.start_time), parse_time(args.end_time)
        if args.station and args.station.lower() not in text:
            continue
        if args.variable and args.variable.lower() not in text:
            continue
        if start and timestamp and timestamp < start:
            continue
        if end and timestamp and timestamp > end:
            continue
        filtered.append(row)
    selected, more = page(filtered, args.offset, args.limit)
    return {"dataset": dataset, "cruise": args.cruise, "offset": args.offset, "limit": args.limit, "has_more": more, "count": len(selected), "rows": selected, **source(path)}


def schema(args) -> dict:
    if args.dataset == "ctd":
        path = f"/api/ctd/casts/{quote(args.cruise, safe='')}.csv"
        records = get_csv(path)
    elif args.dataset == "underway":
        path = f"/api/underway/get_column_headers/{quote(args.cruise, safe='')}"
        value = get_json_or_text(path)
        return {"dataset": args.dataset, "cruise": args.cruise, "schema": value, **source(path)}
    else:
        if args.dataset not in DATASETS:
            raise ValueError(f"unknown dataset {args.dataset!r}")
        path = DATASETS[args.dataset].format(cruise=quote(args.cruise, safe=""))
        records = get_json(path) if args.dataset == "event_history" else get_csv(path)
    records = records if isinstance(records, list) else [records]
    return {"dataset": args.dataset, "cruise": args.cruise, "columns": list(records[0]) if records and records[0] else [], "example": records[0] if records else {}, **source(path)}


def resolve_variable(args) -> dict:
    candidates = ALIASES.get(args.name.lower(), [args.name])
    available = []
    if args.cruise:
        details = schema(argparse.Namespace(dataset=args.dataset, cruise=args.cruise))
        available = details.get("columns", [])
    return {"requested": args.name, "candidates": candidates, "available_matches": [candidate for candidate in candidates if candidate in available], "dataset": args.dataset}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Query the NES-LTER API and print JSON")
    parser.add_argument("--base-url", default=None, help="API base URL; defaults to NES_LTER_API_BASE_URL or the public API")
    sub = parser.add_subparsers(dest="command", required=True)
    stations = sub.add_parser("stations", help="list standard stations")
    stations.set_defaults(func=lambda args: {"count": len((records := get_csv("/api/stations/file.csv"))), "stations": records, **source("/api/stations/file.csv")})
    p = sub.add_parser("cruises", help="find cruises")
    p.add_argument("--year", type=int, required=True); p.add_argument("--season"); p.add_argument("--cruise-type", default="NES-LTER"); p.set_defaults(func=lambda a: cruises(a.year, a.season, a.cruise_type))
    p = sub.add_parser("casts", help="list casts for a cruise")
    p.add_argument("cruise"); p.add_argument("--station"); p.add_argument("--max-distance-km", type=float, default=3.0); p.add_argument("--offset", type=int, default=0); p.add_argument("--limit", type=int, default=100); p.set_defaults(func=casts)
    p = sub.add_parser("profile", help="get one CTD profile")
    p.add_argument("cruise"); p.add_argument("cast"); p.add_argument("--variable", default="oxygen"); p.add_argument("--include-points", action="store_true"); p.add_argument("--depth-min", type=float); p.add_argument("--depth-max", type=float); p.set_defaults(func=lambda a: profile(a.cruise, a.cast, a.variable, a.include_points, a.depth_min, a.depth_max))
    p = sub.add_parser("query-ctd", help="query CTD profiles")
    p.add_argument("--station"); p.add_argument("--variable", default="oxygen"); p.add_argument("--year", type=int); p.add_argument("--season"); p.add_argument("--cruise"); p.add_argument("--cruise-type", default="NES-LTER"); p.add_argument("--max-distance-km", type=float, default=3.0); p.add_argument("--include-points", action="store_true"); p.add_argument("--depth-min", type=float); p.add_argument("--depth-max", type=float); p.add_argument("--limit", type=int, default=100); p.set_defaults(func=query_ctd)
    p = sub.add_parser("rows", help="list filtered cruise dataset rows")
    p.add_argument("dataset", choices=sorted(DATASETS)); p.add_argument("cruise"); p.add_argument("--station"); p.add_argument("--variable"); p.add_argument("--start-time"); p.add_argument("--end-time"); p.add_argument("--offset", type=int, default=0); p.add_argument("--limit", type=int, default=500); p.set_defaults(func=rows)
    p = sub.add_parser("schema", help="inspect a cruise dataset schema")
    p.add_argument("dataset", choices=["ctd", *sorted(DATASETS)]); p.add_argument("cruise"); p.set_defaults(func=schema)
    p = sub.add_parser("track", help="get a cruise track URL")
    p.add_argument("cruise"); p.set_defaults(func=lambda a: {"cruise": a.cruise, "track_url": f"{BASE_URL}/cruise/{quote(a.cruise, safe='')}/track/", **source(f"/cruise/{quote(a.cruise, safe='')}/track/")})
    p = sub.add_parser("resolve-variable", help="resolve a friendly variable name")
    p.add_argument("name"); p.add_argument("--cruise"); p.add_argument("--dataset", default="ctd"); p.set_defaults(func=resolve_variable)
    return parser


def main() -> int:
    global BASE_URL
    args = build_parser().parse_args()
    if args.base_url:
        BASE_URL = args.base_url.rstrip("/")
    try:
        result = args.func(args)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (RuntimeError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

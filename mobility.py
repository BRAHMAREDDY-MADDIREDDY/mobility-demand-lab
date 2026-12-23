"""Civil intercity mobility analytics with fictional aggregate counts."""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

MODES = frozenset({"rail", "road", "air"})
CITY_FIELDS = ("city_id", "name", "latitude", "longitude")
TRIP_FIELDS = ("month", "origin", "destination", "mode", "trips")


def rows(path, fields):
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != fields:
            raise ValueError(f"{path}: expected columns {', '.join(fields)}")
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f"{path}:{line}: incomplete or extra fields")
            yield line, {k: v.strip() for k, v in row.items()}


def load_cities(path):
    cities = {}
    for line, row in rows(path, CITY_FIELDS):
        key = row["city_id"]
        try:
            lat, lon = float(row["latitude"]), float(row["longitude"])
        except ValueError as exc:
            raise ValueError(f"{path}:{line}: invalid coordinates") from exc
        if key in cities:
            raise ValueError(f"{path}:{line}: duplicate city {key}")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError(f"{path}:{line}: coordinates out of range")
        cities[key] = (row["name"], lat, lon)
    if not cities:
        raise ValueError(f"{path}: no cities")
    return cities


def load_counts(path, cities):
    counts = {}
    for line, row in rows(path, TRIP_FIELDS):
        month, origin, destination, mode, count = (row[k] for k in TRIP_FIELDS)
        try:
            if date.fromisoformat(month + "-01").isoformat()[:7] != month:
                raise ValueError
        except ValueError as exc:
            raise ValueError(f"{path}:{line}: month must be YYYY-MM") from exc
        if origin not in cities or destination not in cities:
            raise ValueError(f"{path}:{line}: unknown city")
        if origin == destination:
            raise ValueError(f"{path}:{line}: origin equals destination")
        if mode not in MODES:
            raise ValueError(f"{path}:{line}: unsupported mode {mode}")
        if not count.isascii() or not count.isdigit():
            raise ValueError(f"{path}:{line}: trips must be a nonnegative integer")
        key = (month, origin, destination, mode)
        if key in counts:
            raise ValueError(f"{path}:{line}: duplicate aggregate grain {key}")
        counts[key] = int(count)
    if not counts:
        raise ValueError(f"{path}: no count records")
    return counts


def distance_km(city_a, city_b):
    """Great-circle city-center distance, not actual route or flight distance."""
    _, lat1, lon1 = city_a
    _, lat2, lon2 = city_b
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi, dlambda = phi2 - phi1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    return 6371.0088 * 2 * math.asin(math.sqrt(max(0.0, min(1.0, a))))


def summarize(cities, counts, month=None):
    """Group directed OD pairs; missing modes are unknown, not observed zeros."""
    grouped = defaultdict(dict)
    for (period, origin, destination, mode), count in counts.items():
        if month is None or month == period:
            grouped[(period, origin, destination)][mode] = count
    if not grouped:
        raise ValueError(f"no records for requested month: {month}")
    output = []
    for (period, origin, destination), values in sorted(grouped.items()):
        total = sum(values.values())
        complete = set(values) == MODES
        # A partial denominator cannot represent total travel across all modes.
        shares = {mode: (round(values[mode] / total, 6)
                         if complete and total else None) for mode in sorted(MODES)}
        output.append({
            "month": period, "origin": origin, "destination": destination,
            "origin_name": cities[origin][0], "destination_name": cities[destination][0],
            "distance_km": round(distance_km(cities[origin], cities[destination]), 2),
            "observed_trips": total,
            "mode_counts": {mode: values.get(mode) for mode in sorted(MODES)},
            "mode_shares": shares,
            "coverage": "complete" if complete else "partial",
        })
    return output


def main(argv=None):
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cities", type=Path, default=base / "data/cities.csv")
    parser.add_argument("--counts", type=Path, default=base / "data/counts.csv")
    parser.add_argument("--month", help="Filter exactly one observed YYYY-MM month")
    parser.add_argument("--output", type=Path, help="Write JSON instead of printing it")
    args = parser.parse_args(argv)
    try:
        cities = load_cities(args.cities)
        counts = load_counts(args.counts, cities)
        result = summarize(cities, counts, args.month)
        text = json.dumps({"source": "synthetic aggregate counts", "routes": result}, indent=2) + "\n"
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
    except (ValueError, OSError) as exc:
        print(f"data error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

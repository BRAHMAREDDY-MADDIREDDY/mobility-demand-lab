# Mobility Demand Lab

[![Python CI](https://github.com/BRAHMAREDDY-MADDIREDDY/mobility-demand-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/BRAHMAREDDY-MADDIREDDY/mobility-demand-lab/actions/workflows/ci.yml)

A small, reproducible **civil regional mobility analytics** portfolio prototype. It transforms fictional monthly, aggregate intercity trips into directed origin–destination summaries, estimates great-circle distances, and computes mode shares only when coverage is complete. It illustrates the data-engineering and analytical concepts behind a regional travel-demand study.

**Provenance:** This learning prototype was implemented with AI assistance for Brahma Reddy Maddireddy's portfolio and practice. All city names, coordinates and trip counts are invented solely for the demonstration. It is not affiliated with any employer, contains no actual mobility data or personal location records, and is not a production or predictive model.

## Run locally

Requires Python 3.11+ (standard library only). From the repository directory:

```bash
python mobility.py
python mobility.py --month 2026-01
python mobility.py --month 2026-02 --output output.json
python -m unittest discover -s tests -v
```

The optional `--cities` and `--counts` arguments accept custom CSVs with the documented schemas. The command exits with status 2 and a diagnostic on invalid input; successful output is deterministic.

## Data flow

1. **City dimension**: `city_id,name,latitude,longitude`; unique IDs, finite valid coordinates.
2. **Monthly OD fact**: `month,origin,destination,mode,trips`; integer nonnegative count at exactly one month/origin/destination/mode grain. Known cities, valid month, unique directed grain, and supported modes (`road`, `rail`, `air`) required.
3. **Aggregate** each month and directed OD pair, keeping reverse journeys separate. Straight-line distance uses the haversine formula with Earth radius 6,371.0088 km.
4. **Coverage and share**: if all three categories are present and total is positive, divide each count by the total. If any category is absent, mark coverage partial and leave all shares null rather than assuming unobserved values are zero. With an explicit all-zero total, shares are also undefined.
5. **Export** structured JSON for downstream analysis or dashboards.

### Verified example results

For January 2026:

| Direction | Straight-line km | Observed trips | Air share | Rail share | Road share | Coverage |
|---|---:|---:|---:|---:|---:|---|
| A → B | 272.35 | 1000 | 10% | 54% | 36% | Complete |
| A → C | 341.21 | 1000 | 25% | 25% | 50% | Complete |
| B → A | 272.35 | 1000 | 10% | 63% | 27% | Complete |
| C → B | 369.34 | 500 | — | — | — | Partial |

The figures are fictional, not market estimates. Locally tested with Python 3.12: 15 tests pass, including deterministic CLI output and deliberate input failures. The initial GitHub Actions run passed for Python 3.11/3.12: [run 51368360261](https://github.com/BRAHMAREDDY-MADDIREDDY/mobility-demand-lab/actions/runs/51368360261). Fractional shares are rounded independently; their rounded total can differ slightly from one.

## Limitations and real-world extensions

- Data are already aggregate counts, not GPS observations; no device-level tracking, sampling/weighting, individual inference or mode classification is implemented.
- Great-circle distance is not travel distance or travel time. Mode categories are assumed known, mutually exclusive, and exhaustive only under this synthetic schema.
- The demo cannot estimate real demand, extrapolate representative shares, or establish commercial viability. Real workflows would require permitted representative aggregate data, an audited schema, a documented sampling method, independent validation and privacy review.
- A distributed dataset could use Spark DataFrames with deduplication/uniqueness checks, groupBy and conditional aggregation. A governed dashboard could visualize volume, distance bands and missing-data flags. Neither Spark nor dashboard deployment is implemented here.

Start the hands-on practice in [INTERVIEW.md](INTERVIEW.md).

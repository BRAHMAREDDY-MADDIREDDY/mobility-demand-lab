# Hands-on walkthrough

## 35–45 minute exercise

1. Run `python mobility.py --month 2026-01`. Inspect the JSON for A → B: road=360, rail=540, air=100; manually compute 540/1000 = 0.54. Compare B → A and explain why those two records must not be merged.
2. In a **copy** of data/counts.csv, change the A → B January rail count from 540 to 640. Run `python mobility.py --counts YOUR_COPY.csv --month 2026-01`. Before running, predict the new denominator (1100) and rail share (640/1100 ≈ 58.18%). Explain the difference.
3. Append an exact duplicate monthly OD/mode row to the copy and run again. Expect exit code 2 and duplicate-grain diagnostic. Remove it. Explain how blindly summing duplicate ingestion events could inflate a KPI.
4. Inspect C → B: missing aircraft count is not evidence that aircraft travel was zero. Add an explicit synthetic `2026-01,C,B,air,0` to the copy. Predict coverage and shares (500 total; air=0, rail=60%, road=40%), then verify. Restore the original input.
5. Run `python -m unittest discover -s tests -v`. Write one extra test with invalid CSV header or fractional trips and verify the failure is handled.
6. Explain what you would change for a large Spark table: validate inputs and fact keys; use city dimensions to enrich; group by month, origin, destination; count modes (coverage); compute shares only with valid denominators; publish aggregate summaries, not raw GPS data.

## Interview questions

- **What is the grain?** One monthly count per directed origin, destination and travel mode; those four fields uniquely identify a record.
- **How would you prevent duplicate counts?** Reject duplicate aggregate keys here and reconcile conflicting records at ingestion rather than arbitrarily selecting one. In a batch pipeline, use deterministic upsert with source version and auditable deduplication.
- **Why haversine?** Latitude and longitude describe positions on a curved surface; straight-line great-circle distance is useful for coarse regional comparisons but not road or flight route length.
- **What does null share mean?** Missing coverage or zero denominator. It is not zero demand. Retaining null makes uncertainty visible to downstream analysts.
- **Can you infer a market opportunity from these values?** No, these are invented inputs. Real data would need coverage, population weighting, uncertainty, time trends, validation and a clear definition of trips.
- **Who built this?** This is an AI-assisted educational prototype. Explain exactly which steps you personally reproduced and what changes you implemented; do not claim independent project experience or production outcomes that you have not demonstrated.

## Further official learning

- Python CSV: https://docs.python.org/3/library/csv.html
- Python unittest: https://docs.python.org/3/library/unittest.html
- PySpark DataFrame grouping documentation: https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.groupBy.html
- GeoPandas introduction (additional learning; not used in this implementation): https://geopandas.org/en/stable/getting_started/introduction.html

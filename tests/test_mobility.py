import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mobility import distance_km, load_cities, load_counts, summarize

ROOT = Path(__file__).resolve().parents[1]
CITIES = ROOT / "data/cities.csv"
COUNTS = ROOT / "data/counts.csv"


class MobilityTest(unittest.TestCase):
    def setUp(self):
        self.cities = load_cities(CITIES)
        self.counts = load_counts(COUNTS, self.cities)

    def test_distance_known(self):
        self.assertAlmostEqual(distance_km(("a", 0, 0), ("b", 0, 1)), 111.195, places=2)

    def test_distance_symmetric(self):
        a, b = self.cities["A"], self.cities["B"]
        self.assertAlmostEqual(distance_km(a, b), distance_km(b, a))
        self.assertEqual(distance_km(a, a), 0)

    def test_mode_shares(self):
        row = summarize(self.cities, self.counts, "2026-01")[0]
        self.assertEqual(row["observed_trips"], 1000)
        self.assertEqual(row["mode_shares"], {"air": .1, "rail": .54, "road": .36})
        self.assertAlmostEqual(sum(row["mode_shares"].values()), 1)

    def test_direction_preserved(self):
        rows = summarize(self.cities, self.counts, "2026-01")
        pair = {(r["origin"], r["destination"]): r for r in rows}
        self.assertEqual(pair["B", "A"]["mode_counts"]["rail"], 630)
        self.assertEqual(pair["A", "B"]["mode_counts"]["rail"], 540)

    def test_partial_coverage(self):
        r = next(r for r in summarize(self.cities, self.counts)
                 if r["coverage"] == "partial")
        self.assertIsNone(r["mode_counts"]["air"])
        self.assertEqual(list(r["mode_shares"].values()), [None] * 3)

    def test_zero_denominator(self):
        r = next(r for r in summarize(self.cities, self.counts) if not r["observed_trips"])
        self.assertEqual(r["coverage"], "complete")
        self.assertEqual(list(r["mode_shares"].values()), [None] * 3)

    def test_month_filter(self):
        self.assertEqual(len(summarize(self.cities, self.counts, "2026-02")), 2)
        with self.assertRaisesRegex(ValueError, "no records"):
            summarize(self.cities, self.counts, "2025-01")

    def bad_counts(self, lines, error):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "bad.csv"
            file.write_text("month,origin,destination,mode,trips\n" + lines, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, error):
                load_counts(file, self.cities)

    def test_duplicates(self):
        self.bad_counts("2026-01,A,B,rail,1\n" * 2, "duplicate aggregate")

    def test_unknown_city(self):
        self.bad_counts("2026-01,A,Z,rail,1\n", "unknown city")

    def test_negative_counts(self):
        self.bad_counts("2026-01,A,B,rail,-3\n", "nonnegative integer")

    def test_invalid_month(self):
        self.bad_counts("2026-13,A,B,rail,1\n", "YYYY-MM")

    def test_unsupported_mode(self):
        self.bad_counts("2026-01,A,B,boat,1\n", "unsupported mode")

    def test_same_city(self):
        self.bad_counts("2026-01,A,A,rail,1\n", "equals destination")

    def test_bad_city_coordinates(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "bad.csv"
            file.write_text("city_id,name,latitude,longitude\nZ,Zed,91,0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "out of range"):
                load_cities(file)

    def test_cli_and_determinism(self):
        cmd = [sys.executable, str(ROOT / "mobility.py"), "--month", "2026-01"]
        one = subprocess.check_output(cmd)
        self.assertEqual(one, subprocess.check_output(cmd))
        self.assertEqual(len(json.loads(one)["routes"]), 4)
        bad = subprocess.run(cmd + ["--month", "bad"], capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn(b"no records", bad.stderr)


if __name__ == "__main__":
    unittest.main()

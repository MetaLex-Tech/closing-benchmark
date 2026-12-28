"""Verify archived results offline. Never import or execute a submission."""
import csv
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IMPL = ROOT / "Implementation"
EXERCISE = ROOT / "exercise"
RUNS = {"chatgpt": [6, 100, 100], "gemini": [0, 100, 100], "claude": [100] * 3}


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact(value):
    # Python's normal comparison equates True, 1 and 1.0. The scorer does not.
    return json.dumps(value, sort_keys=True, allow_nan=False)


class Archive(unittest.TestCase):
    def test_frozen_files(self):
        for name in ("manifest.sha256", "freeze.sha256"):
            for line in (IMPL / name).read_text().splitlines():
                expected, filename = line.split("  ", 1)
                self.assertEqual(digest(IMPL / filename), expected, filename)

    def test_written_exercise(self):
        data = read(EXERCISE / "trials.json")
        self.assertEqual(json.loads(data["prompt"].splitlines()[1]), read(EXERCISE / "problem.json"))
        trials = data["trials"]
        self.assertEqual(len(trials), 9)
        self.assertEqual({(r["product"].lower(), r["run"]) for r in trials},
                         {(p, n) for p in RUNS for n in range(1, 4)})
        for trial in trials:
            self.assertEqual(len(trial["scores"]), 4)
            self.assertTrue(all(type(x) is int and x in (0, 1) for x in trial["scores"]))
        self.assertEqual(list(map(sum, zip(*(r["scores"] for r in trials)))), [9, 9, 8, 9])

    def test_coding_panel(self):
        cases = read(IMPL / "cases.json")
        self.assertEqual([c["id"] for c in cases], list(range(1, 101)))
        self.assertEqual(sum("prefix" in c for c in cases), 27)
        with (IMPL / "scores.csv").open(newline="", encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 900)
        scores = {(r["submission"], int(r["case"])): r for r in rows}
        for product, totals in RUNS.items():
            for n, total in enumerate(totals, 1):
                name = product + str(n)
                report = read(IMPL / "results" / (name + ".json"))
                self.assertEqual(report["submission"], name + ".py")
                self.assertEqual(report["sha256"], digest(IMPL / "submissions" / (name + ".py")))
                self.assertEqual(report["total"], len(cases))
                self.assertEqual(len(report["results"]), len(cases))
                passed = 0
                for case, result in zip(cases, report["results"]):
                    key = (name, case["id"])
                    self.assertEqual(result["id"], key[1], key)
                    row = scores[key]
                    match = "error" not in result and exact(result["actual"]) == exact(case["expected"])
                    self.assertEqual(result["outcome"] == "pass", match, key)
                    self.assertEqual(row["outcome"], result["outcome"], key)
                    self.assertEqual(row["error"], result.get("error", ""), key)
                    if "prefix" in case:
                        ok = "prefixError" not in result and exact(result["prefixActual"]) == exact(case["prefix"])
                        self.assertIs(result["prefixPassed"], ok, key)
                        self.assertEqual(row["prefix_correct"], str(ok), key)
                    passed += match
                self.assertEqual(passed, report["passed"], name)
                self.assertEqual(passed, total, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)

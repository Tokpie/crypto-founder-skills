import csv
from datetime import date
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import vesting as v

DEMO = ROOT / "examples/vesting"
PLAN = "team,2028-01-31,10,0,0,3,after_cliff,0"
VALID = "team,2028-02-29,3\nteam,2028-03-31,3\nteam,2028-04-30,4"


def check(rows, terms=PLAN):
    return v.compare(v.TERMS + "\n" + terms, v.SCHEDULE + "\n" + rows)


def differences(files):
    return [r for r in csv.DictReader(StringIO(files["comparison.csv"])) if r["finding"] != "match"]


class Reconciliation(unittest.TestCase):
    def test_demo(self):
        status, files = v.compare((DEMO / "terms.csv").read_text(), (DEMO / "schedule.csv").read_text(), True)
        self.assertIn("2027-07-31", status)
        self.assertEqual(set(files), {"vesting.md", "expected.csv", "comparison.csv"})
        for name, text in files.items():
            self.assertEqual(text, (DEMO / "expected" / name).read_text())
        early, missing = differences(files)
        self.assertEqual((early["finding"], early["source_line"], early["difference_to_date"]),
                         ("early unlock", "2", "25000"))
        self.assertEqual((missing["date"], missing["source_line"], missing["difference_to_date"]),
                         ("2027-08-31", "", "0"))
        _, corrected = v.compare((DEMO / "terms.csv").read_text(), files["expected.csv"])
        self.assertFalse(differences(corrected))

    def test_rounding_and_leap_year(self):
        _, files = check(VALID)
        self.assertFalse(differences(files))
        self.assertEqual(files["expected.csv"], v.SCHEDULE + "\n" + VALID + "\n")

    def test_cliff_semantics(self):
        for mode, expected in [
            ("after_cliff", [0, 0, 0, 4, 4, 4]),
            ("catch_up", [0, 0, 6, 2, 2, 2]),
        ]:
            plan = v.Terms(date(2027, 1, 1), 15, 3, 3, 6, mode, 0)
            self.assertEqual(list(plan.releases().values()), [3] + expected)

    def test_all_at_cliff_and_initial_only(self):
        _, files = check("team,2027-06-01,7", "team,2027-01-01,7,0,5,5,catch_up,0")
        self.assertFalse(differences(files))
        _, files = check("team,2027-01-01,7", "team,2027-01-01,7,7,0,1,after_cliff,0")
        self.assertFalse(differences(files))

    def test_exact_subunits(self):
        amount = "99999999999999999999999999999.000000000000000001"
        _, files = check(f"team,2027-02-01,{amount}", f"team,2027-01-01,{amount},0,0,1,catch_up,18")
        self.assertFalse(differences(files))
        self.assertIn(amount, files["expected.csv"])
        _, files = check("team,2027-02-01,0.09", "team,2027-01-01,0.10,0,0,1,catch_up,2")
        self.assertEqual(differences(files)[0]["difference"], "-0.01")

    def test_totals_conserved(self):
        for allocation in (1, 13, 101, 10**36 + 7):
            for cliff in range(6):
                for mode in ("after_cliff", "catch_up"):
                    initial = allocation // 3
                    plan = v.Terms(date(2028, 1, 31), allocation, initial, cliff, 6, mode, 8)
                    releases = list(plan.releases().values())
                    self.assertEqual(sum(releases), allocation)
                    self.assertEqual(releases[0], initial)
                    self.assertTrue(all(n >= 0 for n in releases))

    def test_unordered_rows_and_extra_dates(self):
        rows = VALID + "\nteam,2028-01-15,2\nteam,2028-02-02,1\nteam,2028-06-01,3"
        _, files = check(rows)
        self.assertEqual([r["finding"] for r in differences(files)],
                         ["before start", "off schedule", "after end"])
        self.assertEqual(differences(files)[-1]["difference_to_date"], "6")

    def test_missing_group(self):
        _, files = check(VALID, PLAN + "\n" + PLAN.replace("team", "seed"))
        self.assertEqual([r["group"] for r in differences(files)], ["seed"] * 3)
        self.assertEqual(differences(files)[-1]["difference_to_date"], "-10")

    def test_duplicate_or_unknown_group(self):
        with self.assertRaisesRegex(ValueError, "duplicate group and date"):
            check(VALID + "\nteam,2028-02-29,1")
        with self.assertRaisesRegex(ValueError, "unknown group"):
            check("other,2028-01-01,1")
        with self.assertRaisesRegex(ValueError, "duplicate group"):
            check(VALID, PLAN + "\n" + PLAN)

    def test_invalid_terms(self):
        for row in ["", "a,2027-01-01,0,0,0,1,after_cliff,0",
                    "a,2027-01-01,100,101,0,1,catch_up,0", "a,2027-01-01,1,0,2,2,after_cliff,0",
                    "a,2027-01-01,10,0,2,1,catch_up,0", "a,2027-01-01,10,0,0,1,custom,0",
                    "a,2027-01-01,10,0,0,601,catch_up,0", "a,9999-12-01,10,0,0,1,catch_up,0",
                    PLAN + "\na,2027-01-01,10,0,0,1,catch_up,2"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                check("", row)

    def test_bad_cells_and_headers(self):
        for row in ["team,2027-02-29,4", "team,2028-02-29,3.5", "team,2028-02-29,+9",
                    "team,2028-02-29,NaN", "team,2028-02-29,3e2", "team,2028-02-29,-1",
                    "team,2028-02-29,=SUM(3)", "=cmd,2028-02-29,2", "team,2028-01-01,2,3"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                check(row)
        with self.assertRaisesRegex(ValueError, "header"):
            v.compare(v.TERMS + "\n" + PLAN, "group,date,balance")

    def test_report_limit_preserves_csv(self):
        _, files = check("", "team,2027-01-31,60,0,0,60,catch_up,0")
        self.assertEqual(len(differences(files)), 60)
        self.assertIn("first 50", files["vesting.md"])


class Files(unittest.TestCase):
    def test_private_cli_safe_io(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            root = Path(tmp)
            project = root / "private" / "sample"
            project.mkdir(parents=True)
            (project / "terms.csv").write_text(v.TERMS + "\r\n" + PLAN, encoding="utf-8-sig")
            (project / "schedule.csv").write_text(v.SCHEDULE + "\n" + VALID)
            args = ["vesting.py", "--project", "sample", "--out", "proof"]
            with patch.object(v, "ROOT", root), patch.object(sys, "argv", args), \
                    patch("sys.stdout", StringIO()), patch("sys.stderr", StringIO()), \
                    patch("socket.socket", side_effect=AssertionError):
                v.main()
                report = root / "out/proof/vesting.md"
                self.assertIn("No discrepancies", report.read_text())
                with self.assertRaises(SystemExit) as error:
                    v.main()
                self.assertEqual(error.exception.code, 2)
                args[-1] = "../escape"
                with self.assertRaises(SystemExit):
                    v.main()
                self.assertFalse((root / "escape").exists())
                args[-1] = "second"
                (project / "schedule.csv").rename(project / "saved.csv")
                (project / "schedule.csv").symlink_to(project / "saved.csv")
                with self.assertRaises(SystemExit):
                    v.main()
                self.assertFalse((root / "out/second").exists())

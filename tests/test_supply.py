import csv
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import supply as s

DEMO = ROOT / "examples/supply"
TOKEN = "0x" + "ab" * 20
META = f"ethereum,{TOKEN},2026-12-01,6,1000000"
A = "0x" + "cd" * 20
B = "0x" + "ef" * 20


def snapshot(rows, meta=META):
    return f"network,token,date,decimals,total\n{meta}\nwallet,balance\n{rows}"


def result(left, right, meta=META):
    _, files = s.compare(snapshot(left, meta), snapshot(right, meta))
    return files["supply.md"], list(csv.DictReader(StringIO(files["wallets.csv"])))


class WalletCheck(unittest.TestCase):
    def test_example(self):
        ref = (DEMO / "reserves.csv").read_text()
        draft = (DEMO / "draft.csv").read_text()
        status, files = s.compare(ref, draft, True)
        self.assertIn("1", status)
        self.assertEqual(set(files), {"supply.md", "wallets.csv"})
        for name, body in files.items():
            self.assertEqual(body, (DEMO / "expected" / name).read_text())
        self.assertIn("| Circulating | 700000 | 800000 |", files["supply.md"])
        self.assertIn(",6,100000,,,100000,missing from draft", files["wallets.csv"])
        self.assertIn("match", s.compare(ref, ref)[0])

    def test_unordered_evm_case_and_precision(self):
        upper = "0x" + "CD" * 20
        report, rows = result(f"{A},1000000\n{B},0", f"{B},0.0\n{upper},1000000.000000")
        self.assertIn("| Circulating | 0 | 0 |", report)
        self.assertEqual([r["finding"] for r in rows], ["match", "match"])
        self.assertEqual(rows[0]["draft_lines"], "5")

    def test_offsetting_errors(self):
        report, rows = result(f"{A},2", f"{B},2")
        self.assertIn("totals agree", report)
        self.assertEqual([(r["finding"], r["circulating_gap"]) for r in rows],
                         [("missing from draft", "2"), ("only in draft", "-2")])

    def test_mismatch_and_subunits(self):
        meta = f"base,{TOKEN},2028-02-29,18,999999999999999999999999999"
        report, rows = result(f"{A},2", f"{A},2.000000000000000001", meta)
        self.assertEqual(rows[0]["finding"], "balance differs")
        self.assertEqual(rows[0]["circulating_gap"], "-0.000000000000000001")
        self.assertIn("0.000000000000000001 fewer", report)
        self.assertIn("999999999999999999999999996.999999999999999999", report)

    def test_empty_and_zero(self):
        report, rows = result("", f"{A},0")
        self.assertEqual(rows[0]["finding"], "only in draft")
        self.assertEqual(rows[0]["reserve_balances"], "")
        self.assertIn("totals agree", report)
        self.assertIn("10 more", result(f"{A},10", "")[0])
        with self.assertRaisesRegex(ValueError, "empty"):
            result("", "")

    def test_duplicate_rows_never_summed(self):
        dup = f"{A},5\n0x{'CD' * 20},6"
        for left, right, name in [(dup, "", "reserves"), ("", dup, "draft"), (dup, dup, "reserves and draft")]:
            report, rows = result(left, right)
            self.assertIn("Totals withheld", report)
            self.assertNotIn("| Circulating |", report)
            self.assertEqual(rows[0]["finding"], "duplicate in " + name)
            self.assertEqual(rows[0]["circulating_gap"], "")
            side = "reserve" if left else "draft"
            self.assertEqual(rows[0][side + "_lines"], "4 5")
            self.assertEqual(rows[0][side + "_balances"], "5 6")

    def test_solana_preserves_case(self):
        meta = f"solana,{'1' * 31}2,2026-12-01,9,10"
        key = "1" * 31
        _, rows = result(f"{key}A,3", f"{key}a,3", meta)
        self.assertEqual(len(rows), 2)
        for invalid in [A, "1" * 32, "1" * 31 + "0", "z" * 44]:
            with self.assertRaises(ValueError):
                result(f"{invalid},1", "", meta)

    def test_snapshot_identity(self):
        for i, value in enumerate(["base", B, "2026-12-02", "8", "2000000"]):
            fields = META.split(",")
            fields[i] = value
            with self.assertRaisesRegex(ValueError, "snapshot mismatch"):
                s.compare(snapshot(f"{A},2"), snapshot(f"{A},2", ",".join(fields)))

    def test_invalid_snapshots(self):
        for old, new in [("ethereum", "bitcoin"), (TOKEN, "0x" + "0" * 40),
                         ("2026-12-01", "2026-02-29"), ("2026-12-01", "01/12/26"),
                         (",6,", ",37,"), ("1000000", "0")]:
            with self.assertRaises(ValueError):
                result(f"{A},1", "", META.replace(old, new))

    def test_malformed_input_and_excess(self):
        for invalid in [f"{A},1,2", f"{A},", "0xdead,1", "=cmd,42", f"{A},+1", f"{A},-3",
                        f"{A},1e4", f"{B},0.0000001", f"{B},1000001", f"{A},600000\n{B},400001"]:
            with self.subTest(row=invalid), self.assertRaises(ValueError):
                result("", invalid)
        with self.assertRaisesRegex(ValueError, "reserves.csv exclusions"):
            result(f"{A},600000\n{B},400001", "")
        for text in ["", "wrong header", snapshot("").replace("wallet,balance", "account,amount")]:
            with self.assertRaises(ValueError):
                s.compare(text, snapshot(f"{A},1"))

    def test_full_export(self):
        report, rows = result("\n".join(f"0x{i:040x},1" for i in range(1, 53)), "")
        self.assertIn("first 50", report)
        self.assertEqual(len(rows), 52)
        self.assertEqual(rows[-1]["reserve_lines"], "55")
        with self.assertRaisesRegex(ValueError, "25000"):
            result(f"{A},1\n" * 25001, "")

    def test_private_cli(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            root = Path(folder)
            src = root / "private/demo"
            src.mkdir(parents=True)
            data = snapshot(f"{A},1")
            (src / "reserves.csv").write_text(data, encoding="utf-8-sig")
            (src / "draft.csv").write_text(data)
            args = ["supply", "--project", "demo", "--out", "test1"]
            with patch.object(s, "ROOT", root), patch.object(sys, "argv", args), \
                    patch("sys.stdout", StringIO()), patch("sys.stderr", StringIO()):
                s.main()
                report = root / "out/test1/supply.md"
                self.assertIn("Both wallet lists match.", report.read_text())
                self.assertEqual(report.stat().st_mode & 0o777, 0o600)
                with self.assertRaises(SystemExit) as error:
                    s.main()
                self.assertEqual(error.exception.code, 2)
                args[-1] = "test2"
                (src / "draft.csv").unlink()
                (src / "draft.csv").symlink_to(src / "reserves.csv")
                with self.assertRaises(SystemExit):
                    s.main()
                self.assertFalse((root / "out/test2").exists())

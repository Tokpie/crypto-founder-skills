"""Reconcile two non-circulating wallet lists for one token snapshot offline."""
import argparse
import csv
from dataclasses import dataclass
from datetime import date
from io import StringIO
import re

from founder import ROOT, directory, label, read_input, require, write
from profile_data import NETWORKS, valid_mint
from vesting import amount, integer, show

HEADER = ["network", "token", "date", "decimals", "total"]
LIMIT = 4 * 1024 * 1024


@dataclass(frozen=True)
class Snapshot:
    network: str
    token: str
    day: date
    decimals: int
    total: int


def address(value, network, field):
    if network == "solana":
        require(valid_mint(value), f"{field} needs a nonzero 32-byte Solana address")
        return value
    require(re.fullmatch(r"0x[0-9a-fA-F]{40}", value) and int(value, 16),
            f"{field} needs a nonzero EVM address")
    return value.lower()


def parse(text, filename):
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    require(next(rows, None) == HEADER, f"{filename} needs header {','.join(HEADER)}")
    meta = next(rows, [])
    require(len(meta) == len(HEADER), f"{filename} needs snapshot details on line 2")
    network, token, day, precision, total = meta
    require(network in NETWORKS["evm"] or network == "solana", f"{filename} unsupported network")
    token = address(token, network, f"{filename} token")
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day), f"{filename} expected YYYY-MM-DD")
    try:
        day = date.fromisoformat(day)
    except ValueError:
        raise ValueError(f"{filename} invalid calendar date") from None
    decimals = integer(precision, 36, f"{filename} decimals")
    total = amount(total, decimals, f"{filename} total")
    require(total > 0, f"{filename} total must be positive")
    require(next(rows, None) == ["wallet", "balance"], f"{filename} needs wallet,balance on line 3")
    wallets = {}
    for number, row in enumerate(rows, 1):
        where = f"{filename} line {rows.line_num}"
        require(number <= 25000, f"{filename} exceeds 25000 wallets")
        require(len(row) == 2, f"{where} needs wallet,balance")
        key = address(row[0], network, f"{where} wallet")
        units = amount(row[1], decimals, f"{where} balance")
        require(units <= total, f"{where} balance exceeds total supply")
        wallets.setdefault(key, []).append((rows.line_num, units))
    return Snapshot(network, token, day, decimals, total), wallets


def compare(reserves_text, draft_text, sample=False):
    ref, reserves = parse(reserves_text, "reserves.csv")
    other, draft = parse(draft_text, "draft.csv")
    for field in vars(ref):
        require(getattr(ref, field) == getattr(other, field), f"snapshot mismatch in {field}")
    require(reserves or draft, "both wallet lists are empty")

    def fmt(units):
        return show(units, ref.decimals)

    def cells(entries):
        return [" ".join(str(line) for line, _ in entries),
                " ".join(fmt(balance) for _, balance in entries)]

    def preview(numbers):
        return numbers[:40] + "..." if len(numbers) > 40 else numbers or "-"

    rows = ["wallet,reserve_lines,reserve_balances,draft_lines,draft_balances,circulating_gap,finding"]
    issues = []
    duplicates = False
    for wallet in sorted(reserves.keys() | draft.keys()):
        left = reserves.get(wallet, [])
        right = draft.get(wallet, [])
        repeated = [name for name, entries in (("reserves", left), ("draft", right)) if len(entries) > 1]
        if repeated:
            duplicates = True
            finding = "duplicate in " + " and ".join(repeated)
            gap = ""
        else:
            # Exclusions reduce circulation, so the gap has the opposite sign.
            change = (left[0][1] if left else 0) - (right[0][1] if right else 0)
            gap = fmt(change)
            if not right:
                finding = "missing from draft"
            elif not left:
                finding = "only in draft"
            else:
                finding = "balance differs" if change else "match"
        a, b = cells(left), cells(right)
        rows.append(",".join([wallet, *a, *b, gap, finding]))
        if finding != "match":
            issues.append(f"| `{wallet}` | {preview(a[0])} | {preview(b[0])} | {gap or 'pending'} | {finding} |")

    status = f"Wallets to review: {len(issues)}." if issues else "Both wallet lists match."
    lines = ["# Circulating supply check", "", "**Synthetic example**" if sample else "**Private review**",
             "", f"{ref.network} · `{ref.token}` · {ref.day} UTC · {ref.decimals} decimals",
             "", status, ""]
    if duplicates:
        lines.append("Totals withheld. Resolve duplicate rows in each file before comparing totals.")
    else:
        def excluded(wallets):
            return sum(entries[0][1] for entries in wallets.values())

        baseline, proposed = excluded(reserves), excluded(draft)
        require(baseline <= ref.total, "reserves.csv exclusions exceed total supply")
        require(proposed <= ref.total, "draft.csv exclusions exceed total supply")
        lines.extend(["| Tokens | Reserves | Draft |", "| --- | ---: | ---: |",
                      f"| Total supply | {fmt(ref.total)} | {fmt(ref.total)} |",
                      f"| Excluded | {fmt(baseline)} | {fmt(proposed)} |",
                      f"| Circulating | {fmt(ref.total - baseline)} | {fmt(ref.total - proposed)} |", ""])
        if baseline != proposed:
            direction = "more" if baseline > proposed else "fewer"
            lines.append(f"The draft implies **{fmt(abs(baseline - proposed))} {direction} tokens in circulation**.")
        elif issues:
            lines.append("The totals agree, but the wallet lists differ.")
        else:
            lines.append("The two calculations agree.")
    if issues:
        lines.extend(["", "## Review these rows", "",
                      "Gap = draft circulation minus reference circulation, in tokens. "
                      "A positive gap means the draft shows more in circulation.", "",
                      "| Wallet | Reserves line | Draft line | Gap | Finding |",
                      "| --- | --- | --- | ---: | --- |", *issues[:50]])
        if len(issues) > 50:
            lines.extend(["", "Showing the first 50 findings. See wallets.csv for the rest."])
    lines.extend(["", "## Next step", "",
                  "Check the addresses, balances and reasons for exclusion against independent evidence. "
                  "See wallets.csv for both sets of balances. Edit a copy and rerun with a fresh output label.",
                  "", "This local comparison cannot verify balances, decide eligibility or detect a wallet "
                  "missing from both files. Nothing was submitted."])
    return status, {"supply.md": "\n".join(lines) + "\n", "wallets.csv": "\n".join(rows) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--sample", action="store_true", help="use synthetic wallet lists")
    source.add_argument("--project", help="folder label under private/")
    parser.add_argument("--out", required=True, help="new folder label under out/")
    args = parser.parse_args()
    try:
        with directory(None, ROOT) as root:
            with directory(root, "examples" if args.sample else "private") as base:
                with directory(base, "supply" if args.sample else label(args.project)) as src:
                    status, files = compare(read_input(src, "reserves.csv", LIMIT),
                                            read_input(src, "draft.csv", LIMIT), args.sample)
            write(root, args.out, files)
        print(status)
        print(f"Review out/{args.out}/supply.md")
    except FileExistsError:
        parser.error("output already exists. Choose a fresh label")
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc) if type(exc) is ValueError else f"check local CSV files ({type(exc).__name__})")


if __name__ == "__main__":
    main()

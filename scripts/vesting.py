"""Compare a monthly token unlock CSV with independently entered terms, offline."""
import argparse
from calendar import monthrange
import csv
from dataclasses import dataclass
from datetime import date
from io import StringIO
import re
import sys

from founder import ROOT, directory, label, read_input, require, write

TERMS = "group,start_date,allocation,initial_unlock,cliff_months,end_month,mode,decimals"
SCHEDULE = "group,date,amount"
COMPARISON = ("group,date,source_line,expected,scheduled,difference,"
              "expected_to_date,scheduled_to_date,difference_to_date,finding")


def records(text, header, filename, limit):
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    fields = header.split(",")
    require(next(reader, None) == fields, f"{filename} needs header {header}")
    for i, row in enumerate(reader, 1):
        where = f"{filename} line {reader.line_num}"
        require(i <= limit, f"{filename} exceeds {limit} rows")
        require(len(row) == len(fields), f"{where} needs {len(fields)} columns")
        require(re.fullmatch("[a-z][a-z0-9-]{0,39}", row[0]), f"{where} invalid group")
        require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row[1]), f"{where} expected YYYY-MM-DD")
        try:
            day = date.fromisoformat(row[1])
        except ValueError:
            raise ValueError(f"{where} invalid calendar date") from None
        yield where, reader.line_num, row[0], day, row[2:]


def integer(value, maximum, field):
    require(re.fullmatch(r"0|[1-9][0-9]{0,2}", value) and int(value) <= maximum,
            f"{field} must be an integer from 0 to {maximum}")
    return int(value)


def amount(value, decimals, field):
    """Convert a display amount to integer units without floating point."""
    require(re.fullmatch(r"(0|[1-9][0-9]{0,77})(\.[0-9]+)?", value),
            f"{field} needs an unsigned decimal without separators")
    whole, _, fraction = value.partition(".")
    require(len(fraction) <= decimals, f"{field} exceeds token precision")
    return int(whole + fraction.ljust(decimals, "0"))


def show(units, decimals):
    whole, part = divmod(abs(units), 10**decimals)
    fraction = str(part).zfill(decimals).rstrip("0")
    return ("-" if units < 0 else "") + str(whole) + ("." + fraction if fraction else "")


def anniversary(start, month):
    year, zero_based = divmod(start.year * 12 + start.month - 1 + month, 12)
    require(year <= 9999, "end date exceeds calendar range")
    last = monthrange(year, zero_based + 1)[1]
    return date(year, zero_based + 1, min(start.day, last))


@dataclass(frozen=True)
class Terms:
    start: date
    allocation: int
    initial: int
    cliff: int
    end: int
    mode: str
    decimals: int

    def releases(self):
        # Round cumulative entitlement down, then take changes. The last date
        # always settles the exact remainder, even for indivisible tokens.
        result = {self.start: self.initial}
        origin = self.cliff if self.mode == "after_cliff" else 0
        previous = 0
        for month in range(1, self.end + 1):
            vested = 0
            if month >= self.cliff:
                vested = (self.allocation - self.initial) * (month - origin) // (self.end - origin)
            result[anniversary(self.start, month)] = vested - previous
            previous = vested
        return result


def parse_terms(text):
    plans = {}
    precision = None
    for where, _, group, start, values in records(text, TERMS, "terms.csv", 100):
        total, initial, cliff, end, mode, decimals = values
        require(group not in plans, f"{where} duplicate group")
        decimals = integer(decimals, 36, f"{where} decimals")
        require(precision in (None, decimals), f"{where} inconsistent token precision")
        precision = decimals
        total = amount(total, decimals, f"{where} allocation")
        initial = amount(initial, decimals, f"{where} initial_unlock")
        require(0 < total and initial <= total, f"{where} check allocation and initial_unlock")
        cliff = integer(cliff, 600, f"{where} cliff_months")
        end = integer(end, 600, f"{where} end_month")
        require(mode in ("after_cliff", "catch_up"), f"{where} unknown mode")
        require(0 < end and cliff <= end and (mode == "catch_up" or cliff < end),
                f"{where} end_month must allow the chosen cliff and mode")
        plans[group] = Terms(start, total, initial, cliff, end, mode, decimals)
    require(plans, "terms.csv needs at least one group")
    return plans


def parse_schedule(text, plans):
    entries = {group: {} for group in plans}
    for where, line, group, day, values in records(text, SCHEDULE, "schedule.csv", 65000):
        require(group in plans, f"{where} unknown group")
        require(day not in entries[group], f"{where} duplicate group and date")
        entries[group][day] = (amount(values[0], plans[group].decimals, f"{where} amount"), line)
    return entries


def finding(day, plan, due, scheduled, on_cycle):
    if scheduled == due:
        return "match"
    if day < plan.start:
        return "before start"
    if day == plan.start:
        return "initial amount"
    if day > anniversary(plan.start, plan.end):
        return "after end"
    if scheduled == 0:
        return "missing unlock"
    if not on_cycle:
        return "off schedule"
    if due == 0:
        cliff_date = anniversary(plan.start, plan.cliff)
        if day < cliff_date or (day == cliff_date and plan.mode == "after_cliff"):
            return "early unlock"
        return "unexpected unlock"
    return "excess" if scheduled > due else "shortfall"


def compare(terms_text, schedule_text, sample=False):
    plans = parse_terms(terms_text)
    entries = parse_schedule(schedule_text, plans)
    table = [COMPARISON]
    expected_csv = [SCHEDULE]
    totals = []
    issues = []
    for group, plan in sorted(plans.items()):
        expected = plan.releases()
        actual = entries[group]
        expected_sum = scheduled_sum = 0
        for day in sorted(expected.keys() | actual.keys()):
            due = expected.get(day, 0)
            scheduled, line = actual.get(day, (0, ""))
            expected_sum += due
            scheduled_sum += scheduled
            if due:
                expected_csv.append(f"{group},{day},{show(due, plan.decimals)}")
            if not (due or scheduled or line):
                continue
            result = finding(day, plan, due, scheduled, day in expected)
            amounts = (due, scheduled, scheduled - due, expected_sum, scheduled_sum, scheduled_sum - expected_sum)
            values = [show(v, plan.decimals) for v in amounts]
            table.append(",".join([group, str(day), str(line), *values, result]))
            if due != scheduled:
                source = f"line {line}" if line else "no row"
                issues.append((day, group, f"| {day} | {group} | {source} | {values[0]} | "
                               f"{values[1]} | {values[2]} | {values[5]} | {result} |"))
        totals.append(f"| {group} | {plan.mode} | {show(plan.allocation, plan.decimals)} | "
                      f"{show(scheduled_sum, plan.decimals)} | {show(scheduled_sum - expected_sum, plan.decimals)} |")

    issues.sort()
    status = f"Discrepancies: {len(issues)}. First difference on {issues[0][0]}." if issues else (
        "All scheduled amounts and dates match the supplied terms.")
    lines = ["# Vesting schedule check", "", "**Synthetic example**" if sample else "**Private review**",
             "", status, "", "## Differences", ""]
    if issues:
        lines.extend(["Difference = scheduled minus expected. A positive running gap means more tokens are "
                      "available by that date than the terms allow for that group.", "",
                      "| Date | Group | CSV source | Expected | Scheduled | Difference | Running gap | Finding |",
                      "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |"])
        lines.extend(row for _, _, row in issues[:50])
        if len(issues) > 50:
            lines.extend(["", "Showing the first 50 differences. See comparison.csv for every row."])
    else:
        lines.append("No discrepancies found.")
    lines.extend(["", "## Group totals", "", "| Group | Mode | Allocation | Scheduled | Difference |",
                  "| --- | --- | ---: | ---: | ---: |", *totals, "", "## Next step", "",
                  "Verify the first date, cliff behavior and end month against the agreement. "
                  "Review expected.csv before editing a copy of the schedule. Rerun with a fresh output label."
                  if issues else "Confirm the terms independently before relying on this schedule.",
                  "", "This compares two local files. It cannot verify a contract or a transfer."])
    return status, {"vesting.md": "\n".join(lines) + "\n", "comparison.csv": "\n".join(table) + "\n",
            "expected.csv": "\n".join(expected_csv) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--sample", action="store_true", help="use the synthetic vesting example")
    source.add_argument("--project", help="folder label under private/")
    parser.add_argument("--out", required=True, help="new folder label under out/")
    args = parser.parse_args()
    try:
        with directory(None, ROOT) as root:
            with directory(root, "examples" if args.sample else "private") as base:
                with directory(base, "vesting" if args.sample else label(args.project)) as src:
                    terms = read_input(src, "terms.csv")
                    schedule = read_input(src, "schedule.csv", 8 * 1024 * 1024)
                    status, files = compare(terms, schedule, args.sample)
            write(root, args.out, files)
        print(status)
        print(f"Review out/{args.out}/vesting.md")
    except FileExistsError:
        parser.error("output already exists. Choose a fresh label")
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc) if type(exc) is ValueError else f"check local CSV files ({type(exc).__name__})")


if __name__ == "__main__":
    main()

# Vesting schedule check

**Synthetic example**

Discrepancies: 2. First difference on 2027-07-31.

## Differences

Difference = scheduled minus expected. A positive running gap means more tokens are available by that date than the terms allow for that group.

| Date | Group | CSV source | Expected | Scheduled | Difference | Running gap | Finding |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 2027-07-31 | investors | line 2 | 0 | 25000 | 25000 | 25000 | early unlock |
| 2027-08-31 | investors | no row | 25000 | 0 | -25000 | 0 | missing unlock |

## Group totals

| Group | Mode | Allocation | Scheduled | Difference |
| --- | --- | ---: | ---: | ---: |
| investors | after_cliff | 100000 | 100000 | 0 |
| team | catch_up | 12000 | 12000 | 0 |

## Next step

Verify the first date, cliff behavior and end month against the agreement. Review expected.csv before editing a copy of the schedule. Rerun with a fresh output label.

This compares two local files. It cannot verify a contract or a transfer.

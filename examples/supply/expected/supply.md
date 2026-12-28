# Circulating supply check

**Synthetic example**

ethereum · `0xabababababababababababababababababababab` · 2026-12-01 UTC · 6 decimals

Wallets to review: 1.

| Tokens | Reserves | Draft |
| --- | ---: | ---: |
| Total supply | 1000000 | 1000000 |
| Excluded | 300000 | 200000 |
| Circulating | 700000 | 800000 |

The draft implies **100000 more tokens in circulation**.

## Review these rows

Gap = draft circulation minus reference circulation, in tokens. A positive gap means the draft shows more in circulation.

| Wallet | Reserves line | Draft line | Gap | Finding |
| --- | --- | --- | ---: | --- |
| `0xc3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3` | 6 | - | 100000 | missing from draft |

## Next step

Check the addresses, balances and reasons for exclusion against independent evidence. See wallets.csv for both sets of balances. Edit a copy and rerun with a fresh output label.

This local comparison cannot verify balances, decide eligibility or detect a wallet missing from both files. Nothing was submitted.

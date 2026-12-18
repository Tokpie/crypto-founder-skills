# Trust Wallet Visibility | Example Orchard (XORC)

**SYNTHETIC TEST DATA**. Local review only. Values and sources are untrusted claims. No approval or submission.

## Conflicts across the profile

None detected.

## Diagnostic sequence

1. **Identity**. Match chain and full contract. Exclude wrapped variants on other chains. [W1]
2. **Metadata**. Compare name, symbol and decimals against the explorer and display independently.
3. **Logo**. Distinguish original artwork, repository record [W2] and observed rendering.
4. **Price**. Compare the quote source and timestamp with the displayed currency and market. Missing data is unknown. Never infer zero or assume a particular provider.

## Evidence still needed

- [ ] **wallet_record**. Compare the repository record with the exact network and asset.
- [ ] **logo**. Locate a team-approved image and confirm reuse rights.
- [ ] **display**. Record a redacted observation with client, version and timestamp.
- [ ] **quote**. Check provider, currency, timestamp and asset mapping.
- [ ] **market**. Locate the exact public spot market and check the asset behind its ticker.

## Project evidence

Field | Draft value | Evidence supplied
--- | --- | ---
name | `Example Orchard` | `https://evm.invalid` (2026-12-18)
symbol | `XORC` | `https://evm.invalid` (2026-12-18)
kind | `evm` | `https://evm.invalid` (2026-12-18)
network | `ethereum` | `https://explorer.invalid/ethereum/token/0x123abcde123abcde123abcde123abcde123abcde` (2026-12-18)
address | `0x123abcde123abcde123abcde123abcde123abcde` | `https://explorer.invalid/ethereum/token/0x123abcde123abcde123abcde123abcde123abcde` (2026-12-18)
decimals | `18` | `https://explorer.invalid/ethereum/token/0x123abcde123abcde123abcde123abcde123abcde` (2026-12-18)
website | `https://evm.invalid` | `https://evm.invalid` (2026-12-18)
explorer | `https://explorer.invalid/ethereum/token/0x123abcde123abcde123abcde123abcde123abcde` | `https://explorer.invalid/ethereum/token/0x123abcde123abcde123abcde123abcde123abcde` (2026-12-18)
wallet_record | `unknown` | unknown
logo | `unknown` | unknown
display | `unknown` | unknown
quote | `unknown` | unknown
market | `unknown` | unknown

## Trust Wallet sources and scope

- [W1] [Custom tokens](https://trustwallet.com/blog/academy/how-to-add-a-custom-token-using-trust-wallet), checked 2026-12-18. For supported token networks compare network, contract and token details. Manual visibility on one client establishes only that observation. Native support needs a separate network check.
- [W2] [Official asset repository](https://github.com/trustwallet/assets#readme), checked 2026-12-18. Logo and off-chain metadata review. The repository describes circulation and maturity considerations for new additions. Check the current intake rules separately before relying on any threshold.

Price diagnosis is a local troubleshooting procedure. These sources establish no universal provider, delivery time or guaranteed display. Keep API observations, client rendering and market evidence separate. Never transfer funds to test visibility.

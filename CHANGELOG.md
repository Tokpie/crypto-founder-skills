# Changelog

## Unreleased

- Updated the optional Tokpie link in the README so founders can review listing terms before opening the application form.

## 0.3.0 (2026-12-28)

- Added an offline circulating supply check for a single EVM or Solana token. Compare documented reserve wallets with a proposed update using two CSV files.
- Reported missing, extra and duplicate addresses, balance differences and the effect on implied circulation. Duplicate rows block totals until reviewed.
- Included a synthetic example, a per-wallet CSV report and regression tests for offsetting errors and mismatched snapshots.

## 0.2.0 (2026-12-21)

- Added an offline vesting schedule check with separate terms and schedule CSV files. No project profile or token contract is required.
- Reported early, missing and incorrect releases per group, including cases where the final totals agree.
- Added a synthetic example, a reference CSV, a full comparison and tests covering both cliff rules, integer rounding and calendar boundaries.
- Kept the five existing profile workflows and their sample documents unchanged.

## 0.1.0 (2026-12-18)

- Added five skills sharing one source-attributed asset profile.
- Added offline validation, conflict reporting, two distinct tracker drafts, exchange readiness priorities and a wallet diagnostic sequence.
- Added EVM, Solana and native examples, sample Markdown, safety checks and repeatable builds.
- Reviewed platform sources and checked local discovery in Codex CLI and Claude Code.

## Future ideas

- Generate a press kit from reviewed facts and rights-cleared media.
- Prepare explorer-specific metadata packages with a manual review step.

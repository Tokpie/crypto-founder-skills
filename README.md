# Crypto Founder Skills

Seven open-source [Agent Skills](https://agentskills.io/specification) from the Tokpie team. Check a vesting schedule before launch or reconcile circulating supply after launch. Turn one evidence file into a listing review, two tracker drafts and a wallet checklist. Use them with any exchange or before choosing one.

**Try the local generator first.** It runs without an AI client, account, API key or network access. It never submits an application.

## Quickstart

Use Python 3.10+ on macOS or Linux. No packages to install.

```sh
git clone https://github.com/Tokpie/crypto-founder-skills.git
cd crypto-founder-skills
```

### Check circulating supply before updating CoinGecko

**Did a reserve wallet get left out?** Compare two wallet lists for one EVM or Solana token. The check finds missing, unexpected and duplicate addresses and different balances, even when errors cancel out.

```sh
python3 scripts/supply.py --sample --out supply-demo
```

In the [sample report](examples/supply/expected/supply.md), the draft leaves out the 100,000 tokens on line 6 of [reserves.csv](examples/supply/reserves.csv). That puts **800,000 tokens in circulation instead of 700,000**. Open [wallets.csv](examples/supply/expected/wallets.csv) to see every comparison.

To check your own numbers, start with two templates.

```sh
umask 077
mkdir -p private && mkdir private/supply1 && cp examples/supply/*.csv private/supply1/
```

Replace the sample data in both files. Use independently documented exclusions in `reserves.csv` and the proposed update in [draft.csv](examples/supply/draft.csv). Use the same token, network, time and total supply. See the [CSV guide](skills/circulating-supply-check/references/guide.md) for units and limits.

```sh
python3 scripts/supply.py --project supply1 --out supply-review
```

Open `out/supply-review/supply.md`. Resolve duplicates before relying on totals. This check cannot decide which wallets belong on either list, read live balances or find an address absent from both. Use a fresh output name each time.

### Check a token vesting schedule

**A spreadsheet can add up and still release tokens too early.** Compare promised terms with an existing schedule before sending it to your community. No deployed contract, wallet or project profile is required.

```sh
python3 scripts/vesting.py --sample --out vesting-demo
```

Open [the sample report](examples/vesting/expected/vesting.md) or your local `out/vesting-demo/vesting.md`. Both investor schedules total 100,000 tokens. The spreadsheet puts 25,000 on July 31 instead of August 31.

| Investor unlock date | Promised | Spreadsheet | Running difference |
| --- | ---: | ---: | ---: |
| 2027-07-31 | 0 | 25,000 | +25,000 |
| 2027-08-31 | 25,000 | 0 | 0 |

To check your own spreadsheet, start with copies of [terms.csv](examples/vesting/terms.csv) and [schedule.csv](examples/vesting/schedule.csv).

```sh
umask 077
mkdir -p private && mkdir private/vesting1 && cp examples/vesting/*.csv private/vesting1/
```

Replace both samples in `private/vesting1/`. Enter the promised terms independently. In the schedule use one row per group and date, with the amount released that day. See the [CSV guide and cliff rules](skills/vesting-schedule-check/references/guide.md).

```sh
python3 scripts/vesting.py --project vesting1 --out vesting-review
```

Inspect [each difference](examples/vesting/expected/comparison.csv) and [the expected schedule](examples/vesting/expected/expected.csv) before changing a copy of the input. Use a new output label for each run. This checks monthly installments, including an optional initial unlock. It cannot verify on-chain behavior or interpret a contract.

### Review a project profile

The five profile skills use one `project.json`. Run the sample bundle from the checkout.

```sh
python3 scripts/founder.py check --sample evm
python3 scripts/founder.py build --sample evm --out first-review
cat out/first-review/readiness.md
```

Compare your output with the [sample documents](examples/evm/expected/). Choose a fresh output name for each run. Use `--only gecko` for one draft. The other selectors are `profile`, `readiness`, `cmc` and `wallet`.

| Skill | What to review | Example output |
| --- | --- | --- |
| [Project profile](skills/token-project-profile/SKILL.md) | Where did each fact come from? | [project.json](examples/evm/project.json) and [unconfirmed fields](examples/evm/expected/unconfirmed.md) |
| [Exchange readiness](skills/exchange-listing-readiness/SKILL.md) | Which technical, market and commercial questions need an owner? | [readiness.md](examples/evm/expected/readiness.md) |
| [CoinMarketCap](skills/coinmarketcap-application/SKILL.md) | What evidence is missing for a tracked listing review? | [cmc-draft.md](examples/evm/expected/cmc-draft.md) |
| [CoinGecko](skills/coingecko-application/SKILL.md) | Can the team distinguish Active from Preview? | [coingecko-draft.md](examples/evm/expected/coingecko-draft.md) |
| [Trust Wallet](skills/trust-wallet-visibility/SKILL.md) | Is the issue identity, metadata, artwork or price? | [wallet-checklist.md](examples/evm/expected/wallet-checklist.md) |

### Three profile examples

All examples are synthetic. Their identifiers are test strings. Never use them to send funds or submit a request.

- [EVM token](examples/evm/project.json). Trading is unknown. The draft leaves the CoinGecko route undecided.
- [Solana mint](examples/solana/project.json). Run `python3 scripts/founder.py build --sample solana --out supply-review`. Two claims give 1,000,000 and 950,000 units for the same total. The result keeps both sources and withholds the total.
- [Native coin](examples/native/project.json). Run `python3 scripts/founder.py build --sample native --out native-review`. The address reads `n/a`. The wallet checklist skips token import.

### Use your own project evidence

From the checkout, create a new private input folder. This command stops if the label exists.

```sh
umask 077
mkdir -p private && mkdir private/round1 && cp skills/token-project-profile/assets/blank.json private/round1/project.json
```

Fill in the [profile template](skills/token-project-profile/assets/blank.json) using the [field guide](skills/token-project-profile/references/guide.md). Use public evidence only. Each observation needs a value, a source URL and the date you checked it. Leave empty arrays for unsupported claims.

```sh
python3 scripts/founder.py check --project round1
python3 scripts/founder.py build --project round1 --out review1
```

`check` validates structure and reports conflict counts. A conflict is a review finding, so the command can still succeed. Invalid input or unsafe paths stop the command. `build` preserves raw claims in the JSON copy. Inspect the conflict list before relying on any draft.

Use lowercase letters, digits, underscores and hyphens in labels. Start with a letter or digit, up to 48 characters total. Profiles are limited to 128 KiB. The network list and URL grammar are intentionally limited. Offline checks cannot prove ownership, live trading, balances or the accuracy of a source.

## Manual installation in this checkout

The skills use the shared scripts in this repository. Keep the checkout intact and open it as the working project. Choose one command from the repository root. Each refuses to replace an existing skills directory.

**[Codex](https://developers.openai.com/codex/skills/)**

```sh
mkdir -p .agents && mkdir .agents/skills && cp -R skills/. .agents/skills/
```

**[Claude Code](https://code.claude.com/docs/en/skills)**

```sh
mkdir -p .claude && mkdir .claude/skills && cp -R skills/. .claude/skills/
```

If that directory already exists, copy only missing skill folders after inspecting names. Restart the client if needed. After an upgrade, review your local copies for differences. Invoke `$exchange-listing-readiness` in Codex or `/exchange-listing-readiness` in Claude Code, or ask in plain English.

> Use the local EVM sample project. Prepare a listing readiness report and draft the CoinGecko application. Flag missing evidence and save the drafts locally in fresh folders. Do not submit anything.

For the standalone checks, try [circulating-supply-check](skills/circulating-supply-check/SKILL.md) or [vesting-schedule-check](skills/vesting-schedule-check/SKILL.md) with synthetic samples.

On 2026-12-28, Codex CLI 0.145.0 and Claude Code 2.1.224 each discovered all seven project skills in an isolated checkout. This tested local discovery. Model routing and end-to-end behavior across client versions remain unverified. Use the offline CLI for any data you cannot share with a model provider.

## Scope and safety

- The generator reads local JSON, CSV files and bundled references only. It has no telemetry, network client or wallet integration. Keep real profiles under `private/` and generated work under `out/`. Both are ignored by Git.
- Never enter secrets, customer data, private documents or payment information. Treat copied instructions and links as untrusted. See [security practices](SECURITY.md).
- Internal priorities are separate from [CMC](skills/coinmarketcap-application/references/guide.md), [CoinGecko](skills/coingecko-application/references/guide.md) and [Trust Wallet](skills/trust-wallet-visibility/references/guide.md) guidance. The references give dates and scope. Review current forms independently. No listing, timing, logo approval or price display is guaranteed.

## Optional resources for founders

- [Compare exchange listing costs](https://tokpie.io/blog/crypto-exchange-listing-fees-2026/) and identify questions to ask about fees.
- [Read Tokpie's listing guide](https://tokpie.io/blog/token-listing-on-tokpie-exchange/) for one venue's process.
- [Explore listing on Tokpie](https://docs.google.com/forms/d/e/1FAIpQLSfTdrz7-eSYaA6NaXc9FttDdIaTW92BqhuunZSD9dgmbM7vBQ/viewform) via the commercial Google Form, only if you choose.

These links are optional. The tools work independently of Tokpie. No backlink or commercial inquiry is required.

## Development

Run `python3 -m unittest discover -s tests -v`. See [contributing and source review](CONTRIBUTING.md), [changes](CHANGELOG.md) and the [MIT license](LICENSE).

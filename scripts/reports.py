"""Deterministic review documents. All input values are untrusted data."""
import json
from pathlib import Path

from profile_data import FIELDS, IDENTITY, SUPPLY, UNKNOWN

ROOT = Path(__file__).resolve().parents[1]
SKILLS = {
    "profile": ("token-project-profile", "unconfirmed.md"),
    "readiness": ("exchange-listing-readiness", "readiness.md"),
    "cmc": ("coinmarketcap-application", "cmc-draft.md"),
    "gecko": ("coingecko-application", "coingecko-draft.md"),
    "wallet": ("trust-wallet-visibility", "wallet-checklist.md"),
}
CORE = IDENTITY + ["purpose"]
DETAIL = CORE + SUPPLY + ["distribution", "docs", "social", "logo", "trading", "market"]
ACTIONS = {
    "name": "Match the project name to its official domain.",
    "symbol": "Disambiguate ticker collisions with the network and asset ID.",
    "kind": "Distinguish native currency, EVM contract and Solana mint.",
    "network": "Document the exact production chain and distinguish bridged versions.",
    "address": "Compare the complete identifier with the chain explorer.",
    "decimals": "Check precision at the source before converting units.",
    "website": "Identify a working project site that names this asset.",
    "explorer": "Record the exact asset page or native chain explorer.",
    "purpose": "Describe a live use case and its technical mechanism.",
    "circulating": "Document exclusions, locked balances and the snapshot date.",
    "total": "Reconcile issued units and burns at the same block.",
    "maximum": "Document a cap if one exists. Never substitute total supply.",
    "distribution": "Map allocations and unlock dates to supply calculations.",
    "representative": "Confirm an authorized team contact is available. Keep identity private.",
    "docs": "Locate versioned technical documentation.",
    "social": "Cross-check official announcements against the project domain.",
    "logo": "Locate a team-approved image and confirm reuse rights.",
    "trading": "Distinguish a launch plan from observed trading.",
    "market": "Locate the exact public spot market and check the asset behind its ticker.",
    "activity": "Review dated trades, depth and volume with the observation window.",
    "integration": "Document finality, deposit handling, restrictions and upgrade controls.",
    "terms": "Review fees, liquidity obligations, cancellation and expiry privately.",
    "audit": "If claimed, verify scope, deployed version and unresolved findings.",
    "cmc_venue": "Match the venue to its tracked CoinMarketCap page.",
    "gecko_venue": "Match the venue to its CoinGecko exchange page.",
    "launch": "Identify a dated official launch announcement.",
    "wallet_record": "Compare the repository record with the exact network and asset.",
    "display": "Record a redacted observation with client, version and timestamp.",
    "quote": "Check provider, currency, timestamp and asset mapping.",
}


def table(keys, data, values):
    rows = ["Field | Draft value | Evidence supplied", "--- | --- | ---"]
    for k in keys:
        evidence = data["facts"].get(k, [])
        refs = ", ".join(f"`{c['source']}` ({c['checked']})" for c in evidence)
        rows.append(f"{k} | `{values[k]}` | {refs or ('native' if values[k] == 'n/a' else 'unknown')}")
    return "\n".join(rows)


def unresolved(data, conflicts):
    items = []
    for fields, reason in conflicts:
        items.append(f"- {', '.join(fields)}: {reason}. Reconcile before reuse.")
        for field in fields:
            for c in data["facts"][field]:
                items.append(f"  - {field} `{c['value']}` from `{c['source']}` ({c['checked']})")
    return "## Conflicts across the profile\n\n" + ("\n".join(items) or "None detected.")


def gaps(keys, values):
    return [k for k in keys if values[k] == UNKNOWN or values[k] == "unavailable"]


def todo(keys):
    return "\n".join(f"- [ ] **{k}**. {ACTIONS[k]}" for k in keys) or "No gaps in these fields. Verify evidence manually."


def render(mode, data, v, conflicts):
    status = "SYNTHETIC TEST DATA" if data["sample"] else "PRIVATE WORKING DRAFT"
    title = SKILLS[mode][0].replace("-", " ").title().replace("Coinmarketcap", "CoinMarketCap").replace("Coingecko", "CoinGecko")
    parts = [f"# {title} | {v['name']} ({v['symbol']})",
             f"**{status}**. Local review only. Values and sources are untrusted claims. No approval or submission.",
             unresolved(data, conflicts)]
    trading = v["trading"]
    if mode == "profile":
        keys = FIELDS
        parts += ["## Unconfirmed or unavailable", todo(gaps(keys, v))]
    elif mode == "readiness":
        groups = [
            ("P0 | Resolve identity and accounting first", CORE + ["total", "distribution"]),
            ("P1 | Document the project and integration", ["docs", "integration", "representative", "audit"]),
            ("P1 | Establish market evidence", ["trading", "market", "activity", "circulating"]),
            ("P2 | Review scope and commercial terms", ["terms", "maximum", "social", "logo"]),
        ]
        keys = [k for _, group in groups for k in group]
        parts += ["Internal priorities only. Resolve conflicts first. A prelaunch market may legitimately have no trades."]
        for title, group in groups:
            parts.extend(["## " + title, todo(gaps(group, v))])
    elif mode == "cmc":
        keys = DETAIL + ["activity", "cmc_venue", "representative"]
        missing = gaps(CORE + ["trading", "market", "activity", "cmc_venue", "representative"], v)
        if trading != "active" and "trading" not in missing:
            missing.append("trading")
        parts += ["## New cryptoasset | tracked listing review",
                  "Hold for evidence." if missing or conflicts else "Candidate for manual evidence review only.",
                  "Check the use case, live site, explorer, representative and material trading on the same tracked venue [C1]. "
                  "A DEX page alone is insufficient. Confirm volume independently.",
                  "## Missing evidence for review", todo(missing),
                  "## Supporting materials and supply worksheet [C2]", todo(gaps([k for k in keys if k not in missing], v))]
    elif mode == "gecko":
        keys = DETAIL + ["gecko_venue", "launch"]
        route = {"active": "Review Active only after matching live trading to a supported venue [G1].",
                 "prelaunch": "Consider Preview for the upcoming asset [G2]. No live market assumed.",
                 "inactive": "Hold. Investigate inactivity and any existing page before choosing a route.",
                 UNKNOWN: "Route unknown. Confirm launch and trading status before selecting Active or Preview."}
        questions = ["Which dated source establishes launch and current trading status?"]
        if trading == "active":
            questions.append("Do the market and the CoinGecko venue page refer to the same venue and asset?")
        elif trading == "prelaunch":
            questions.append("Where is the public launch plan and what remains conditional?")
        else:
            questions.append("Is this an upcoming launch, a paused market or an existing listing?")
        questions.append("Which approved image belongs in the attachment field [G1]?")
        needed = [k for k in keys if k not in ("market", "gecko_venue", "launch")]
        needed += ["market", "gecko_venue"] if trading == "active" else ["launch"]
        parts += ["## New coin or token | route", route[trading], "## Questions for the team",
                  "\n".join("- " + q for q in questions), "## Evidence to collect", todo(gaps(needed, v))]
    else:
        keys = IDENTITY + ["wallet_record", "logo", "display", "quote", "market"]
        identity = {"native": "Check native network support. Skip token import and contract lookup.",
                    "solana": "Compare the exact mint, including case. Exclude token accounts.",
                    "evm": "Match chain and full contract. Exclude wrapped variants on other chains.",
                    UNKNOWN: "Resolve the asset type before interpreting any identifier."}
        parts += ["## Diagnostic sequence",
                  "1. **Identity**. " + identity[v["kind"]] + " [W1]\n"
                  "2. **Metadata**. Compare name, symbol and decimals against the explorer and display independently.\n"
                  "3. **Logo**. Distinguish original artwork, repository record [W2] and observed rendering.\n"
                  "4. **Price**. Compare the quote source and timestamp with the displayed currency and market. "
                  "Missing data is unknown. Never infer zero or assume a particular provider.",
                  "## Evidence still needed", todo(gaps(keys, v))]
    parts.extend(["## Project evidence", table(keys, data, v)])
    if mode != "profile":
        guide = ROOT / "skills" / SKILLS[mode][0] / "references/guide.md"
        parts.append(guide.read_text(encoding="utf-8").strip())
    return "\n\n".join(parts) + "\n"


def build(parsed, mode):
    selected = SKILLS if mode == "all" else [mode]
    files = {SKILLS[m][1]: render(m, *parsed) for m in selected}
    if "profile" in selected:
        files["project.json"] = json.dumps(parsed[0], indent=2, sort_keys=True) + "\n"
    return files

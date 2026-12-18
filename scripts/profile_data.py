"""Validate a single asset snapshot. No network, rendering or file access."""
from datetime import date
from decimal import Decimal
import json
import re
from urllib.parse import urlsplit

UNKNOWN = "unknown"
NETWORKS = {
    "evm": {"ethereum", "base", "polygon", "bsc", "arbitrum"},
    "solana": {"solana"},
    "native": {"bitcoin", "ethereum", "solana", "bsc", "base", "polygon", "arbitrum", "example-chain"},
}
IDENTITY = "name symbol kind network address decimals website explorer".split()
SUPPLY = "circulating total maximum".split()
LINKS = set(("website explorer docs social logo market activity cmc_venue gecko_venue "
             "integration terms distribution audit wallet_record quote display launch").split())
FIELDS = IDENTITY + SUPPLY + ["purpose", "representative", "trading"] + sorted(LINKS - set(IDENTITY))
ENUM = {"kind": set(NETWORKS), "network": set.union(*NETWORKS.values()),
        "trading": {"active", "prelaunch", "inactive"}, "representative": {"available", "unavailable"}}
BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
HOST = r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def url(value, sample):
    require(re.fullmatch(r"https://[a-zA-Z0-9./_~?=&+#%-]{3,500}", value), "unsafe URL syntax")
    parts = urlsplit(value)
    host = parts.hostname or ""
    require(len(host) <= 253 and re.fullmatch(HOST, host), "expected public DNS name")
    require(not host.endswith((".local", ".lan", ".internal", ".localhost", ".home", ".arpa", ".onion")),
            "local host")
    require(not re.search(r"(?i)%(?![a-f0-9]{2})|%(?:0.|1.|7f|5c|2e|2f|25)", value)
            and ".." not in parts.path.split("/"), "unsafe path")
    if sample:
        require(host.endswith(".invalid"), "samples must use .invalid")
    else:
        require(not host.endswith((".invalid", ".test", ".example")), "example hostname")


EXPLORERS = {
    "etherscan.io": "ethereum", "basescan.org": "base", "bscscan.com": "bsc",
    "polygonscan.com": "polygon", "arbiscan.io": "arbitrum",
    "solscan.io": "solana", "explorer.solana.com": "solana",
}
TRACKERS = {"cmc_venue": "coinmarketcap.com", "gecko_venue": "coingecko.com"}


def check_context(field, value, network, sample):
    parts = urlsplit(value)
    host = parts.hostname.removeprefix("www.")
    if field in TRACKERS and not sample:
        require(host == TRACKERS[field] and re.search(r"/exchanges/[^/]+", parts.path),
                f"expected {field} exchange page")
    if field == "explorer":
        if network != UNKNOWN and host in EXPLORERS:
            require(EXPLORERS[host] == network, "explorer network mismatch")
        require(not re.search(r"testnet|devnet|sepolia|holesky|goerli|amoy", value, re.I),
                "expected production explorer")


def valid_mint(value):
    if not 32 <= len(value) <= 44 or any(c not in BASE58 for c in value):
        return False
    number = 0
    for c in value:
        number = number * 58 + BASE58.index(c)
    zeros = len(value) - len(value.lstrip("1"))
    return number > 0 and zeros + (number.bit_length() + 7) // 8 == 32


def check_value(field, value, sample):
    require(type(value) is str and value and value == value.strip() and value != UNKNOWN,
            f"invalid value for {field}")
    if field in LINKS:
        url(value, sample)
    elif field in ENUM:
        require(value in ENUM[field], f"unsupported {field}")
    elif field in SUPPLY:
        require(re.fullmatch(r"(0|[1-9][0-9]{0,77})(\.[0-9]{1,36})?", value), "invalid supply")
    elif field == "decimals":
        require(re.fullmatch(r"0|[1-9][0-9]{0,2}", value) and int(value) <= 255, "invalid decimals")
    elif field == "address":
        require((re.fullmatch("0x[0-9a-fA-F]{40}", value) and int(value, 16))
                or valid_mint(value), "invalid contract or mint")
    elif field == "symbol":
        require(re.fullmatch("[A-Za-z0-9]{1,16}", value), "invalid symbol")
    else:
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,.'()-]{0,239}", value), "use short plain English")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def parse(raw, sample):
    data = json.loads(raw, object_pairs_hook=unique)
    require(type(data) is dict and set(data) == {"sample", "facts"} and data["sample"] is sample,
            "incorrect profile type or keys")
    facts = data["facts"]
    require(type(facts) is dict and facts.keys() <= set(FIELDS), "unsupported fact")
    values = dict.fromkeys(FIELDS, UNKNOWN)
    conflicts = []
    for field in FIELDS:
        claims = facts.get(field, [])
        require(type(claims) is list and len(claims) <= 8, f"invalid claims for {field}")
        for item in claims:
            require(type(item) is dict and set(item) == {"value", "source", "checked"},
                    f"invalid evidence for {field}")
            check_value(field, item["value"], sample)
            require(type(item["source"]) is str, "expected source URL")
            url(item["source"], sample)
            stamp = item["checked"]
            require(type(stamp) is str and re.fullmatch(r"\d{4}-\d\d-\d\d", stamp)
                    and date.fromisoformat(stamp) <= date.today(), "invalid evidence date")
        distinct = {c["value"] for c in claims}
        if len(distinct) > 1:
            conflicts.append(([field], "sources disagree"))
        elif distinct:
            values[field] = distinct.pop()

    kind, network, address = (values[k] for k in ("kind", "network", "address"))
    if kind != UNKNOWN and network != UNKNOWN:
        require(network in NETWORKS[kind], "network mismatch")
    require(sample or network != "example-chain", "test network")
    for field in ("explorer", *TRACKERS):
        for item in facts.get(field, []):
            check_context(field, item["value"], network, sample)
    if kind == "native":
        require(not facts.get("address"), "native coins have no contract")
        values["address"] = "n/a"
    for claim in facts.get("address", []):
        if kind == "solana":
            require(valid_mint(claim["value"]), "invalid Solana mint")
        if kind == "evm":
            require(claim["value"].startswith("0x"), "invalid EVM contract")
    if address != UNKNOWN and values["explorer"] != UNKNOWN and kind in ("evm", "solana"):
        parts = urlsplit(values["explorer"]).path.split("/")
        if kind == "evm":
            parts = [p.lower() for p in parts]
            address = address.lower()
        require(address in parts, "explorer must identify this exact asset")
    for i, low in enumerate(SUPPLY):
        for high in SUPPLY[i+1:]:
            if UNKNOWN not in (values[low], values[high]) and Decimal(values[low]) > Decimal(values[high]):
                conflicts.append(([low, high], f"{low} exceeds {high}"))
    for fields, _ in conflicts:
        for field in fields:
            values[field] = UNKNOWN
    return data, values, conflicts

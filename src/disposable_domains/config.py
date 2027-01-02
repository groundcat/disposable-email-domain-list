from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


DEFAULT_RESOLVERS = (
    "1.1.1.1",
    "1.0.0.1",
    "8.8.8.8",
    "8.8.4.4",
    "9.9.9.9",
    "149.112.112.112",
    "208.67.222.222",
    "208.67.220.220",
)

# Resolvers run by the same operator share filtering and outages, so they count
# as one opinion. Addresses not listed here count as their own operator.
RESOLVER_OPERATORS = {
    "1.1.1.1": "cloudflare",
    "1.0.0.1": "cloudflare",
    "8.8.8.8": "google",
    "8.8.4.4": "google",
    "9.9.9.9": "quad9",
    "149.112.112.112": "quad9",
    "208.67.222.222": "opendns",
    "208.67.220.220": "opendns",
}

PUBLIC_SUFFIX_LIST_URL = "https://publicsuffix.org/list/public_suffix_list.dat"


@dataclass(frozen=True)
class Paths:
    root: Path
    sources: Path
    allowlist: Path
    inactive_cache: Path
    domains_txt: Path
    domains_json: Path
    unscanned_txt: Path
    unscanned_json: Path

    @classmethod
    def from_root(cls, root: Path) -> "Paths":
        root = root.resolve()
        return cls(
            root=root,
            sources=root / "config" / "sources.txt",
            allowlist=root / "allowlist.txt",
            inactive_cache=root / "cache" / "inactive_domains.txt",
            domains_txt=root / "domains.txt",
            domains_json=root / "domains.json",
            unscanned_txt=root / "domains_unscanned.txt",
            unscanned_json=root / "domains_unscanned.json",
        )

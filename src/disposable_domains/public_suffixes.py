from __future__ import annotations

import logging

import requests

from .config import PUBLIC_SUFFIX_LIST_URL

LOGGER = logging.getLogger(__name__)

ICANN_BEGIN = "// ===BEGIN ICANN DOMAINS==="
ICANN_END = "// ===END ICANN DOMAINS==="
MIN_RULES = 5000


def fetch_public_suffixes(url: str = PUBLIC_SUFFIX_LIST_URL, timeout: float = 30.0) -> set[str] | None:
    """Return the ICANN rules of the Public Suffix List, or None when it cannot be used."""
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "disposable-domain-updater/0.1"})
        response.raise_for_status()
        content = response.content.decode("utf-8")
    except (requests.RequestException, UnicodeDecodeError) as exc:
        LOGGER.warning("Public Suffix List unavailable: %s", exc)
        return None

    rules = parse_public_suffixes(content)
    if len(rules) < MIN_RULES:
        LOGGER.warning("Public Suffix List looks incomplete: %s ICANN rules from %s", len(rules), url)
        return None
    LOGGER.info("Fetched %s ICANN public suffix rules from %s", len(rules), url)
    return rules


def parse_public_suffixes(content: str) -> set[str]:
    """Collect the ICANN rules, in the punycode form used for domains.

    Private rules are shared hosts such as ddns.net, which sources may list on purpose.
    Returns no rules when either section marker is missing.
    """
    _, begin, rest = content.partition(ICANN_BEGIN)
    section, end, _ = rest.partition(ICANN_END)
    if not begin or not end:
        return set()

    rules: set[str] = set()
    for line in section.splitlines():
        rule = line.split(maxsplit=1)[0].lower() if line.strip() else ""
        if not rule or rule.startswith("//"):
            continue
        prefix = next((mark for mark in ("*.", "!") if rule.startswith(mark)), "")
        try:
            rules.add(prefix + rule.removeprefix(prefix).encode("idna").decode("ascii"))
        except UnicodeError:
            LOGGER.warning("Ignoring invalid public suffix rule %s", rule)
    return rules


def is_public_suffix(domain: str, rules: set[str]) -> bool:
    if f"!{domain}" in rules:
        return False
    _, _, parent = domain.partition(".")
    return domain in rules or f"*.{parent}" in rules


def remove_public_suffixes(domains: set[str], rules: set[str]) -> set[str]:
    return {domain for domain in domains if not is_public_suffix(domain, rules)}

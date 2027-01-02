import pytest
import requests

from disposable_domains import public_suffixes
from disposable_domains.public_suffixes import (
    fetch_public_suffixes,
    is_public_suffix,
    parse_public_suffixes,
    remove_public_suffixes,
)

CONTENT = """// comment
// ===BEGIN ICANN DOMAINS===
my.id
*.ck
!www.ck
个人.hk  trailing text
// ===END ICANN DOMAINS===
// ===BEGIN PRIVATE DOMAINS===
ddns.net
// ===END PRIVATE DOMAINS===
"""


@pytest.mark.parametrize(
    ("domain", "expected"),
    [
        ("my.id", True),
        ("shop.my.id", False),
        ("ddns.net", False),
        ("other.net", False),
        ("anything.ck", True),
        ("shop.anything.ck", False),
        ("www.ck", False),
        ("xn--ciqpn.hk", True),
    ],
)
def test_is_public_suffix_follows_the_list_rules(domain, expected):
    assert is_public_suffix(domain, parse_public_suffixes(CONTENT)) is expected


def test_remove_public_suffixes_keeps_domains_below_them_and_private_suffixes():
    rules = parse_public_suffixes(CONTENT)

    assert remove_public_suffixes({"my.id", "shop.my.id", "ddns.net", "me.ddns.net"}, rules) == {
        "shop.my.id",
        "ddns.net",
        "me.ddns.net",
    }


def fake_get(content, status=200):
    def get(url, **kwargs):
        response = requests.Response()
        response.status_code = status
        response._content = content.encode("utf-8")
        return response

    return get


def test_fetch_public_suffixes_accepts_a_complete_list(monkeypatch):
    monkeypatch.setattr(public_suffixes, "MIN_RULES", 4)
    monkeypatch.setattr(public_suffixes.requests, "get", fake_get(CONTENT))

    assert fetch_public_suffixes() == {"my.id", "*.ck", "!www.ck", "xn--ciqpn.hk"}


@pytest.mark.parametrize(
    ("content", "status", "min_rules"),
    [
        (CONTENT, 500, 4),
        (CONTENT, 200, 5),
        (CONTENT.replace("// ===BEGIN ICANN DOMAINS===", ""), 200, 1),
        (CONTENT.replace("// ===END ICANN DOMAINS===", ""), 200, 1),
    ],
)
def test_fetch_public_suffixes_rejects_failures(monkeypatch, content, status, min_rules):
    monkeypatch.setattr(public_suffixes, "MIN_RULES", min_rules)
    monkeypatch.setattr(public_suffixes.requests, "get", fake_get(content, status))

    assert fetch_public_suffixes() is None


def test_fetch_public_suffixes_handles_connection_errors(monkeypatch):
    def fail(url, **kwargs):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(public_suffixes.requests, "get", fail)

    assert fetch_public_suffixes() is None

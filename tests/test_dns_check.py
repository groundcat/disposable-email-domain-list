import threading
import time

import pytest

from disposable_domains.config import DEFAULT_RESOLVERS, RESOLVER_OPERATORS
from disposable_domains.dns_check import DnsStatus, classify_domain, scan_domains


def test_classify_domain_active_when_any_resolver_finds_mx(monkeypatch):
    queried = []
    responses = {"1.1.1.1": "no_mx", "8.8.8.8": "mx"}

    def fake_query(domain, resolver):
        queried.append(resolver)
        return responses[resolver]

    monkeypatch.setattr("disposable_domains.dns_check.query_mx", fake_query)

    result = classify_domain("example.com", resolvers=("1.1.1.1", "8.8.8.8"))

    assert result.status is DnsStatus.ACTIVE
    assert queried == ["1.1.1.1", "8.8.8.8"]


def test_classify_domain_inactive_only_on_conclusive_consensus(monkeypatch):
    responses = {"1.1.1.1": "no_mx", "8.8.8.8": "nxdomain"}
    monkeypatch.setattr("disposable_domains.dns_check.query_mx", lambda domain, resolver: responses[resolver])

    result = classify_domain("example.com", resolvers=("1.1.1.1", "8.8.8.8"))

    assert result.status is DnsStatus.INACTIVE


@pytest.mark.parametrize(
    ("responses", "expected"),
    [
        ({"1.1.1.1": "no_mx", "8.8.8.8": "timeout"}, DnsStatus.UNKNOWN),
        ({"1.1.1.1": "timeout", "8.8.8.8": "timeout", "9.9.9.9": "timeout"}, DnsStatus.UNKNOWN),
        ({"1.1.1.1": "no_nameservers", "8.8.8.8": "error:YXDOMAIN"}, DnsStatus.UNKNOWN),
        # Both Quad9 addresses blocking a domain is still one operator's opinion.
        ({"1.1.1.1": "timeout", "9.9.9.9": "nxdomain", "149.112.112.112": "nxdomain"}, DnsStatus.UNKNOWN),
        ({"1.1.1.1": "timeout", "8.8.8.8": "nxdomain", "9.9.9.9": "nxdomain"}, DnsStatus.INACTIVE),
        ({"1.1.1.1": "nxdomain", "8.8.8.8": "nxdomain", "9.9.9.9": "mx"}, DnsStatus.ACTIVE),
    ],
)
def test_classify_domain_needs_two_operators_to_be_inactive(monkeypatch, responses, expected):
    monkeypatch.setattr("disposable_domains.dns_check.query_mx", lambda domain, resolver: responses[resolver])

    assert classify_domain("example.com", resolvers=tuple(responses)).status is expected


def test_every_default_resolver_has_an_operator():
    assert set(DEFAULT_RESOLVERS) == set(RESOLVER_OPERATORS)


def test_scan_domains_logs_resolver_outcomes(monkeypatch, caplog):
    responses = {"1.1.1.1": "timeout", "8.8.8.8": "no_mx"}
    monkeypatch.setattr("disposable_domains.dns_check.query_mx", lambda domain, resolver: responses[resolver])

    with caplog.at_level("INFO"):
        scan_domains({"a.example", "b.example"}, resolvers=("1.1.1.1", "8.8.8.8"), workers=2)

    assert "Resolver 1.1.1.1 outcomes: timeout=2" in caplog.text
    assert "All resolver outcomes: no_mx=2, timeout=2" in caplog.text
    assert "unknown=2" in caplog.text


def test_scan_domains_uses_bounded_concurrency(monkeypatch):
    active_threads = 0
    peak_threads = 0
    lock = threading.Lock()

    def fake_classify(domain, resolvers):
        nonlocal active_threads, peak_threads
        with lock:
            active_threads += 1
            peak_threads = max(peak_threads, active_threads)
        time.sleep(0.01)
        with lock:
            active_threads -= 1
        return type(
            "Result",
            (),
            {"domain": domain, "status": DnsStatus.INACTIVE, "resolver_results": {}},
        )()

    monkeypatch.setattr("disposable_domains.dns_check.classify_domain", fake_classify)

    active, inactive, unknown = scan_domains({f"d{i}.example" for i in range(20)}, workers=4)

    assert active == set()
    assert len(inactive) == 20
    assert unknown == set()
    assert peak_threads <= 4
    assert peak_threads > 1

import json
import shutil
from pathlib import Path

import pytest

from disposable_domains.config import Paths
from disposable_domains.pipeline import run_update


@pytest.mark.parametrize("suffixes_available", [True, False])
def test_run_update_writes_sorted_outputs_and_cache(monkeypatch, suffixes_available):
    tmp_path = Path("tests/.tmp_pipeline").resolve()
    if tmp_path.exists():
        shutil.rmtree(tmp_path)
    tmp_path.mkdir(parents=True)

    paths = Paths(
        root=tmp_path,
        sources=tmp_path / "config" / "sources.txt",
        allowlist=tmp_path / "allowlist.txt",
        inactive_cache=tmp_path / "cache" / "inactive_domains.txt",
        domains_txt=tmp_path / "domains.txt",
        domains_json=tmp_path / "domains.json",
        unscanned_txt=tmp_path / "domains_unscanned.txt",
        unscanned_json=tmp_path / "domains_unscanned.json",
    )
    paths.sources.parent.mkdir()
    paths.sources.write_text("https://example.test/feed.txt\n", encoding="utf-8")
    paths.allowlist.write_text("legit.example\nlegit.example\n", encoding="utf-8")
    paths.inactive_cache.parent.mkdir()
    paths.inactive_cache.write_text("old-dead.example\n", encoding="utf-8")

    paths.domains_txt.write_text("unknown.example\n", encoding="utf-8")

    monkeypatch.setattr(
        "disposable_domains.pipeline.fetch_all",
        lambda sources: (
            {"active.example", "dead.example", "unknown.example", "unknown-new.example", "legit.example", "old-dead.example",
             "sub.active.example", "sub.legit.example",
             "suffix.example", "child.suffix.example"},
            [],
        ),
    )
    monkeypatch.setattr(
        "disposable_domains.pipeline.scan_domains",
        lambda domains, resolvers, workers: ({"active.example", "sub.active.example"}, {"dead.example"}, {"unknown.example", "unknown-new.example"}),
    )
    monkeypatch.setattr(
        "disposable_domains.pipeline.fetch_public_suffixes",
        lambda: {"example", "suffix.example"} if suffixes_available else None,
    )
    paths.unscanned_txt.write_text("previous.example\n", encoding="utf-8")
    paths.unscanned_json.write_text('["previous.example"]\n', encoding="utf-8")

    summary = run_update(paths, workers=1)

    assert summary.output == 3
    assert paths.allowlist.read_text(encoding="utf-8") == "legit.example\n"
    assert paths.domains_txt.read_text(encoding="utf-8") == "active.example\nsub.active.example\nunknown.example\n"
    assert paths.domains_json.read_text(encoding="utf-8") == '["active.example","sub.active.example","unknown.example"]\n'
    cached = paths.inactive_cache.read_text(encoding="utf-8").splitlines()
    assert "dead.example" in cached
    assert not {"unknown.example", "unknown-new.example"} & set(cached)
    assert (summary.unknown_kept, summary.unknown_not_listed) == (1, 1)

    unscanned = paths.unscanned_txt.read_text(encoding="utf-8").splitlines()
    assert json.loads(paths.unscanned_json.read_text(encoding="utf-8")) == unscanned
    if suffixes_available:
        # Cached and unknown domains stay, subdomains of listed domains go, and neither
        # an allowlisted parent nor a public suffix swallows the domains below it.
        assert unscanned == [
            "active.example",
            "child.suffix.example",
            "dead.example",
            "old-dead.example",
            "sub.legit.example",
            "unknown-new.example",
            "unknown.example",
        ]
        assert summary.unscanned == len(unscanned)
    else:
        assert unscanned == ["previous.example"]
        assert summary.unscanned is None

    shutil.rmtree(tmp_path)

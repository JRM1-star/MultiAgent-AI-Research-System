import pytest

import cache


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(cache, "DB_PATH", tmp_path / "c.db")


def test_roundtrip_and_key_normalization():
    cache.put("  Quantum   Computing ", {"report": "r"})
    assert cache.get("quantum computing") == {"report": "r"}
    assert cache.get("other topic") is None


def test_ttl_expiry(monkeypatch):
    cache.put("t", {"x": 1})
    monkeypatch.setattr(cache, "TTL", -1)
    assert cache.get("t") is None


def test_daily_limit(monkeypatch):
    monkeypatch.setattr(cache, "DAILY_LIMIT", 2)
    assert cache.within_limit()
    cache.record_run()
    cache.record_run()
    assert cache.runs_today() == 2 and not cache.within_limit()
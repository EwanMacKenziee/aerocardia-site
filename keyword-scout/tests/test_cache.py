from datetime import date, timedelta

from scout.cache import Cache


def test_set_then_get_returns_same_value(tmp_path):
    cache = Cache(tmp_path / "cache.sqlite3")
    cache.set("endpoint", {"a": 1}, {"result": "x"})
    assert cache.get("endpoint", {"a": 1}) == {"result": "x"}
    cache.close()


def test_different_params_are_different_cache_entries(tmp_path):
    cache = Cache(tmp_path / "cache.sqlite3")
    cache.set("endpoint", {"a": 1}, {"result": "x"})
    assert cache.get("endpoint", {"a": 2}) is None
    cache.close()


def test_miss_returns_none(tmp_path):
    cache = Cache(tmp_path / "cache.sqlite3")
    assert cache.get("endpoint", {"a": 1}) is None
    cache.close()


def test_entry_is_reused_within_30_days(tmp_path):
    cache = Cache(tmp_path / "cache.sqlite3", max_age_days=30)
    fetched_on = date(2026, 1, 1)
    cache.set("endpoint", {"a": 1}, {"result": "x"}, today=fetched_on)
    assert cache.get("endpoint", {"a": 1}, today=fetched_on + timedelta(days=29)) == {"result": "x"}
    cache.close()


def test_entry_expires_after_30_days(tmp_path):
    cache = Cache(tmp_path / "cache.sqlite3", max_age_days=30)
    fetched_on = date(2026, 1, 1)
    cache.set("endpoint", {"a": 1}, {"result": "x"}, today=fetched_on)
    assert cache.get("endpoint", {"a": 1}, today=fetched_on + timedelta(days=31)) is None
    cache.close()


def test_clear_empties_cache(tmp_path):
    cache = Cache(tmp_path / "cache.sqlite3")
    cache.set("endpoint", {"a": 1}, {"result": "x"})
    n = cache.clear()
    assert n == 1
    assert cache.get("endpoint", {"a": 1}) is None
    cache.close()

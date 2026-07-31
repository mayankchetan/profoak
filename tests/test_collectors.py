import pytest

from profoak.collectors import KNOWN, get_collector
from profoak.collectors.base import CollectorError


def test_known_names_resolve():
    for name in KNOWN:
        assert get_collector(name).name == name


def test_unknown_name_raises_with_choices():
    with pytest.raises(CollectorError, match="perf, vtune, macos"):
        get_collector("dtrace")


def test_auto_select(monkeypatch):
    monkeypatch.setattr("sys.platform", "darwin")
    assert get_collector(None).name == "macos"
    monkeypatch.setattr("sys.platform", "linux")
    assert get_collector(None).name == "perf"

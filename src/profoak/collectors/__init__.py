import sys

from .base import Collector, CollectorError, CollectResult  # re-export

KNOWN = ("perf", "vtune", "macos")


def get_collector(name: str | None) -> "Collector":
    if name is None:
        name = "macos" if sys.platform == "darwin" else "perf"
    if name == "perf":
        from .perf import PerfCollector
        return PerfCollector()
    if name == "vtune":
        from .vtune import VTuneCollector
        return VTuneCollector()
    if name == "macos":
        from .macos import MacosCollector
        return MacosCollector()
    raise CollectorError(f"unknown collector {name!r}; known: {', '.join(KNOWN)}")

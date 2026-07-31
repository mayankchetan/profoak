"""Collector protocol: every backend converts to folded stacks + notes."""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from ..folded import FoldedProfile


class CollectorError(Exception):
    """Message is a user-facing diagnosis with a fix."""


@dataclass
class CollectResult:
    profile: FoldedProfile
    wall_time_s: float
    notes: list[str] = field(default_factory=list)


class Collector(Protocol):
    name: str

    def available(self) -> str | None: ...

    def collect(self, binary: Path, case: Path, outdir: Path,
                skip_s: float) -> CollectResult: ...

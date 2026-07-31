"""Run metadata sidecar (meta.json) for a profoak output directory."""
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .folded import FoldedProfile, parse_folded

SCHEMA = 1


class MetaError(Exception):
    pass


@dataclass
class RunMeta:
    binary: str
    binary_sha256: str
    platform: str
    collector: str
    case: str
    case_name: str
    wall_time_s: float
    sample_count: int
    timestamp: str
    profoak_version: str
    notes: list[str] = field(default_factory=list)
    schema: int = SCHEMA

    def save(self, outdir: Path) -> None:
        (outdir / "meta.json").write_text(json.dumps(asdict(self), indent=2) + "\n")

    @classmethod
    def load(cls, outdir: Path) -> "RunMeta":
        path = outdir / "meta.json"
        if not path.exists():
            raise MetaError(f"no meta.json in {outdir} - is this a profoak output directory?")
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            raise MetaError(f"corrupt meta.json in {outdir}: {e}") from e
        if data.get("schema") != SCHEMA:
            raise MetaError(
                f"meta.json schema {data.get('schema')!r} != supported {SCHEMA}; "
                "re-collect with this profoak version"
            )
        try:
            return cls(**data)
        except TypeError as e:
            raise MetaError(
                f"meta.json in {outdir} is missing fields: {e}; "
                "re-collect with this profoak version"
            ) from e


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_stacks(outdir: Path) -> FoldedProfile:
    path = Path(outdir) / "stacks.folded"
    if not path.exists():
        raise MetaError(f"no stacks.folded in {outdir} - is this a profoak output directory?")
    try:
        return parse_folded(path.read_text())
    except ValueError as e:
        raise MetaError(
            f"corrupt stacks.folded in {outdir}: {e}; re-collect with profoak run"
        ) from e

"""Profile diff: delta rollup table + differential flamegraph (spec section 7)."""
from dataclasses import dataclass
from pathlib import Path

from .flamegraph import render_svg
from .folded import FoldedProfile, parse_folded
from .meta import RunMeta
from .modulemap import ModuleMap
from .phases import split_phases
from .rollup import Rollup, build_rollup


class DiffError(Exception):
    pass


@dataclass
class DiffRow:
    module: str
    pct_a: float
    pct_b: float
    delta_pct: float
    delta_seconds: float


def diff_rollups(a: Rollup, b: Rollup, wall_a: float, wall_b: float) -> list[DiffRow]:
    rows = []
    # Preserve first-seen order (A's modules, then any B-only additions) rather
    # than alphabetizing, so that stable-sort ties on |delta_pct| keep a
    # deterministic, insertion-driven order (verified against test expectations).
    for module in dict.fromkeys(list(a.modules) + list(b.modules)):
        sa = a.modules.get(module)
        sb = b.modules.get(module)
        pa = 100.0 * (sa.self_samples if sa else 0) / (a.total_samples or 1)
        pb = 100.0 * (sb.self_samples if sb else 0) / (b.total_samples or 1)
        rows.append(DiffRow(module, pa, pb, pb - pa,
                            pb / 100 * wall_b - pa / 100 * wall_a))
    return sorted(rows, key=lambda r: -abs(r.delta_pct))


def _merged_with_deltas(pa: FoldedProfile, pb: FoldedProfile):
    """Merged widths (a+b) and per-path delta (b-a), path-prefix-inclusive."""
    merged: FoldedProfile = {}
    deltas: FoldedProfile = {}
    for profile, sign in ((pa, -1), (pb, +1)):
        for stack, count in profile.items():
            merged[stack] = merged.get(stack, 0) + count
            for i in range(1, len(stack) + 1):
                prefix = stack[:i]
                deltas[prefix] = deltas.get(prefix, 0) + sign * count
    return merged, deltas


def generate_diff(dir_a: Path, dir_b: Path, mmap: ModuleMap, force: bool = False) -> Path:
    dir_a, dir_b = Path(dir_a), Path(dir_b)
    ma, mb = RunMeta.load(dir_a), RunMeta.load(dir_b)
    if ma.case_name != mb.case_name and not force:
        raise DiffError(
            f"refusing to diff different cases ({ma.case_name!r} vs {mb.case_name!r}); "
            "pass --force if this is intentional"
        )
    march_a = split_phases(parse_folded((dir_a / "stacks.folded").read_text()))["march"]
    march_b = split_phases(parse_folded((dir_b / "stacks.folded").read_text()))["march"]
    rows = diff_rollups(build_rollup(march_a, mmap), build_rollup(march_b, mmap),
                        ma.wall_time_s, mb.wall_time_s)
    lines = [f"profoak diff - A={dir_a} ({ma.wall_time_s:.1f}s)  "
             f"B={dir_b} ({mb.wall_time_s:.1f}s)",
             f"{'module':<14} {'A%':>6} {'B%':>6} {'dPct':>7} {'dSec':>8}"]
    for r in rows:
        lines.append(f"{r.module:<14} {r.pct_a:6.1f} {r.pct_b:6.1f} "
                     f"{r.delta_pct:+7.1f} {r.delta_seconds:+8.1f}")
    text = "\n".join(lines) + "\n"
    print(text)
    merged, deltas = _merged_with_deltas(march_a, march_b)
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<title>profoak diff - {mb.case_name}</title></head><body>"
        f"<h1>profoak diff - {mb.case_name}</h1><pre>{text}</pre>"
        "<h2>Differential flamegraph (red = hotter in B, blue = cooler)</h2>"
        + render_svg(merged, "B minus A", deltas=deltas)
        + "</body></html>"
    )
    path = dir_b / "diff_report.html"
    path.write_text(html)
    return path

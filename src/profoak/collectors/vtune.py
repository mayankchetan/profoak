"""VTune collector - quarantined plugin (spec section 2).

The converter validates the export schema before parsing. If Intel moves
the columns, this plugin degrades with a clear error; perf still works.
Counts in the folded profile are CPU-time milliseconds, not samples.
"""
import csv
import io
import shutil
import subprocess
import time
from pathlib import Path

from ..folded import FoldedProfile
from .base import CollectorError, CollectResult


def parse_vtune_topdown(text: str) -> FoldedProfile:
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("unrecognized header: empty export")
    header = rows[0]
    try:
        stack_col = next(i for i, h in enumerate(header) if h.startswith("Function Stack"))
        self_col = next(i for i, h in enumerate(header) if h.startswith("CPU Time:Self"))
    except StopIteration:
        raise ValueError(f"unrecognized header: {header!r}") from None
    profile: FoldedProfile = {}
    path: list[str] = []
    for row in rows[1:]:
        if len(row) <= max(stack_col, self_col):
            continue
        cell = row[stack_col]
        name = cell.lstrip(" ")
        depth = len(cell) - len(name)
        if name == "Total":
            continue
        depth -= 1                                   # children of Total start at 1 space
        path = path[:depth] + [name]
        raw_self = row[self_col].rstrip("s")
        self_s = float(raw_self) if raw_self else 0.0
        if self_s > 0:
            stack = tuple(path)
            profile[stack] = profile.get(stack, 0) + round(self_s * 1000)
    return profile


class VTuneCollector:
    name = "vtune"

    def available(self) -> str | None:
        if shutil.which("vtune") is None:
            return ("vtune not found - on Kestrel: module load intel-oneapi "
                    "(new shells need the module load again)")
        return None

    def collect(self, binary: Path, case: Path, outdir: Path,
                skip_s: float) -> CollectResult:
        raw = outdir / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        result_dir = raw / "vtune"
        cmd = ["vtune", "-collect", "hotspots", "-knob", "sampling-mode=sw",
               "-result-dir", str(result_dir)]
        if skip_s > 0:
            cmd += ["-start-paused", "-resume-after", str(int(skip_s * 1000))]
        cmd += ["--", str(binary), str(case)]
        t0 = time.monotonic()
        proc = subprocess.run(cmd, cwd=case.parent)
        wall = time.monotonic() - t0
        if proc.returncode != 0:
            raise CollectorError(
                f"vtune/OpenFAST exited {proc.returncode}; the error is printed "
                "above - fix the case (or vtune setup), then re-profile")
        report_csv = raw / "topdown.csv"
        rep = subprocess.run(
            ["vtune", "-report", "top-down", "-result-dir", str(result_dir),
             "-format", "csv", "-csv-delimiter", "comma",
             "-report-output", str(report_csv)],
            capture_output=True, text=True)
        if rep.returncode != 0 or not report_csv.exists():
            raise CollectorError(f"vtune -report failed: {rep.stderr.strip()}; "
                                 f"raw result kept at {result_dir}")
        try:
            profile = parse_vtune_topdown(report_csv.read_text())
        except ValueError as e:
            raise CollectorError(
                f"VTune export not recognized ({e}; version drift?) - raw result "
                f"kept at {result_dir}, open it in vtune-gui; or re-run with "
                "--collector perf") from e
        return CollectResult(profile, wall,
                             notes=["vtune counts are CPU-time milliseconds"])

"""macOS collector.

Spec refinement (v1): folded stacks come from /usr/bin/sample (attach-based,
1 ms fixed interval). When xctrace is available we ALSO record an Instruments
Time Profiler bundle into raw/ for GUI deep-dives, but we do not parse it.
"""
import re
import shutil
import subprocess
import time
from pathlib import Path

from ..folded import FoldedProfile
from .base import CollectorError, CollectResult

# sample(1) prefixes nested call-graph lines with tree-branch glyphs
# (`+`, `!`, `:`, `|`) mixed with spaces, not plain whitespace. The glyph
# run's LENGTH is still the depth key the stack logic below relies on.
_NODE = re.compile(r"^([ +!:|]+)(\d+)\s+(\S+)")


def parse_sample_output(text: str) -> FoldedProfile:
    profile: FoldedProfile = {}
    in_graph = False
    # stack of (indent_len, symbol, remaining_self_count)
    pending: list[list] = []

    def flush(upto: int) -> None:
        while len(pending) > upto:
            indent, symbol, remaining = pending.pop()
            if remaining > 0:
                path = tuple(p[1] for p in pending) + (symbol,)
                profile[path] = profile.get(path, 0) + remaining

    for line in text.splitlines():
        if line.startswith("Call graph:"):
            in_graph = True
            continue
        if in_graph and (line.startswith("Total number") or not line.strip()):
            in_graph = False
            flush(0)
            continue
        if not in_graph:
            continue
        m = _NODE.match(line)
        if not m:
            continue
        indent, count, symbol = len(m.group(1)), int(m.group(2)), m.group(3)
        if symbol.startswith("Thread_"):
            flush(0)
            continue
        while pending and pending[-1][0] >= indent:
            flush(len(pending) - 1)
        if pending:
            pending[-1][2] -= count       # child samples are not parent self time
        pending.append([indent, symbol, count])
    flush(0)
    return profile


class MacosCollector:
    name = "macos"

    def available(self) -> str | None:
        if shutil.which("sample") is None:
            return "sample(1) not found - are you on macOS?"
        return None

    def collect(self, binary: Path, case: Path, outdir: Path,
                skip_s: float) -> CollectResult:
        raw = outdir / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        notes = ["all threads folded together",
                 "attach-based sampling; initialization is not captured"]
        xctrace = shutil.which("xctrace")
        t0 = time.monotonic()
        proc = subprocess.Popen([str(binary), str(case)], cwd=case.parent)
        if skip_s > 0:
            time.sleep(skip_s)
        if proc.poll() is not None and proc.returncode != 0:
            raise CollectorError(
                f"OpenFAST exited {proc.returncode} before sampling began; "
                "the OpenFAST error is printed above")
        sample_file = raw / "sample.txt"
        sampler = subprocess.Popen(
            ["sample", str(proc.pid), "86400", "1", "-f", str(sample_file)])
        if xctrace:
            subprocess.Popen(
                ["xctrace", "record", "--template", "Time Profiler",
                 "--attach", str(proc.pid), "--output", str(raw / "trace.trace")],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            notes.append("xctrace not found - no Instruments bundle recorded "
                         "(report unaffected)")
        rc = proc.wait()
        wall = time.monotonic() - t0
        sampler.wait()
        if rc != 0:
            raise CollectorError(
                f"OpenFAST exited {rc}; the OpenFAST error is printed above - "
                "fix the case, then re-profile")
        if not sample_file.exists():
            raise CollectorError("sample(1) produced no output; run was likely "
                                 "shorter than the attach delay")
        return CollectResult(parse_sample_output(sample_file.read_text()),
                             wall, notes)

"""Linux perf collector: perf record -g, perf script, stackcollapse."""
import re
import shutil
import subprocess
import time
from pathlib import Path

from ..folded import FoldedProfile
from .base import CollectorError, CollectResult

_FRAME = re.compile(r"^\s+[0-9a-f]+\s+(\S+)\s+\(")
PARANOID = Path("/proc/sys/kernel/perf_event_paranoid")


def parse_perf_script(text: str) -> FoldedProfile:
    profile: FoldedProfile = {}
    frames: list[str] = []
    for line in text.splitlines() + [""]:
        m = _FRAME.match(line)
        if m:
            frames.append(m.group(1))
        elif not line.strip() and frames:
            stack = tuple(reversed(frames))       # leaf-first -> root-first
            profile[stack] = profile.get(stack, 0) + 1
            frames = []
    return profile


class PerfCollector:
    name = "perf"

    def available(self) -> str | None:
        if shutil.which("perf") is None:
            return ("perf not found - on Kestrel try: module load linux-perf "
                    "(or use --collector vtune)")
        if PARANOID.exists():
            level = int(PARANOID.read_text().strip())
            if level > 2:
                return (f"perf_event_paranoid={level} blocks profiling; "
                        "ask admins or use --collector vtune")
        return None

    def collect(self, binary: Path, case: Path, outdir: Path,
                skip_s: float) -> CollectResult:
        raw = outdir / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        data = raw / "perf.data"
        cmd = ["perf", "record", "-F", "997", "-g", "-o", str(data)]
        if skip_s > 0:
            cmd += ["--delay", str(int(skip_s * 1000))]
        cmd += ["--", str(binary), str(case)]
        t0 = time.monotonic()
        proc = subprocess.run(cmd, cwd=case.parent)
        wall = time.monotonic() - t0
        if proc.returncode != 0:
            raise CollectorError(
                f"OpenFAST (under perf) exited {proc.returncode}; "
                "the OpenFAST error is printed above - fix the case, then re-profile")
        script = subprocess.run(["perf", "script", "-i", str(data)],
                                capture_output=True, text=True)
        if script.returncode != 0:
            raise CollectorError(f"perf script failed: {script.stderr.strip()}")
        return CollectResult(parse_perf_script(script.stdout), wall)

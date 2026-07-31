"""Module rollup report: terminal text + self-contained HTML."""
from pathlib import Path

from .flamegraph import render_svg
from .folded import total_samples
from .meta import RunMeta, load_stacks
from .modulemap import ModuleMap
from .phases import split_phases
from .rollup import Rollup, build_rollup

LOW_SAMPLE_THRESHOLD = 1000


def _module_lines(rollup: Rollup, top_n: int) -> list[str]:
    lines = []
    total = rollup.total_samples or 1
    for name, entry in rollup.sorted_modules():
        lines.append(f"  {name:<14} {100 * entry.self_samples / total:5.1f}%  "
                     f"({entry.self_samples} samples)")
        for lib, n in sorted(entry.libraries.items(), key=lambda kv: -kv[1]):
            lines.append(f"      of which: {lib} {100 * n / total:.1f}%")
        top = sorted(entry.routines.items(), key=lambda kv: -kv[1])[:top_n]
        for routine, n in top:
            lines.append(f"      {routine} {100 * n / total:.1f}%")
        if name == "Other":
            for sym, n in sorted(entry.routines.items(), key=lambda kv: -kv[1]):
                if (sym, n) not in top:
                    lines.append(f"      {sym} {100 * n / total:.1f}%")
    return lines


def render_text(march: Rollup, init_rollup: Rollup, run_total: int,
                meta: RunMeta, top_n: int = 5) -> str:
    lines = [f"profoak report - {meta.case_name} [{meta.collector}] "
             f"wall {meta.wall_time_s:.1f}s, {meta.sample_count} samples"]
    if meta.sample_count < LOW_SAMPLE_THRESHOLD:
        lines.append(f"!! LOW CONFIDENCE: only {meta.sample_count} samples "
                     f"(< {LOW_SAMPLE_THRESHOLD}); consider a longer TMax")
    lines += [f"note: {n}" for n in meta.notes]
    lines.append("")
    lines.append("Time-marching phase (default rollup):")
    lines += _module_lines(march, top_n)
    init_total = init_rollup.total_samples
    lines.append("")
    if init_total == 0:
        lines.append("Init phase: no samples captured (attach-based "
                     "collectors do not see initialization)")
    else:
        lines.append(f"Init phase: {init_total} samples "
                     f"({100 * init_total / (run_total or 1):.1f}% of run)")
    for name, entry in init_rollup.sorted_modules()[:3]:
        lines.append(f"  {name:<14} {100 * entry.self_samples / (init_total or 1):5.1f}%")
    return "\n".join(lines) + "\n"


def generate_report(outdir: Path, mmap: ModuleMap, top_n: int = 5) -> Path:
    outdir = Path(outdir)
    meta = RunMeta.load(outdir)
    profile = load_stacks(outdir)
    phases = split_phases(profile)
    march = build_rollup(phases["march"], mmap)
    init_rollup = build_rollup(phases["init"], mmap)
    text = render_text(march, init_rollup, total_samples(profile), meta, top_n)
    print(text)
    banner = ('<p style="color:#b00;font-weight:bold">LOW CONFIDENCE: '
              f"{meta.sample_count} samples</p>"
              if meta.sample_count < LOW_SAMPLE_THRESHOLD else "")
    notes = "".join(f"<p><em>note: {n}</em></p>" for n in meta.notes)
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<title>profoak - {meta.case_name}</title></head><body>"
        f"<h1>profoak report - {meta.case_name}</h1>{banner}{notes}"
        f"<pre>{text}</pre>"
        "<h2>Time-marching flamegraph</h2>"
        + render_svg(phases["march"], "Time-marching")
        + "<h2>Init flamegraph</h2>"
        + render_svg(phases["init"], "Init")
        + "</body></html>"
    )
    path = outdir / "report.html"
    path.write_text(html)
    return path

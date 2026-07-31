"""Minimal deterministic SVG flamegraph. Root at bottom, alphabetical children."""
from xml.sax.saxutils import escape

from .folded import FoldedProfile

ROW_H = 16
PAD = 10
_PALETTE = ["#d97b4a", "#d9a04a", "#c9b458", "#8faa5b", "#5b8dd6", "#9a6fb8"]


def _build_trie(profile: FoldedProfile) -> dict:
    root: dict = {"children": {}, "value": 0}
    for stack, count in profile.items():
        root["value"] += count
        node = root
        for frame in stack:
            node = node["children"].setdefault(frame, {"children": {}, "value": 0})
            node["value"] += count
    return root


def _delta_of(deltas: FoldedProfile, path: tuple[str, ...]) -> int:
    return deltas.get(path, 0)


def render_svg(profile: FoldedProfile, title: str, width: int = 1200,
               deltas: FoldedProfile | None = None) -> str:
    root = _build_trie(profile)
    total = root["value"] or 1
    usable = width - 2 * PAD
    # (cursor, cw, depth, fill, tip, label) — coordinates resolved after the
    # walk once max_depth (and thus height) is known, no string-replace pass.
    entries: list[tuple[float, float, int, str, str, str]] = []
    max_depth = [0]

    def emit(node: dict, path: tuple[str, ...], x: float, w: float, depth: int) -> None:
        max_depth[0] = max(max_depth[0], depth)
        cursor = x
        for name in sorted(node["children"]):
            child = node["children"][name]
            cw = w * child["value"] / node["value"] if node["value"] else 0
            if deltas is not None:
                d = _delta_of(deltas, path + (name,))
                fill = "#d65b5b" if d > 0 else "#5b8dd6" if d < 0 else "#b0b0b0"
            else:
                fill = _PALETTE[depth % len(_PALETTE)]
            pct = 100.0 * child["value"] / total
            label = escape(name)
            tip = f"{label} - {child['value']} samples, {pct:.1f}%"
            entries.append((cursor, cw, depth, fill, tip, label))
            if cw >= 2:
                emit(child, path + (name,), cursor, cw, depth + 1)
            cursor += cw

    emit(root, (), PAD, usable, 0)
    height = (max_depth[0] + 1) * ROW_H + 30
    rects: list[str] = []
    for cursor, cw, depth, fill, tip, label in entries:
        y = height - 20 - (depth + 1) * ROW_H          # root at bottom
        rects.append(
            f'<g><rect x="{cursor:.1f}" y="{y}" width="{cw:.1f}" '
            f'height="{ROW_H - 1}" fill="{fill}"><title>{tip}</title></rect>'
            + (f'<text x="{cursor + 3:.1f}" y="{y + 12}" font-size="11" '
               f'font-family="monospace">{label}</text>' if cw >= 40 else "")
            + "</g>"
        )
    body = "".join(rects)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<text x="{PAD}" y="14" font-size="13" font-family="sans-serif">{escape(title)}</text>'
        f"{body}</svg>"
    )

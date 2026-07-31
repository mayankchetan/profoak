from profoak.flamegraph import render_svg
from profoak.folded import parse_folded

FOLDED = "main;a 10\nmain;b;c 30\n"


def test_svg_structure_and_widths():
    svg = render_svg(parse_folded(FOLDED), title="t")
    assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>")
    assert svg.count("<rect") == 4  # main, a, b, c
    # b (30 of 40) is 3x wider than a (10 of 40)
    assert 'width="885.0"' in svg and 'width="295.0"' in svg  # of 1180 usable px


def test_tooltip_contains_counts_and_percent():
    svg = render_svg(parse_folded(FOLDED), title="t")
    assert "<title>c - 30 samples, 75.0%</title>" in svg


def test_delta_coloring():
    profile = parse_folded(FOLDED)
    deltas = {("main",): 0, ("main", "a"): -5, ("main", "b"): 5, ("main", "b", "c"): 5}
    svg = render_svg(profile, title="d", deltas=deltas)
    assert 'fill="#5b8dd6"' in svg   # cooler (a)
    assert 'fill="#d65b5b"' in svg   # hotter (b, c)


def test_xml_escaping():
    svg = render_svg({("<odd>&name",): 1}, title="t")
    assert "&lt;odd&gt;&amp;name" in svg

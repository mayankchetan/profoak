from pathlib import Path

from profoak.collectors.macos import parse_sample_output

FIXTURE = Path(__file__).parent / "fixtures" / "sample_output.txt"
REAL_FIXTURE = Path(__file__).parent / "fixtures" / "sample_output_real.txt"


def test_parse_sample_self_counts():
    p = parse_sample_output(FIXTURE.read_text())
    # bd_calcoutput: 60 total - 40 in dgbsv child = 20 self
    assert p[("start", "main", "fast_solution_", "bd_calcoutput_")] == 20
    assert p[("start", "main", "fast_solution_", "bd_calcoutput_", "dgbsv_")] == 40
    assert p[("start", "main", "fast_solution_", "ad_calcoutput_")] == 30
    assert p[("start", "main", "fast_initializeall_")] == 10
    assert sum(p.values()) == 100


def test_parse_ignores_preamble_and_footer():
    p = parse_sample_output(FIXTURE.read_text())
    assert not any("Total number" in ";".join(s) for s in p)


def test_parse_real_sample_glyph_indentation():
    # Real /usr/bin/sample output nests frames using tree-branch glyphs
    # (+, !, :, |) mixed with spaces, not plain whitespace indentation.
    # A regex that only recognizes whitespace indent silently drops every
    # frame below the top of each thread.
    p = parse_sample_output(REAL_FIXTURE.read_text())
    # Thread_14700137's reported total is 100; every self-count sample must
    # still be accounted for after the frames below "start" are parsed.
    assert sum(p.values()) == 100
    joined = [";".join(s) for s in p]
    assert any("fast_" in s or "_calcoutput" in s for s in joined)
    # confirm the tree below the top frame was actually walked, not
    # collapsed into a single "start" bucket
    assert not all(s == ("start",) for s in p)

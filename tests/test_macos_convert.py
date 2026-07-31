from pathlib import Path

from profoak.collectors.macos import parse_sample_output

FIXTURE = Path(__file__).parent / "fixtures" / "sample_output.txt"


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

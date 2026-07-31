from pathlib import Path

from profoak.collectors.perf import parse_perf_script

FIXTURE = Path(__file__).parent / "fixtures" / "perf_script.txt"


def test_parse_perf_script_reverses_to_root_first():
    p = parse_perf_script(FIXTURE.read_text())
    assert p[("main", "fast_solution_", "__beamdyn_MOD_bd_calcoutput", "dgbsv_")] == 1
    assert p[("main", "fast_solution_", "ad_calcoutput_")] == 1
    assert sum(p.values()) == 2

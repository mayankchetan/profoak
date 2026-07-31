from pathlib import Path

import pytest

from profoak.collectors.vtune import parse_vtune_topdown

FIXTURE = Path(__file__).parent / "fixtures" / "vtune_topdown.csv"


def test_parse_vtune_topdown():
    p = parse_vtune_topdown(FIXTURE.read_text())
    assert p[("main", "fast_solution_")] == 1500                       # ms
    assert p[("main", "fast_solution_", "bd_calcoutput_", "dgbsv_")] == 4000
    assert p[("main", "fast_solution_", "ad_calcoutput_")] == 3000
    assert p[("main", "fast_initializeall_")] == 1000
    assert ("Total",) not in p and not any(s[0] == "Total" for s in p)


def test_schema_drift_raises():
    with pytest.raises(ValueError, match="unrecognized header"):
        parse_vtune_topdown("Totally,Different,Columns\nx,y,z\n")

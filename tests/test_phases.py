from profoak.folded import parse_folded
from profoak.phases import split_phases

FOLDED = """\
fast_initializeall_;hd_init_;waves_initwaves 500
fast_solution0_;ed_calcoutput_ 20
fast_solution_;bd_calcoutput_ 80
fast_solution_;bd_updatestates_;dgbsv_ 40
"""


def test_split_phases():
    p = split_phases(parse_folded(FOLDED))
    assert sum(p["init"].values()) == 520
    assert sum(p["march"].values()) == 120


def test_module_init_routine_counts_as_init():
    p = split_phases(parse_folded("fast_prog;ad_init_ 7\n"))
    assert sum(p["init"].values()) == 7


def test_unrecognized_stack_defaults_to_march():
    p = split_phases(parse_folded("mystery;memcpy 3\n"))
    assert sum(p["march"].values()) == 3

from profoak.folded import parse_folded
from profoak.modulemap import ModuleMap
from profoak.rollup import build_rollup

FOLDED = """\
fast_solution_;__beamdyn_MOD_bd_calcoutput 30
fast_solution_;__beamdyn_MOD_bd_calcoutput;dgbsv_ 60
fast_solution_;ad_calcoutput_ 10
memcpy 5
"""


def test_rollup_self_time_and_library_crediting():
    r = build_rollup(parse_folded(FOLDED), ModuleMap.load())
    assert r.total_samples == 105
    bd = r.modules["BeamDyn"]
    assert bd.self_samples == 90            # 30 direct + 60 via dgbsv
    assert bd.routines["bd_calcoutput"] == 30
    assert bd.libraries["LAPACK/BLAS"] == 60
    assert r.modules["AeroDyn"].self_samples == 10
    assert r.modules["Other"].self_samples == 5   # bare memcpy, no OpenFAST caller


def test_sorted_modules_descending():
    r = build_rollup(parse_folded(FOLDED), ModuleMap.load())
    names = [name for name, _ in r.sorted_modules()]
    assert names[0] == "BeamDyn"

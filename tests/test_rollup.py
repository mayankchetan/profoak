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


def test_rollup_credits_macos_allocator_leaf_to_calling_module():
    # A macOS libsystem/allocator leaf below an ElastoDyn frame must be
    # classified as a library (not fall to "Other"), so the caller-walk
    # credits the samples to the real calling module (ElastoDyn).
    folded = "fast_solution_;ed_calcoutput_;_platform_memset 25\n"
    r = build_rollup(parse_folded(folded), ModuleMap.load())
    assert r.modules["ElastoDyn"].self_samples == 25
    assert r.modules["ElastoDyn"].libraries["memory"] == 25
    assert "Other" not in r.modules

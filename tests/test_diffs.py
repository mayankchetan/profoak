import pytest

from profoak.diffs import DiffError, diff_rollups, generate_diff
from profoak.modulemap import ModuleMap
from profoak.rollup import ModuleEntry, Rollup

from tests.test_report import make_outdir  # reuse fixture builder

FOLDED_B = """\
fast_solution_;__beamdyn_MOD_bd_calcoutput 300
fast_solution_;__beamdyn_MOD_bd_calcoutput;dgbsv_ 1500
fast_solution_;ad_calcoutput_ 100
"""


def test_diff_rollups_sorted_by_abs_delta():
    a = Rollup(100, {"BeamDyn": ModuleEntry(self_samples=60),
                     "AeroDyn": ModuleEntry(self_samples=40)})
    b = Rollup(200, {"BeamDyn": ModuleEntry(self_samples=170),
                     "AeroDyn": ModuleEntry(self_samples=30)})
    rows = diff_rollups(a, b, wall_a=100.0, wall_b=200.0)
    assert rows[0].module == "BeamDyn"
    assert rows[0].delta_pct == pytest.approx(25.0)          # 60% -> 85%
    assert rows[0].delta_seconds == pytest.approx(110.0)     # 0.85*200 - 0.6*100
    assert rows[1].delta_pct == pytest.approx(-25.0)


def test_generate_diff(tmp_path, capsys):
    dir_a = make_outdir(tmp_path / "a")
    dir_b = make_outdir(tmp_path / "b")
    (dir_b / "stacks.folded").write_text(FOLDED_B)
    out = generate_diff(dir_a, dir_b, ModuleMap.load())
    text = capsys.readouterr().out
    assert "BeamDyn" in text and out.name == "diff_report.html"
    html = out.read_text()
    assert "<svg" in html and ("#d65b5b" in html or "#5b8dd6" in html)


def test_diff_refuses_case_mismatch(tmp_path):
    dir_a = make_outdir(tmp_path / "a")
    dir_b = make_outdir(tmp_path / "b")
    meta = __import__("profoak.meta", fromlist=["RunMeta"]).RunMeta.load(dir_b)
    meta.case_name = "other.fst"
    meta.save(dir_b)
    with pytest.raises(DiffError, match="different cases"):
        generate_diff(dir_a, dir_b, ModuleMap.load())
    generate_diff(dir_a, dir_b, ModuleMap.load(), force=True)  # no raise

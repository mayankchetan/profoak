from pathlib import Path

from profoak.meta import RunMeta
from profoak.modulemap import ModuleMap
from profoak.report import generate_report

FOLDED = """\
fast_initializeall_;hd_init_;waves_initwaves 500
fast_solution_;__beamdyn_MOD_bd_calcoutput 300
fast_solution_;__beamdyn_MOD_bd_calcoutput;dgbsv_ 600
fast_solution_;ad_calcoutput_ 100
fast_solution_;mystery_symbol 50
"""


def make_outdir(tmp_path, sample_count=1550) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "stacks.folded").write_text(FOLDED)
    RunMeta(
        binary="/x/openfast", binary_sha256="ab" * 32, platform="linux",
        collector="perf", case="/y/nrel5mw.fst", case_name="nrel5mw.fst",
        wall_time_s=60.0, sample_count=sample_count,
        timestamp="2026-07-31T12:00:00", profoak_version="0.1.0",
        notes=["OpenMP threads folded together"],
    ).save(tmp_path)
    return tmp_path


def test_generate_report(tmp_path, capsys):
    html_path = generate_report(make_outdir(tmp_path), ModuleMap.load())
    text = capsys.readouterr().out
    assert "BeamDyn" in text and "85.7%" in text          # 900/1050 of march
    assert "of which: LAPACK/BLAS" in text
    assert "Init phase: 500 samples (32.3% of run)" in text
    assert "mystery_symbol" in text                        # Other is itemized
    assert "LOW CONFIDENCE" not in text
    html = html_path.read_text()
    # self-contained: two inline SVGs, no external resource fetches (the SVG
    # xmlns namespace URI itself is not a network request, so it's excluded).
    assert html.count("<svg") == 2
    assert 'src="http' not in html and 'href="http' not in html
    assert "OpenMP threads folded together" in html


def test_low_sample_banner(tmp_path, capsys):
    outdir = make_outdir(tmp_path, sample_count=200)
    generate_report(outdir, ModuleMap.load())
    assert "LOW CONFIDENCE" in capsys.readouterr().out

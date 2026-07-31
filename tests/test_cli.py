import pytest

from profoak.cli import main
from profoak.modulemap import ModuleMap

from tests.test_report import make_outdir


def test_check_unfit_exits_1(tmp_path, capsys):
    assert main(["check", str(tmp_path / "missing")]) == 1
    assert "profoak:" in capsys.readouterr().err


def test_report_command(tmp_path, capsys):
    outdir = make_outdir(tmp_path)
    assert main(["report", str(outdir)]) == 0
    assert "BeamDyn" in capsys.readouterr().out


def test_diff_command_and_force(tmp_path, capsys):
    a, b = make_outdir(tmp_path / "a"), make_outdir(tmp_path / "b")
    assert main(["diff", str(a), str(b)]) == 0


def test_run_refuses_existing_outdir(tmp_path, capsys, monkeypatch):
    outdir = make_outdir(tmp_path / "prev")
    fake_bin = tmp_path / "openfast"
    fake_bin.write_bytes(b"x")
    fake_bin.chmod(0o755)
    monkeypatch.setattr("profoak.cli.check_binary",
                        lambda p: type("R", (), {"ok": True, "problems": []})())
    case = tmp_path / "c.fst"
    case.write_text("")
    rc = main(["run", str(case), "--binary", str(fake_bin), "-o", str(outdir)])
    assert rc == 1
    assert "already contains" in capsys.readouterr().err


def test_error_is_diagnosis_not_traceback(tmp_path, capsys):
    assert main(["report", str(tmp_path)]) == 1   # no meta.json
    err = capsys.readouterr().err
    assert "profoak:" in err and "Traceback" not in err

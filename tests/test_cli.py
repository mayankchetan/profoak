from pathlib import Path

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


def test_run_resolves_relative_binary_and_case(tmp_path, capsys, monkeypatch):
    # collectors run with cwd=case.parent; relative paths must be resolved
    # to absolute paths before that cwd change, or OpenFAST can't find them.
    from profoak.folded import FoldedProfile

    fake_bin = tmp_path / "openfast"
    fake_bin.write_bytes(b"x")
    fake_bin.chmod(0o755)
    case_dir = tmp_path / "cases"
    case_dir.mkdir()
    case = case_dir / "c.fst"
    case.write_text("")

    captured = {}

    class FakeCollector:
        name = "fake"

        def available(self):
            return None

        def collect(self, binary, case, outdir, skip_s):
            captured["binary"] = binary
            captured["case"] = case
            return type("R", (), {
                "profile": FoldedProfile(),
                "wall_time_s": 1.0,
                "notes": [],
            })()

    monkeypatch.setattr("profoak.cli.check_binary",
                        lambda p: type("R", (), {"ok": True, "problems": []})())
    monkeypatch.setattr("profoak.cli.get_collector", lambda name: FakeCollector())
    monkeypatch.chdir(tmp_path)
    rel_bin = "openfast"
    rel_case = str(Path("cases") / "c.fst")
    rc = main(["run", rel_case, "--binary", rel_bin, "-o", str(tmp_path / "out"),
              "--no-report"])
    assert rc == 0
    assert captured["binary"].is_absolute()
    assert captured["case"].is_absolute()
    assert captured["binary"] == fake_bin.resolve()
    assert captured["case"] == case.resolve()


def test_run_resolves_relative_outdir(tmp_path, capsys, monkeypatch):
    # collectors run `perf record -o <outdir>` with cwd=case.parent but
    # profoak reads the result back from its own cwd; a relative -o (incl.
    # the computed default) must be resolved to absolute before collect().
    from profoak.folded import FoldedProfile

    fake_bin = tmp_path / "openfast"
    fake_bin.write_bytes(b"x")
    fake_bin.chmod(0o755)
    case_dir = tmp_path / "cases"
    case_dir.mkdir()
    case = case_dir / "c.fst"
    case.write_text("")

    captured = {}

    class FakeCollector:
        name = "fake"

        def available(self):
            return None

        def collect(self, binary, case, outdir, skip_s):
            captured["outdir"] = outdir
            return type("R", (), {
                "profile": FoldedProfile(),
                "wall_time_s": 1.0,
                "notes": [],
            })()

    monkeypatch.setattr("profoak.cli.check_binary",
                        lambda p: type("R", (), {"ok": True, "problems": []})())
    monkeypatch.setattr("profoak.cli.get_collector", lambda name: FakeCollector())
    monkeypatch.chdir(tmp_path)
    rc = main(["run", str(case), "--binary", str(fake_bin), "-o", "relout",
              "--no-report"])
    assert rc == 0
    assert captured["outdir"].is_absolute()
    assert captured["outdir"] == (tmp_path / "relout").resolve()


def test_run_resolves_default_outdir(tmp_path, capsys, monkeypatch):
    from profoak.folded import FoldedProfile

    fake_bin = tmp_path / "openfast"
    fake_bin.write_bytes(b"x")
    fake_bin.chmod(0o755)
    case_dir = tmp_path / "cases"
    case_dir.mkdir()
    case = case_dir / "c.fst"
    case.write_text("")

    captured = {}

    class FakeCollector:
        name = "fake"

        def available(self):
            return None

        def collect(self, binary, case, outdir, skip_s):
            captured["outdir"] = outdir
            return type("R", (), {
                "profile": FoldedProfile(),
                "wall_time_s": 1.0,
                "notes": [],
            })()

    monkeypatch.setattr("profoak.cli.check_binary",
                        lambda p: type("R", (), {"ok": True, "problems": []})())
    monkeypatch.setattr("profoak.cli.get_collector", lambda name: FakeCollector())
    monkeypatch.chdir(tmp_path)
    rc = main(["run", str(case), "--binary", str(fake_bin), "--no-report"])
    assert rc == 0
    assert captured["outdir"].is_absolute()
    assert captured["outdir"] == (tmp_path / "profoak-c-fake").resolve()


def test_run_corrupt_meta_json_is_diagnosis(tmp_path, capsys):
    outdir = make_outdir(tmp_path)
    (outdir / "meta.json").write_text("{not valid json")
    assert main(["report", str(outdir)]) == 1
    err = capsys.readouterr().err
    assert "profoak:" in err and "Traceback" not in err
    assert "corrupt meta.json" in err


def test_run_meta_json_missing_field_is_diagnosis(tmp_path, capsys):
    import json

    outdir = make_outdir(tmp_path)
    data = json.loads((outdir / "meta.json").read_text())
    del data["binary_sha256"]
    (outdir / "meta.json").write_text(json.dumps(data))
    assert main(["report", str(outdir)]) == 1
    err = capsys.readouterr().err
    assert "profoak:" in err and "Traceback" not in err
    assert "missing fields" in err


def test_run_missing_modulemap_is_diagnosis(tmp_path, capsys):
    outdir = make_outdir(tmp_path)
    missing = tmp_path / "nonexistent.yaml"
    assert main(["report", str(outdir), "--modulemap", str(missing)]) == 1
    err = capsys.readouterr().err
    assert "profoak:" in err and "Traceback" not in err
    assert "modulemap file not found" in err


def test_error_is_diagnosis_not_traceback(tmp_path, capsys):
    assert main(["report", str(tmp_path)]) == 1   # no meta.json
    err = capsys.readouterr().err
    assert "profoak:" in err and "Traceback" not in err


def test_report_missing_stacks_folded_is_diagnosis(tmp_path, capsys):
    from profoak.meta import RunMeta

    RunMeta(
        binary="/x/openfast", binary_sha256="ab" * 32, platform="linux",
        collector="perf", case="/y/nrel5mw.fst", case_name="nrel5mw.fst",
        wall_time_s=60.0, sample_count=1550,
        timestamp="2026-07-31T12:00:00", profoak_version="0.1.0",
    ).save(tmp_path)
    # note: no stacks.folded written
    assert main(["report", str(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert "profoak:" in err and "Traceback" not in err


def test_report_corrupt_stacks_folded_is_diagnosis(tmp_path, capsys):
    outdir = make_outdir(tmp_path)
    (outdir / "stacks.folded").write_text("not a valid folded line\n")
    assert main(["report", str(outdir)]) == 1
    err = capsys.readouterr().err
    assert "profoak:" in err and "Traceback" not in err

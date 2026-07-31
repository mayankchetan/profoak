import os
import subprocess

from profoak.fitness import check_binary

GOOD_NM = "0000000000401000 T fast_solution_\n0000000000402000 T bd_calcoutput_\n"


def fake_run(output: str, returncode: int = 0):
    def _run(cmd, **kw):
        return subprocess.CompletedProcess(cmd, returncode, stdout=output, stderr="")
    return _run


def make_exe(tmp_path):
    p = tmp_path / "openfast"
    p.write_bytes(b"\x7fELF-fake")
    os.chmod(p, 0o755)
    return p


def test_good_binary(tmp_path):
    r = check_binary(make_exe(tmp_path), _run=fake_run(GOOD_NM))
    assert r.ok and r.problems == []


def test_missing_file(tmp_path):
    r = check_binary(tmp_path / "nope")
    assert not r.ok and "does not exist" in r.problems[0]


def test_stripped_binary(tmp_path):
    r = check_binary(make_exe(tmp_path), _run=fake_run("", returncode=1))
    assert not r.ok and "stripped" in r.problems[0]


def test_no_openfast_symbols(tmp_path):
    r = check_binary(make_exe(tmp_path), _run=fake_run("0000 T main\n"))
    assert not r.ok and "no OpenFAST symbols" in r.problems[0]
    assert "docs/building.md" in r.problems[0]

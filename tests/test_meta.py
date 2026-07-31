import pytest
from profoak.meta import MetaError, RunMeta, load_stacks, sha256_of


def make_meta(**kw):
    base = dict(
        binary="/x/openfast", binary_sha256="ab" * 32, platform="darwin",
        collector="macos", case="/y/case.fst", case_name="case.fst",
        wall_time_s=12.5, sample_count=5000, timestamp="2026-07-31T12:00:00",
        profoak_version="0.1.0",
    )
    base.update(kw)
    return RunMeta(**base)


def test_save_load_roundtrip(tmp_path):
    make_meta().save(tmp_path)
    loaded = RunMeta.load(tmp_path)
    assert loaded == make_meta()
    assert loaded.schema == 1


def test_load_missing_raises(tmp_path):
    with pytest.raises(MetaError, match="no meta.json"):
        RunMeta.load(tmp_path)


def test_load_wrong_schema_raises(tmp_path):
    m = make_meta()
    m.schema = 99
    m.save(tmp_path)
    with pytest.raises(MetaError, match="schema"):
        RunMeta.load(tmp_path)


def test_sha256_of(tmp_path):
    f = tmp_path / "b"
    f.write_bytes(b"hello")
    assert sha256_of(f).startswith("2cf24dba")


def test_load_stacks_missing_raises(tmp_path):
    with pytest.raises(MetaError, match="no stacks.folded"):
        load_stacks(tmp_path)


def test_load_stacks_corrupt_raises(tmp_path):
    (tmp_path / "stacks.folded").write_text("not a valid folded line\n")
    with pytest.raises(MetaError, match="corrupt stacks.folded"):
        load_stacks(tmp_path)

import pytest
from profoak.folded import parse_folded, write_folded, total_samples

TEXT = "fast_solution;bd_calcoutput 42\nfast_solution;ad_calcoutput;dgemm 8\n"


def test_parse_roundtrip():
    p = parse_folded(TEXT)
    assert p[("fast_solution", "bd_calcoutput")] == 42
    assert p[("fast_solution", "ad_calcoutput", "dgemm")] == 8
    assert parse_folded(write_folded(p)) == p


def test_parse_merges_duplicate_stacks_and_skips_blanks():
    p = parse_folded("a;b 1\n\na;b 2\n")
    assert p == {("a", "b"): 3}


def test_parse_rejects_malformed_line():
    with pytest.raises(ValueError, match="line 1"):
        parse_folded("no-count-here\n")


def test_total_samples():
    assert total_samples(parse_folded(TEXT)) == 50

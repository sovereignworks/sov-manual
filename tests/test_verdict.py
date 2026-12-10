import pytest

from sov_manual.verdict import Verdict


def test_unknown_is_not_pass():
    assert Verdict.UNKNOWN is not Verdict.PASS
    assert Verdict.UNKNOWN.value == "UNKNOWN"


def test_verdict_refuses_bool():
    with pytest.raises(TypeError):
        bool(Verdict.UNKNOWN)
    with pytest.raises(TypeError):
        if Verdict.UNKNOWN:
            pass

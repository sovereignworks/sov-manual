from __future__ import annotations

import pytest

from sov_manual.errors import Refusal
from sov_manual.pin import pin_repository
from tests.conftest import git_repo


def test_pin_records_sha(tmp_path):
    repo = git_repo(tmp_path)
    pin = pin_repository(repo)
    assert len(pin["sha"]) == 40
    assert pin["dirty"] is False


def test_dirty_worktree_refuses_by_default(tmp_path):
    repo = git_repo(tmp_path, dirty=True)
    with pytest.raises(Refusal) as exc:
        pin_repository(repo)
    assert exc.value.code == "dirty_worktree"


def test_dirty_may_be_recorded(tmp_path):
    repo = git_repo(tmp_path, dirty=True)
    pin = pin_repository(repo, dirty_policy="record")
    assert pin["dirty"] is True

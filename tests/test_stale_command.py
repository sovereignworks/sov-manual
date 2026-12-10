"""README said serve; the binary implements start. The book must not teach serve."""

from __future__ import annotations

from sov_manual.engine import build, inspect
from tests.conftest import git_repo


def test_stale_readme_command_is_conflict_not_instruction(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    info = inspect(str(repo), output=str(out))
    tokens = [c["token"] for c in info["conflicts"]]
    assert "serve" in tokens
    assert "start" in info["product"]["subcommands"]

    built = build(str(repo), output=str(out), config={"verification": {"execute_product": "off"}})
    md = (out / "output" / "hello-cli-users-guide.md").read_text(encoding="utf-8")
    assert "hello-cli start" in md
    assert "hello-cli serve" not in md
    assert built["manifest"]["completed"] is True

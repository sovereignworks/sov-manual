"""Heuristic Galaxy lint blocks completed. Template draft of hello-cli must pass."""

from __future__ import annotations

import json

from sov_manual.engine import build
from sov_manual.lint import lint_markdown
from tests.conftest import git_repo

OFF = {"verification": {"execute_product": "off"}}


def test_use_subcommand_title_fails():
    report = lint_markdown("## Cookbook\n\n### Use inspect\n\n1. **Type** `x`.\n")
    codes = [f["code"] for f in report["fail"]]
    assert "use_subcommand_title" in codes


def test_pile_of_flags_fails():
    report = lint_markdown("Welcome. This is a pile of flags you configure as needed.\n")
    details = [f["detail"] for f in report["fail"] if f["code"] == "banned_filler"]
    assert "pile of flags" in details
    assert "configure as needed" in details


def test_stale_command_in_cookbook_fails():
    report = lint_markdown(
        "## Cookbook\n\n### Greet someone\n\n1. **Type** `hello-cli serve`.\n",
        stale_tokens=["serve"],
        prog="hello-cli",
    )
    assert any(f["code"] == "stale_command" for f in report["fail"])


def test_hello_cli_template_passes_lint(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    info = build(str(repo), output=str(out), config=OFF)
    manifest = json.loads((out / "manual-manifest.json").read_text(encoding="utf-8"))
    lint = next(v for v in manifest["validators"] if v["name"] == "galaxy-lint")
    assert lint["status"] == "passed", (out / "qa" / "galaxy-lint.json").read_text(encoding="utf-8")
    assert info["manifest"]["completed"] is True
    md = (out / "output" / "hello-cli-users-guide.md").read_text(encoding="utf-8")
    assert "pile of flags" not in md.lower()
    assert "### Use " not in md
    assert "hello-cli serve" not in md
    assert "**Type**" in md
    assert "**You should now see:**" in md
    assert "You will:" in md

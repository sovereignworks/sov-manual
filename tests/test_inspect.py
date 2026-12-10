from __future__ import annotations

from sov_manual.engine import inspect
from tests.conftest import git_repo


def test_inspect_writes_required_sidecar_files(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    info = inspect(str(repo), output=str(out))
    assert info["product"]["name"] == "hello-cli"
    assert (out / "questions.md").read_text(encoding="utf-8").strip()
    assert (out / "limitations.md").read_text(encoding="utf-8").strip()
    assert (out / "evidence" / "product-map.json").is_file()
    assert (out / "evidence" / "claims.jsonl").is_file()
    assert (out / "source" / "writer-brief.md").is_file()


def test_inspect_classifies_cli_and_finds_start(tmp_path):
    repo = git_repo(tmp_path)
    info = inspect(str(repo), output=str(tmp_path / "build"))
    assert info["product"]["primary_surface"] == "cli"
    assert "start" in info["product"]["subcommands"]
    assert "version" in info["product"]["subcommands"]


def test_this_package_does_not_inherit_fixture_commands():
    from pathlib import Path

    from sov_manual.inspect import inspect_repository

    root = Path(__file__).resolve().parents[1]
    product = inspect_repository(root)["product"]
    assert "inspect" in product["subcommands"]
    assert "build" in product["subcommands"]
    assert "start" not in product["subcommands"]
    assert "version" not in product["subcommands"]
    assert product["primary_surface"] == "cli"

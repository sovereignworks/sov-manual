"""Slice 2: disposable-venv exercise and procedure replay."""

from __future__ import annotations

import json

import pytest

from sov_manual.engine import build
from sov_manual.errors import Refusal
from sov_manual.exercise import exercise_product, execute_mode
from sov_manual.package import write_manifest
from sov_manual.replay import taught_program_commands
from tests.conftest import git_repo

OFF = {"verification": {"execute_product": "off"}}
VENV = {"verification": {"execute_product": "venv"}}
DOCKER = {"verification": {"execute_product": "docker"}}


def test_execute_off_leaves_replay_unknown(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    info = build(str(repo), output=str(out), config=OFF)
    manifest = json.loads((out / "manual-manifest.json").read_text(encoding="utf-8"))
    replay = next(v for v in manifest["validators"] if v["name"] == "procedure-replay")
    assert replay["status"] == "unknown"
    assert info["manifest"]["completed"] is True
    assert manifest["evidence"]["observed"] == 0


def test_venv_exercise_observes_and_replays(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    info = build(str(repo), output=str(out), config=VENV)
    assert info["exercise"]["ok"] is True
    manifest = json.loads((out / "manual-manifest.json").read_text(encoding="utf-8"))
    replay = next(v for v in manifest["validators"] if v["name"] == "procedure-replay")
    assert replay["status"] == "passed"
    assert manifest["completed"] is True
    assert manifest["evidence"]["observed"] >= 1
    summary = json.loads((out / "evidence" / "runs" / "summary.json").read_text(encoding="utf-8"))
    assert summary["isolation"] == "disposable-venv"
    md = (out / "output" / "hello-cli-users-guide.md").read_text(encoding="utf-8")
    assert "hello-cli serve" not in md
    assert "Hello, friend." in md
    assert "hello-cli 1.2.0" in md
    assert (out / "screenshots" / "raw" / "cmd-start.txt").read_text(encoding="utf-8").startswith(
        "Hello, friend."
    )
    html = (out / "output" / "hello-cli-users-guide.html").read_text(encoding="utf-8")
    assert '<pre class="transcript">' in html
    assert "Hello, friend." in html
    assert '<figure class="screen"' in html
    assert "<svg" in html
    assert (out / "output" / "screens" / "cmd-start.svg").is_file()
    vis = next(v for v in manifest["validators"] if v["name"] == "observed-transcripts")
    assert vis["status"] == "passed"
    report = json.loads((out / "qa" / "procedure-replay.json").read_text(encoding="utf-8"))
    taught = {r["taught"] for r in report["results"]}
    assert "hello-cli start" in taught
    assert "hello-cli version" in taught


def test_docker_does_not_silently_become_venv(tmp_path):
    repo = git_repo(tmp_path)
    product_map = {
        "product": {"name": "hello-cli", "entry_points": ["hello-cli"], "subcommands": ["start"]}
    }
    with pytest.raises(Refusal) as exc:
        exercise_product(repo, tmp_path / "build", product_map, config=DOCKER)
    assert exc.value.code in {"sandbox_unavailable", "sandbox_not_implemented"}


def test_failed_replay_blocks_completed(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    build(str(repo), output=str(out), config=OFF)
    product_map = json.loads((out / "evidence" / "product-map.json").read_text(encoding="utf-8"))
    pin = json.loads((out / "evidence" / "pin.json").read_text(encoding="utf-8"))
    claims = [
        json.loads(line)
        for line in (out / "evidence" / "claims.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    manifest = write_manifest(
        out,
        product_map=product_map,
        pin=pin,
        claims=claims,
        replay={"ok": False, "failed": ["hello-cli start"], "taught_count": 1},
        require_replay=True,
    )
    assert manifest["completed"] is False
    replay = next(v for v in manifest["validators"] if v["name"] == "procedure-replay")
    assert replay["status"] == "failed"


def test_taught_commands_skip_uninstall():
    md = (
        "Type `hello-cli start`.\n"
        "Type `hello-cli version`.\n"
        "Run `pip uninstall hello-cli`.\n"
    )
    taught = taught_program_commands(md, "hello-cli")
    assert taught == [["start"], ["version"]]


def test_taught_commands_include_help_flags():
    md = "Type `hello-cli inspect --help`.\n"
    assert taught_program_commands(md, "hello-cli") == [["inspect", "--help"]]


def test_execute_mode_aliases():
    assert execute_mode({"verification": {"execute_product": "none"}}) == "off"
    assert execute_mode({"verification": {"execute_product": "sandbox"}}) == "docker"
    assert execute_mode(None) == "venv"

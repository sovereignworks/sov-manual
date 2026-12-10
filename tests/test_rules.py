"""Rulebook lookup, evidence, and put_chapter stay on the Port."""

from __future__ import annotations

from pathlib import Path

import pytest

from sov_manual.chapters import get_evidence, list_sources, put_chapter
from sov_manual.engine import inspect
from sov_manual.errors import Refusal
from sov_manual.rules import rules_example, rules_get, rules_index, rules_search, writer_brief
from tests.conftest import git_repo


def test_packaged_rulebook_matches_docs():
    root = Path(__file__).resolve().parents[1]
    canonical = (root / "docs" / "PRODUCT.md").read_text(encoding="utf-8")
    packed = (root / "sov_manual" / "style" / "galaxy-84" / "PRODUCT.md").read_text(encoding="utf-8")
    assert packed == canonical


def test_rules_index_has_cookbook_and_voice():
    index = rules_index()
    ids = {s["id"] for s in index["sections"]}
    assert "13.5" in ids
    assert "16.6" in ids
    assert "12" in ids


def test_rules_search_and_get():
    hits = rules_search("cookbook spread")
    assert hits["hits"]
    assert any(h["id"].startswith("13") for h in hits["hits"])
    body = rules_get("13.5")
    assert "Cookbook" in body["title"] or "cookbook" in body["body"].lower()
    voice = rules_example("voice")
    assert voice["id"].startswith("16")


def test_rules_get_unknown_refuses():
    with pytest.raises(Refusal) as exc:
        rules_get("99.9")
    assert exc.value.code == "unknown_section"


def test_writer_brief_is_short():
    brief = writer_brief()
    assert "You are the technical writer" in brief["text"]
    assert len(brief["text"]) < 4000


def test_evidence_and_chapter(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    inspect(str(repo), output=str(out))
    pin = get_evidence(str(out), "pin")
    assert pin["present"] is True
    assert pin["json"]["repository"]
    sources = list_sources(str(out))
    names = [f["path"] for f in sources["files"]]
    assert any(n.startswith("README") or n == "pyproject.toml" for n in names)
    wrote = put_chapter(str(out), "users-guide", "# Hello\n\nYou type a command.\n")
    assert (out / "source" / "chapters" / "users-guide.md").read_text(encoding="utf-8").startswith(
        "# Hello"
    )
    assert wrote["id"] == "users-guide"
    brief = get_evidence(str(out), "writer-brief")
    assert brief["present"] is True
    with pytest.raises(Refusal) as exc:
        put_chapter(str(out), "Not Valid", "x")
    assert exc.value.code == "bad_chapter_id"

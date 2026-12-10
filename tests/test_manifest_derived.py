"""Completion is derived. Narration without artifacts is not success."""

from __future__ import annotations

import json

from sov_manual.engine import build
from sov_manual.package import write_manifest
from tests.conftest import git_repo


OFF = {"verification": {"execute_product": "off"}}


def test_build_derives_completed_when_md_and_pdfs_exist(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    info = build(str(repo), output=str(out), config=OFF)
    assert info["manifest"]["completed"] is True
    manifest = json.loads((out / "manual-manifest.json").read_text(encoding="utf-8"))
    assert manifest["completed"] is True
    assert (out / "output" / "hello-cli-users-guide.md").stat().st_size > 0
    assert (out / "output" / "hello-cli-users-guide-screen.pdf").read_bytes()[:4] == b"%PDF"
    assert (out / "output" / "hello-cli-users-guide-print.pdf").read_bytes()[:4] == b"%PDF"


def test_missing_pdf_makes_completed_false(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    build(str(repo), output=str(out), config=OFF)
    pdf = out / "output" / "hello-cli-users-guide-screen.pdf"
    pdf.unlink()
    product_map = json.loads((out / "evidence" / "product-map.json").read_text(encoding="utf-8"))
    pin = json.loads((out / "evidence" / "pin.json").read_text(encoding="utf-8"))
    claims = [
        json.loads(line)
        for line in (out / "evidence" / "claims.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    manifest = write_manifest(out, product_map=product_map, pin=pin, claims=claims)
    assert manifest["completed"] is False
    # An agent cannot make it true by editing the field — derive overwrote it
    stored = json.loads((out / "manual-manifest.json").read_text(encoding="utf-8"))
    stored["completed"] = True
    (out / "manual-manifest.json").write_text(json.dumps(stored), encoding="utf-8")
    again = write_manifest(out, product_map=product_map, pin=pin, claims=claims)
    assert again["completed"] is False


def test_missing_markdown_makes_completed_false(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    build(str(repo), output=str(out), config=OFF)
    (out / "output" / "hello-cli-users-guide.md").unlink()
    product_map = json.loads((out / "evidence" / "product-map.json").read_text(encoding="utf-8"))
    pin = json.loads((out / "evidence" / "pin.json").read_text(encoding="utf-8"))
    claims = [
        json.loads(line)
        for line in (out / "evidence" / "claims.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    manifest = write_manifest(out, product_map=product_map, pin=pin, claims=claims)
    assert manifest["completed"] is False

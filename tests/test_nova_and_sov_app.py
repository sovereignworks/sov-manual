"""Tests for Nova factpack extraction, drift verification, book rendering, and manual-smith SOV App."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sov_manual.book_render import render_book_html, write_book_bundle
from sov_manual.cli import main as cli_main
from sov_manual.drift_verify import verify_markdown_against_factpack
from sov_manual.nova_extract import SCHEMA_VERSION, extract_factpack
from sov_manual.sov_app import ManualSmithApp


def _make_sample_repo(root: Path) -> Path:
    repo = root / "sample-app"
    (repo / "sample_pkg").mkdir(parents=True)
    (repo / "sample_pkg" / "api.py").write_text(
        '"""Sample API."""\n'
        "class FakeApp:\n"
        "    def get(self, p): return lambda fn: fn\n"
        "    def post(self, p): return lambda fn: fn\n"
        "app = FakeApp()\n"
        'CONTRACT = "sov.sample.item@1"\n'
        '@app.get("/api/items")\n'
        "def list_items():\n"
        "    return []\n"
        '@app.post("/api/items/{item_id}")\n'
        "def update_item(item_id: str):\n"
        "    return item_id\n",
        encoding="utf-8",
    )
    (repo / "sample_pkg" / "models.py").write_text(
        "def Column(*a, **k): return None\n"
        "class ItemModel:\n"
        '    __tablename__ = "items"\n'
        "    id = Column(int)\n"
        "    title = Column(str)\n",
        encoding="utf-8",
    )
    pack = repo / "packs" / "sample-pack"
    pack.mkdir(parents=True)
    (pack / "sov-app.toml").write_text(
        'schema_version = 1\n[app]\nname = "sample-pack"\nkind = "sov-app"\n'
        '[contracts]\nconsumes = []\nproduces = ["sov.sample.item@1"]\n',
        encoding="utf-8",
    )
    (pack / "tools.yaml").write_text(
        "tools:\n  - name: codex.list_items\n",
        encoding="utf-8",
    )
    (pack / "policy.yaml").write_text(
        "rules:\n  codex.list_items: allow\n",
        encoding="utf-8",
    )
    return repo


def test_nova_extract_and_drift_verify_pass_and_fail(tmp_path: Path) -> None:
    repo = _make_sample_repo(tmp_path)
    fp = extract_factpack([repo])
    assert fp["schema"] == SCHEMA_VERSION
    assert fp["summary"]["routes"] == 2
    assert fp["summary"]["models"] == 1
    assert fp["summary"]["packs"] == 1
    assert fp["summary"]["tools"] == 1
    assert "sov.sample.item@1" in fp["contracts"]

    good_md = (
        "# Architecture\n\n"
        "Route `GET /api/items` is implemented at `sample-app/sample_pkg/api.py:8`.\n"
        "Mutation `POST /api/items/{item_id}` uses `codex.list_items` and `sov.sample.item@1`.\n"
    )
    res_ok = verify_markdown_against_factpack(good_md, fp)
    assert res_ok["verdict"] == "PASS"
    assert res_ok["ok"] is True
    assert res_ok["drifts"] == []
    assert res_ok["checked"]["total"] == 5

    bad_md = (
        "Bad anchor `sample-app/sample_pkg/api.py:999` and range `sample-app/sample_pkg/api.py:L1-9999` "
        "and wrong method `DELETE /api/items` and invented prefix `GET /admin/api/items` "
        "and `codex.missing_tool` and `sov.fake.contract@9`.\n"
    )
    res_fail = verify_markdown_against_factpack(bad_md, fp)
    assert res_fail["verdict"] == "FAIL"
    assert res_fail["ok"] is False
    assert len(res_fail["drifts"]) == 6
    assert {d["kind"] for d in res_fail["drifts"]} == {"anchor", "route", "tool", "contract"}

    res_unk = verify_markdown_against_factpack("# Plain prose with no code citations\n", fp)
    assert res_unk["verdict"] == "UNKNOWN"
    assert res_unk["ok"] is False


def test_book_render_distinct_profiles_and_manifest(tmp_path: Path) -> None:
    md = "# Welcome\n\n## First Step\n\n1. **Open** the desk.\n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
    nova_html = render_book_html(md, title="Inside Test", profile="nova", subtitle="Tech Lead")
    galaxy_html = render_book_html(md, title="Owner Guide", profile="galaxy-84", subtitle="Guide")
    assert "NOVA TECH-LEAD COMPANION" in nova_html
    assert "GALAXY-84 OWNER'S GUIDE" in galaxy_html
    assert "#FCFBF7" in galaxy_html
    assert "#1d4ed8" in nova_html
    assert 'id="book-search"' in nova_html

    with pytest.raises(ValueError, match="Unsupported profile"):
        write_book_bundle(md, output_dir=tmp_path / "bad", slug="x", title="X", profile="bogus")
    assert not (tmp_path / "bad").exists()

    svg_html = render_book_html("![Arch](assets/a.svg)\n", title="T", profile="nova")
    assert '<img src="assets/a.svg"' in svg_html
    assert "<svg" not in svg_html

    bundle = write_book_bundle(
        md, output_dir=tmp_path / "out", slug="test-book", title="Inside Test", profile="nova"
    )
    assert bundle["ok"] is True
    manifest = json.loads(Path(bundle["manifest_path"]).read_text(encoding="utf-8"))
    assert manifest["schema"] == "sov.manual.book@1"
    assert "index.html" in manifest["artifacts"]
    assert "test-book.md" in manifest["artifacts"]


def test_manual_smith_app_and_cli_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _make_sample_repo(tmp_path)
    app = ManualSmithApp(repos_root=tmp_path, library_dir=tmp_path / "lib")

    with pytest.raises(ValueError, match="Invalid repository name"):
        app.extract_factpack(["../etc"])

    fp = app.dispatch("manual.extract_factpack", {"repos": ["sample-app"]})
    assert fp["schema"] == SCHEMA_VERSION

    ver = app.dispatch(
        "manual.verify_drift",
        {
            "book_slug": "sample-nova",
            "repos": ["sample-app"],
            "markdown": "See `sample-app/sample_pkg/api.py:8` and `codex.list_items`.",
        },
    )
    assert ver["ok"] is True

    ren = app.dispatch(
        "manual.render_book",
        {
            "book_slug": "sample-nova",
            "title": "Sample Nova",
            "profile": "nova",
            "markdown": "# Sample Nova\n\nBody text.\n",
        },
    )
    assert ren["ok"] is True

    catalog = app.dispatch("manual.list_books", {})
    assert len(catalog["books"]) == 1
    assert catalog["books"][0]["slug"] == "sample-nova"
    assert catalog["books"][0]["verdict"] == "UNKNOWN"

    ren_verified = app.dispatch(
        "manual.render_book",
        {
            "book_slug": "sample-verified",
            "title": "Sample Verified",
            "profile": "nova",
            "markdown": "See `sample-app/sample_pkg/api.py:8` and `codex.list_items`.\n",
            "repos": ["sample-app"],
        },
    )
    assert ren_verified["ok"] is True
    catalog2 = app.dispatch("manual.list_books", {})
    by_slug = {b["slug"]: b for b in catalog2["books"]}
    assert by_slug["sample-verified"]["verdict"] == "PASS"

    fp_file = tmp_path / "fp.json"
    md_file = tmp_path / "guide.md"
    md_file.write_text("# Guide\n\nSee `sample-app/sample_pkg/api.py:8`.\n", encoding="utf-8")

    assert cli_main(["nova-extract", str(repo), "--output", str(fp_file), "--json"]) == 0
    out_extract = json.loads(capsys.readouterr().out)
    assert out_extract["ok"] is True

    assert cli_main(["drift-verify", str(md_file), "--factpack", str(fp_file), "--json"]) == 0
    out_drift = json.loads(capsys.readouterr().out)
    assert out_drift["verdict"] == "PASS"

    assert (
        cli_main(
            [
                "render-book",
                str(md_file),
                "--profile",
                "nova",
                "--title",
                "CLI Book",
                "--slug",
                "cli-book",
                "--factpack",
                str(fp_file),
                "--output-dir",
                str(tmp_path / "cli-out"),
                "--json",
            ]
        )
        == 0
    )
    out_book = json.loads(capsys.readouterr().out)
    assert out_book["ok"] is True


def test_book_render_includes_click_to_zoom_lightbox_for_both_profiles() -> None:
    from sov_manual.book_render import render_book_html

    md = "# Tour\n\n![Desktop dashboard screenshot](assets/dash.png)\n"
    for profile in ("galaxy-84", "nova"):
        doc = render_book_html(md, title="Tour Book", profile=profile)
        assert 'class="screen-zoom-btn"' in doc
        assert 'id="screen-lightbox"' in doc
        assert 'aria-modal="true"' in doc
        assert 'src="assets/dash.png"' in doc
        assert "Click to zoom" in doc
        assert "openLb(btn)" in doc


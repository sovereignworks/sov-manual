"""Slice 3: observed terminal transcripts; invented screenshots fail."""

from __future__ import annotations

import json

from sov_manual.engine import build
from sov_manual.html import markdown_to_html
from sov_manual.package import write_manifest
from sov_manual.transcripts import check_visuals, redact
from tests.conftest import git_repo

OFF = {"verification": {"execute_product": "off"}}


def test_execute_off_does_not_invent_output(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    info = build(str(repo), output=str(out), config=OFF)
    md = (out / "output" / "hello-cli-users-guide.md").read_text(encoding="utf-8")
    assert "Hello, friend." not in md
    assert "did not capture a terminal transcript" in md
    manifest = json.loads((out / "manual-manifest.json").read_text(encoding="utf-8"))
    vis = next(v for v in manifest["validators"] if v["name"] == "observed-transcripts")
    assert vis["status"] == "unknown"
    assert info["manifest"]["completed"] is True


def test_invented_screenshot_fails_completed(tmp_path):
    repo = git_repo(tmp_path)
    out = tmp_path / "build"
    build(str(repo), output=str(out), config=OFF)
    md_path = out / "output" / "hello-cli-users-guide.md"
    md = md_path.read_text(encoding="utf-8") + "\n![The start window](screenshots/raw/invented.png)\n"
    md_path.write_text(md, encoding="utf-8")
    visuals = check_visuals(md, out, transcripts=None, require=False)
    assert visuals["status"] == "failed"
    assert visuals["invented"]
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
        visuals=visuals,
        require_visuals=False,
    )
    assert manifest["completed"] is False
    vis = next(v for v in manifest["validators"] if v["name"] == "observed-transcripts")
    assert vis["status"] == "failed"


def test_html_renders_transcript_fence():
    html = markdown_to_html("# Title\n\n```\nHello, friend.\n```\n", title="t")
    assert '<pre class="transcript"><code>Hello, friend.</code></pre>' in html


def test_html_renders_screen_image():
    html = markdown_to_html("![hello-cli start](screens/cmd-start.svg)\n", title="t")
    assert '<figure class="screen">' in html
    assert 'src="screens/cmd-start.svg"' in html


def test_html_inlines_local_svg(tmp_path):
    screens = tmp_path / "screens"
    screens.mkdir()
    (screens / "cmd-start.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><text>Hello, friend.</text></svg>\n',
        encoding="utf-8",
    )
    html = markdown_to_html(
        "![hello-cli start](screens/cmd-start.svg)\n",
        title="t",
        asset_root=tmp_path,
    )
    assert "<svg" in html
    assert "Hello, friend." in html
    assert "<img" not in html


def test_redact_secrets_in_transcript():
    assert "[redacted]" in redact("api_key: super-secret-value")
    assert "Hello, friend." in redact("Hello, friend.")

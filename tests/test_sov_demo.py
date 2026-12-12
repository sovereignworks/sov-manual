"""Unit and real-boundary tests for sov-demo (HTML5 slideshow/video renderer, manual bridge & throwaway launcher)."""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from sov_manual.demo_render import compile_demo_to_manual, render_demo_bundle
from sov_manual.demo_runner import _managed_target, _run_action, main


def test_render_demo_bundle_and_compile_to_manual(tmp_path: Path) -> None:
    demo_dir = tmp_path / "demo_out"
    steps_dir = demo_dir / "steps"
    steps_dir.mkdir(parents=True)
    # Minimal 1x1 valid PNG bytes for step screenshots
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
        b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    (steps_dir / "01_home.png").write_bytes(png_bytes)
    (steps_dir / "02_draft.png").write_bytes(png_bytes)
    (demo_dir / "demo.webm").write_bytes(b"WEBM_STUB")

    manifest: dict[str, Any] = {
        "schema": "sov.demo.manifest@1",
        "app_name": "infinite-codex",
        "title": "The Infinite Codex — Live Short Story Walkthrough",
        "subtitle": "From blank page to staged EPUB with zero errors.",
        "guide_url": "/codex-guide/",
        "video_webm": "demo.webm",
        "video_mp4": "",
        "steps": [
            {
                "id": "home",
                "title": "Home & Guided Setup",
                "narration": "Start in Plotter or Pantser mode.",
                "caption": "Zero upfront Story Bible lock.",
                "screenshot": "steps/01_home.png",
                "video_offset_s": 0.5,
            },
            {
                "id": "draft",
                "title": "Unified Swain Drafting",
                "narration": "Write Action & Sequel together with live entity links.",
                "caption": "Zero-cost canon pills.",
                "screenshot": "steps/02_draft.png",
                "video_offset_s": 4.2,
            },
        ],
        "qa": {"console_errors": 0, "overflow_count": 0, "verified_steps": 2, "passed": True},
    }

    idx = render_demo_bundle(manifest, demo_dir)
    assert idx.is_file()
    html = idx.read_text(encoding="utf-8")
    assert "Interactive Slideshow" in html
    assert "HD Video Walkthrough" in html
    assert "demo.webm" in html
    assert "2 Verified Steps" in html
    assert "/codex-guide/" in html
    assert json.loads((demo_dir / "manifest.json").read_text(encoding="utf-8"))["app_name"] == "infinite-codex"

    # CLI re-render works cleanly from manifest.json
    rerender_dir = tmp_path / "rerender"
    assert main(["render", str(demo_dir / "manifest.json"), "--out", str(rerender_dir)]) == 0
    assert (rerender_dir / "index.html").is_file()

    # Bridge to Galaxy-84 illustrated manual
    manual_dir = tmp_path / "manual_out"
    res = compile_demo_to_manual(manifest, demo_dir, manual_dir)
    assert (manual_dir / "index.html").is_file()
    assert (manual_dir / "assets" / "01_home.png").is_file()
    assert (manual_dir / "assets" / "02_draft.png").is_file()
    assert "infinite-codex-guide" in str(res.get("markdown_path", ""))


def test_managed_target_boots_real_http_server_and_tears_down_cleanly() -> None:
    """Real subprocess boundary test: boots stdlib http.server in temp dir, verifies 200, proves teardown."""
    seen_url = ""
    seen_tmp = ""
    sb = {
        "app_url": "http://127.0.0.1:{PORT}",
        "launch": {
            "command": [sys.executable, "-m", "http.server", "{PORT}", "--bind", "127.0.0.1", "--directory", "{TEMP_DIR}"],
            "health_url": "http://127.0.0.1:{PORT}/",
            "timeout_s": 10.0,
        },
    }
    with _managed_target(sb) as base_url:
        seen_url = base_url
        with urllib.request.urlopen(base_url, timeout=3.0) as resp:  # noqa: S310
            assert resp.status == 200
            body = resp.read().decode("utf-8", errors="ignore")
            assert "Directory listing" in body
        # Temp dir exists during context; record path from /tmp
        matches = list(Path("/tmp").glob("sov-demo-*"))
        assert matches
        seen_tmp = str(matches[-1])

    # After context exits, server must be dead and temp dir must be cleaned up.
    assert seen_url
    with pytest.raises(Exception):  # noqa: B017
        urllib.request.urlopen(seen_url, timeout=1.0)  # noqa: S310
    assert not Path(seen_tmp).exists()


def test_run_action_dispatch_and_refusal() -> None:
    calls: list[tuple[str, Any]] = []

    class FakePage:
        def goto(self, url: str, **_kw: Any) -> None:
            calls.append(("goto", url))

        def wait_for_selector(self, sel: str, **_kw: Any) -> None:
            calls.append(("wait_selector", sel))

        def click(self, sel: str, **_kw: Any) -> None:
            calls.append(("click", sel))

        def evaluate(self, script: str) -> None:
            calls.append(("eval", script))

    fp = FakePage()
    _run_action(fp, {"type": "goto", "url": "{BASE_URL}/home"}, "http://127.0.0.1:9999/")
    _run_action(fp, {"type": "click", "selector": "#go"}, "http://127.0.0.1:9999")
    _run_action(fp, {"type": "scroll_top"}, "http://127.0.0.1:9999")
    assert calls[0] == ("goto", "http://127.0.0.1:9999/home")
    assert ("click", "#go") in calls
    assert ("eval", "() => window.scrollTo(0, 0)") in calls

    with pytest.raises(ValueError, match="unsupported_demo_action"):
        _run_action(fp, {"type": "teleport"}, "http://127.0.0.1:9999")

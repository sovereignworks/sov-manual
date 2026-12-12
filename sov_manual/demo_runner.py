"""Reusable app-agnostic Playwright HD video + screenshot + QA + slideshow runner (sov-demo)."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sov_manual.demo_render import compile_demo_to_manual, render_demo_bundle


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _sub_vars(val: str, mapping: dict[str, str]) -> str:
    out = val
    for k, v in mapping.items():
        out = out.replace(f"{{{k}}}", v)
    return out


def _wait_health(url: str, timeout_s: float = 25.0) -> None:
    deadline = time.monotonic() + timeout_s
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    last_err = "not_started"
    while time.monotonic() < deadline:
        try:
            with opener.open(url, timeout=2.0) as resp:  # noqa: S310 - local demo health check
                if 200 <= resp.status < 400:
                    return
        except Exception as exc:  # noqa: BLE001
            last_err = str(exc)
        time.sleep(0.2)
    raise RuntimeError(f"demo_target_unready:{url}:{last_err}")


def _pgroup_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False


def _terminate_proc(proc: subprocess.Popen[Any]) -> None:
    pgid = proc.pid
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    for _ in range(25):
        if proc.poll() is not None and not _pgroup_alive(pgid):
            return
        time.sleep(0.1)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=3.0)
    except subprocess.TimeoutExpired:
        pass


@contextmanager
def _managed_target(storyboard: dict[str, Any]):
    """Boot an isolated throwaway app when storyboard.launch is set, guaranteeing teardown."""
    launch = storyboard.get("launch")
    if not launch:
        yield str(storyboard.get("app_url") or "")
        return
    port = _free_port()
    with tempfile.TemporaryDirectory(prefix="sov-demo-") as tmp_dir:
        tvars = {"PORT": str(port), "TEMP_DIR": tmp_dir}
        cmd = [_sub_vars(str(c), tvars) for c in launch["command"]]
        env = dict(os.environ)
        for k, v in (launch.get("env") or {}).items():
            env[str(k)] = _sub_vars(str(v), tvars)
        cwd = _sub_vars(str(launch["cwd"]), tvars) if launch.get("cwd") else None
        log_path = Path(tmp_dir) / "app.log"
        with log_path.open("wb") as log_f:
            proc = subprocess.Popen(
                cmd,
                env=env,
                cwd=cwd,
                stdout=log_f,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            try:
                base_url = _sub_vars(str(storyboard.get("app_url") or f"http://127.0.0.1:{port}"), tvars)
                health_url = _sub_vars(str(launch.get("health_url") or base_url), tvars)
                _wait_health(health_url, timeout_s=float(launch.get("timeout_s", 25.0)))
                yield base_url
            finally:
                _terminate_proc(proc)


def _act_goto(page: Any, action: dict[str, Any], base_url: str, sel: str, timeout: int) -> None:
    url = str(action.get("url") or "").replace("{BASE_URL}", base_url.rstrip("/"))
    page.goto(url, wait_until=str(action.get("wait_until") or "networkidle"), timeout=max(timeout, 20000))


def _act_click(page: Any, _a: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    page.wait_for_selector(sel, state="visible", timeout=timeout)
    page.click(sel, timeout=timeout)


def _act_fill(page: Any, action: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    page.wait_for_selector(sel, state="visible", timeout=timeout)
    page.fill(sel, str(action.get("value") or ""), timeout=timeout)


def _act_select(page: Any, action: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    page.wait_for_selector(sel, state="visible", timeout=timeout)
    page.select_option(sel, str(action.get("value") or ""), timeout=timeout)


def _act_check(page: Any, _a: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    page.wait_for_selector(sel, state="visible", timeout=timeout)
    page.check(sel, timeout=timeout)


def _act_uncheck(page: Any, _a: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    page.wait_for_selector(sel, state="visible", timeout=timeout)
    page.uncheck(sel, timeout=timeout)


def _act_wait_text(page: Any, action: dict[str, Any], _u: str, _s: str, timeout: int) -> None:
    page.get_by_text(str(action.get("text") or ""), exact=False).first.wait_for(
        state="visible", timeout=timeout
    )


def _act_click_nth(page: Any, action: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    loc = page.locator(sel).nth(int(action.get("index", 0)))
    loc.wait_for(state="visible", timeout=timeout)
    loc.click(timeout=timeout)


def _act_fill_nth(page: Any, action: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    loc = page.locator(sel).nth(int(action.get("index", 0)))
    loc.wait_for(state="visible", timeout=timeout)
    loc.fill(str(action.get("value") or ""), timeout=timeout)


def _act_check_nth(page: Any, action: dict[str, Any], _u: str, sel: str, timeout: int) -> None:
    loc = page.locator(sel).nth(int(action.get("index", 0)))
    loc.wait_for(state="visible", timeout=timeout)
    loc.check(timeout=timeout)


_ACTION_HANDLERS: dict[str, Any] = {
    "goto": _act_goto,
    "click": _act_click,
    "click_nth": _act_click_nth,
    "fill": _act_fill,
    "fill_nth": _act_fill_nth,
    "select": _act_select,
    "check": _act_check,
    "check_nth": _act_check_nth,
    "uncheck": _act_uncheck,
    "press": lambda p, a, _u, s, t: p.press(s, str(a.get("key") or "Enter"), timeout=t),
    "wait_selector": lambda p, a, _u, s, t: p.wait_for_selector(s, state=str(a.get("state") or "visible"), timeout=t),
    "wait_hidden": lambda p, _a, _u, s, t: p.wait_for_selector(s, state="hidden", timeout=t),
    "wait_text": _act_wait_text,
    "wait_ms": lambda p, a, _u, _s, _t: p.wait_for_timeout(int(a.get("ms", 500))),
    "eval": lambda p, a, _u, _s, _t: p.evaluate(str(a.get("script") or "")),
    "scroll_top": lambda p, _a, _u, _s, _t: p.evaluate("() => window.scrollTo(0, 0)"),
}


def _run_action(page: Any, action: dict[str, Any], base_url: str) -> None:
    kind = str(action.get("type") or "")
    handler = _ACTION_HANDLERS.get(kind)
    if handler is None:
        raise ValueError(f"unsupported_demo_action:{kind}")
    handler(page, action, base_url, str(action.get("selector") or ""), int(action.get("timeout_ms", 10000)))


def _maybe_transcode_mp4(webm_path: Path, mp4_path: Path) -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not webm_path.is_file():
        return ""
    res = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(webm_path),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(mp4_path),
        ],
        capture_output=True,
        check=False,
    )
    return mp4_path.name if res.returncode == 0 and mp4_path.is_file() else ""


def _verify_step(
    page: Any, step: dict[str, Any], step_id: str, console_errors: list[str]
) -> int:
    if console_errors:
        raise AssertionError(f"Console/Page errors at step '{step_id}': {console_errors}")
    body = page.inner_text("body") if step.get("assert_text") else ""
    for txt in step.get("assert_text") or []:
        if str(txt) not in body:
            raise AssertionError(f"Missing expected text {txt!r} at step '{step_id}'")
    if not step.get("assert_no_overflow", True):
        return 0
    if page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1"):
        raise AssertionError(f"Horizontal overflow detected at step '{step_id}'")
    return 0


def _run_single_step(
    page: Any,
    step: dict[str, Any],
    idx: int,
    t0: float,
    base_url: str,
    steps_dir: Path,
    default_pause: int,
    console_errors: list[str],
) -> tuple[dict[str, Any], int]:
    step_id = str(step.get("id") or f"step-{idx:02d}")
    offset_s = round(max(0.0, time.monotonic() - t0), 2)
    for act in step.get("actions") or []:
        _run_action(page, act, base_url)
    pause_ms = int(step.get("pause_ms", default_pause))
    if pause_ms > 0:
        page.wait_for_timeout(pause_ms)
    overflow = _verify_step(page, step, step_id, console_errors)
    shot_rel = ""
    if step.get("capture", True):
        shot_name = f"{idx:02d}_{step_id}.png"
        page.screenshot(path=str(steps_dir / shot_name))
        shot_rel = f"steps/{shot_name}"
    rec = {
        "id": step_id,
        "title": str(step.get("title") or f"Step {idx}"),
        "narration": str(step.get("narration") or ""),
        "caption": str(step.get("caption") or ""),
        "screenshot": shot_rel,
        "video_offset_s": offset_s,
    }
    return rec, overflow


def _execute_steps(
    page: Any,
    storyboard: dict[str, Any],
    base_url: str,
    steps_dir: Path,
    console_errors: list[str],
) -> tuple[list[dict[str, Any]], int]:
    t0 = time.monotonic()
    default_pause = int(storyboard.get("step_pause_ms", 900))
    recorded: list[dict[str, Any]] = []
    overflow_count = 0
    for idx, step in enumerate(storyboard.get("steps") or [], start=1):
        rec, ov = _run_single_step(
            page, step, idx, t0, base_url, steps_dir, default_pause, console_errors
        )
        recorded.append(rec)
        overflow_count += ov
    return recorded, overflow_count


def _save_video(video_obj: Any, out_dir: Path) -> tuple[str, str]:
    if video_obj is None:
        return "", ""
    src_vid = Path(video_obj.path())
    if not src_vid.is_file():
        return "", ""
    dest_webm = out_dir / "demo.webm"
    shutil.copy2(src_vid, dest_webm)
    return dest_webm.name, _maybe_transcode_mp4(dest_webm, out_dir / "demo.mp4")


def _record_browser_session(
    storyboard: dict[str, Any],
    base_url: str,
    out_dir: Path,
    steps_dir: Path,
    vp: dict[str, Any],
    console_errors: list[str],
) -> tuple[list[dict[str, Any]], int, str, str]:
    sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright
    record_video = bool(storyboard.get("record_video", True))
    with tempfile.TemporaryDirectory(prefix="sov-demo-vid-") as vid_tmp:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx_kwargs: dict[str, Any] = {"viewport": vp}
            if record_video:
                ctx_kwargs["record_video_dir"] = vid_tmp
                ctx_kwargs["record_video_size"] = vp
            ctx = browser.new_context(**ctx_kwargs)
            page = ctx.new_page()
            page.on(
                "console",
                lambda m: console_errors.append(f"console.{m.type}: {m.text}")
                if m.type == "error"
                else None,
            )
            page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))
            if storyboard.get("dialog_response") is not None:
                resp_txt = str(storyboard["dialog_response"])
                page.on("dialog", lambda d: d.accept(resp_txt))
            steps_out, overflow_count = _execute_steps(
                page, storyboard, base_url, steps_dir, console_errors
            )
            video_obj = page.video if record_video else None
            ctx.close()
            browser.close()
            video_webm, video_mp4 = _save_video(video_obj, out_dir)
    return steps_out, overflow_count, video_webm, video_mp4


def run_demo(
    storyboard: dict[str, Any],
    out_dir: Path,
    *,
    compile_manual_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute a declarative SOV-APP demo storyboard, recording HD video + screenshots + QA proof."""
    out_dir.mkdir(parents=True, exist_ok=True)
    steps_dir = out_dir / "steps"
    steps_dir.mkdir(parents=True, exist_ok=True)
    vp = storyboard.get("viewport") or {"width": 1280, "height": 720}
    console_errors: list[str] = []

    with _managed_target(storyboard) as base_url:
        steps_out, overflow_count, video_webm, video_mp4 = _record_browser_session(
            storyboard, base_url, out_dir, steps_dir, vp, console_errors
        )

    manifest: dict[str, Any] = {
        "schema": "sov.demo.manifest@1",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "app_name": str(storyboard.get("app_name") or "sov-app"),
        "title": str(storyboard.get("title") or "SOV-APP Walkthrough"),
        "subtitle": str(storyboard.get("subtitle") or ""),
        "manual_title": str(storyboard.get("manual_title") or storyboard.get("title") or ""),
        "guide_url": str(storyboard.get("guide_url") or ""),
        "viewport": vp,
        "video_webm": video_webm,
        "video_mp4": video_mp4,
        "steps": steps_out,
        "qa": {
            "console_errors": len(console_errors),
            "overflow_count": overflow_count,
            "verified_steps": len(steps_out),
            "passed": len(console_errors) == 0 and overflow_count == 0,
        },
    }
    render_demo_bundle(manifest, out_dir)
    if compile_manual_dir is not None:
        compile_demo_to_manual(manifest, out_dir, compile_manual_dir)
    return manifest


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sov-demo", description="Reusable SOV-APP walkthrough video & slideshow engine")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="Run a declarative storyboard JSON against a live or throwaway SOV-APP")
    r.add_argument("storyboard", type=Path)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--manual-out", type=Path, default=None)
    r.add_argument("--json", action="store_true")
    rd = sub.add_parser("render", help="Re-render HTML5 slideshow from an existing demo manifest.json")
    rd.add_argument("manifest", type=Path)
    rd.add_argument("--out", type=Path, required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "render":
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        out = render_demo_bundle(manifest, args.out, src_dir=args.manifest.resolve().parent)
        print(str(out))
        return 0
    sb = json.loads(args.storyboard.read_text(encoding="utf-8"))
    manifest = run_demo(sb, args.out, compile_manual_dir=args.manual_out)
    if args.json:
        print(json.dumps(manifest, indent=2))
    else:
        print(f"sov-demo OK: {len(manifest['steps'])} steps -> {args.out / 'index.html'}")
    return 0 if (manifest.get("qa") or {}).get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Standalone phone-friendly HTML5 Video + Interactive Slideshow renderer & Galaxy-84 bridge for sov-demo."""

from __future__ import annotations

import html
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sov_manual.book_render import write_book_bundle

_DEMO_CSS = """
:root {
  --bg: #0e1116; --panel: #161b22; --panel-2: #1d2430; --border: #2b3444;
  --text: #eef2f7; --muted: #9aa6b8; --accent: #63b3ed; --ok: #3fb950;
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--bg); color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  line-height: 1.5; overflow-x: hidden; }
.wrap { max-width: 1120px; margin: 0 auto; padding: 18px 16px 48px; }
header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
  gap: 12px; border-bottom: 1px solid var(--border); padding-bottom: 14px; margin-bottom: 16px; }
h1 { margin: 0; font-size: clamp(1.3rem, 3vw, 1.85rem); letter-spacing: -0.01em; }
.sub { color: var(--muted); margin: 4px 0 0; font-size: 0.94rem; }
.badges { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.badge { font-size: 0.78rem; padding: 4px 10px; border-radius: 999px; background: var(--panel-2);
  border: 1px solid var(--border); color: var(--text); white-space: nowrap; }
.badge.ok { border-color: rgba(63,185,80,.45); color: #8be29a; }
.tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
.tab, .btn { background: var(--panel-2); color: var(--text); border: 1px solid var(--border);
  border-radius: 8px; padding: 8px 14px; font-size: 0.9rem; cursor: pointer; }
.tab.active, .btn.primary { background: #1e3a5f; border-color: var(--accent); color: #fff; }
.card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }
.hidden { display: none !important; }
.stage-frame { position: relative; background: #07090d; border-radius: 10px; overflow: hidden;
  border: 1px solid var(--border); cursor: zoom-in; }
.stage-frame img { display: block; width: 100%; height: auto; max-height: 68vh; object-fit: contain; margin: 0 auto; }
.controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 10px; margin: 12px 0; }
.ctrl-group { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.counter { color: var(--muted); font-size: 0.88rem; font-variant-numeric: tabular-nums; }
.narration { background: var(--panel-2); border: 1px solid var(--border); border-radius: 10px;
  padding: 12px 14px; }
.narration h2 { margin: 0 0 4px; font-size: 1.05rem; }
.narration p { margin: 0; color: #d5dde8; font-size: 0.94rem; }
.narration .cap { margin-top: 6px; color: var(--muted); font-size: 0.84rem; }
.strip { display: grid; grid-template-columns: repeat(auto-fill, minmax(145px, 1fr)); gap: 8px; margin-top: 12px; }
.thumb { background: var(--panel-2); border: 2px solid transparent; border-radius: 8px; padding: 6px;
  text-align: left; cursor: pointer; color: var(--text); }
.thumb.active { border-color: var(--accent); background: #1a2d44; }
.thumb img { width: 100%; aspect-ratio: 16 / 10; object-fit: cover; border-radius: 4px; display: block; }
.thumb span { display: block; font-size: 0.76rem; margin-top: 5px; color: #dbe4f0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
video { width: 100%; max-height: 70vh; border-radius: 10px; background: #000; border: 1px solid var(--border); }
.jump-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.jump-chip { background: var(--panel-2); border: 1px solid var(--border); color: var(--text);
  border-radius: 999px; padding: 5px 10px; font-size: 0.8rem; cursor: pointer; }
.jump-chip:hover { border-color: var(--accent); }
.lb { position: fixed; inset: 0; background: rgba(4,6,10,.92); display: flex; flex-direction: column;
  align-items: center; justify-content: center; padding: 16px; z-index: 999; }
.lb img { max-width: 96vw; max-height: 84vh; border-radius: 8px; border: 1px solid var(--border); }
.lb-cap { color: var(--muted); margin-top: 10px; font-size: 0.9rem; text-align: center; }
@media (max-width: 600px) {
  .wrap { padding: 12px 10px 36px; }
  .strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
"""

_DEMO_JS = """
(function(){
  const steps = window.__SOV_DEMO_STEPS__ || [];
  let idx = 0, timer = null, touchX = null;
  const img = document.getElementById('slide-img');
  const titleEl = document.getElementById('slide-title');
  const narEl = document.getElementById('slide-narration');
  const capEl = document.getElementById('slide-caption');
  const cntEl = document.getElementById('slide-counter');
  const playBtn = document.getElementById('btn-play');
  const thumbs = Array.from(document.querySelectorAll('.thumb'));
  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lb-img');
  const lbCap = document.getElementById('lb-cap');
  function show(n) {
    if (!steps.length) return;
    idx = (n + steps.length) % steps.length;
    const s = steps[idx];
    img.src = s.screenshot; img.alt = s.title;
    titleEl.textContent = (idx + 1) + '. ' + s.title;
    narEl.textContent = s.narration || '';
    capEl.textContent = s.caption || '';
    cntEl.textContent = 'Step ' + (idx + 1) + ' of ' + steps.length;
    thumbs.forEach((t, i) => t.classList.toggle('active', i === idx));
  }
  function stopAuto() { if (timer) { clearInterval(timer); timer = null; } if (playBtn) playBtn.textContent = 'Play Slideshow'; }
  function toggleAuto() {
    if (timer) { stopAuto(); return; }
    if (playBtn) playBtn.textContent = 'Pause Slideshow';
    timer = setInterval(() => show(idx + 1), 4500);
  }
  document.getElementById('btn-prev')?.addEventListener('click', () => { stopAuto(); show(idx - 1); });
  document.getElementById('btn-next')?.addEventListener('click', () => { stopAuto(); show(idx + 1); });
  playBtn?.addEventListener('click', toggleAuto);
  thumbs.forEach((t, i) => t.addEventListener('click', () => { stopAuto(); show(i); }));
  const stage = document.getElementById('stage-frame');
  stage?.addEventListener('click', () => {
    if (!steps.length) return;
    lbImg.src = steps[idx].screenshot; lbCap.textContent = (idx + 1) + '. ' + steps[idx].title;
    lb.classList.remove('hidden');
  });
  stage?.addEventListener('touchstart', e => { touchX = e.changedTouches[0].screenX; }, { passive: true });
  stage?.addEventListener('touchend', e => {
    if (touchX === null) return;
    const dx = e.changedTouches[0].screenX - touchX; touchX = null;
    if (Math.abs(dx) > 40) { stopAuto(); show(idx + (dx < 0 ? 1 : -1)); }
  }, { passive: true });
  lb?.addEventListener('click', () => lb.classList.add('hidden'));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') lb?.classList.add('hidden');
    if (e.key === 'ArrowRight') { stopAuto(); show(idx + 1); }
    if (e.key === 'ArrowLeft') { stopAuto(); show(idx - 1); }
  });
  const tabSlide = document.getElementById('tab-slides');
  const tabVid = document.getElementById('tab-video');
  const paneSlide = document.getElementById('pane-slides');
  const paneVid = document.getElementById('pane-video');
  const vid = document.getElementById('demo-video');
  function setMode(m) {
    const isVid = m === 'video';
    tabSlide?.classList.toggle('active', !isVid);
    tabVid?.classList.toggle('active', isVid);
    paneSlide?.classList.toggle('hidden', isVid);
    paneVid?.classList.toggle('hidden', !isVid);
    if (isVid) stopAuto();
  }
  tabSlide?.addEventListener('click', () => setMode('slides'));
  tabVid?.addEventListener('click', () => setMode('video'));
  document.querySelectorAll('.jump-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      if (!vid) return;
      setMode('video');
      vid.currentTime = Math.max(0, parseFloat(btn.dataset.sec || '0'));
      vid.play().catch(() => {});
    });
  });
  show(0);
})();
"""


def _safe_json_for_script(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def _video_pane_html(manifest: dict[str, Any]) -> tuple[str, str]:
    sources: list[str] = []
    if manifest.get("video_mp4"):
        sources.append(f'<source src="{html.escape(str(manifest["video_mp4"]))}" type="video/mp4" />')
    if manifest.get("video_webm"):
        sources.append(f'<source src="{html.escape(str(manifest["video_webm"]))}" type="video/webm" />')
    if not sources:
        return "", ""
    chips = "".join(
        f'<button class="jump-chip" type="button" data-sec="{float(s.get("video_offset_s", 0.0)):.1f}">'
        f'{i + 1}. {html.escape(str(s["title"]))} ({float(s.get("video_offset_s", 0.0)):.0f}s)</button>'
        for i, s in enumerate(manifest.get("steps") or [])
    )
    tab_btn = '<button id="tab-video" class="tab" type="button">HD Video Walkthrough</button>'
    pane = (
        '<section id="pane-video" class="card hidden">'
        '<video id="demo-video" controls playsinline preload="metadata">'
        + "".join(sources)
        + "Your browser cannot play embedded video; use the Interactive Slideshow tab.</video>"
        f'<div class="jump-bar">{chips}</div></section>'
    )
    return tab_btn, pane


def _copy_demo_media(manifest: dict[str, Any], src_dir: Path | None, out_dir: Path) -> None:
    if src_dir is None or src_dir.resolve() == out_dir.resolve():
        return
    rels = [str(manifest.get("video_webm") or ""), str(manifest.get("video_mp4") or "")]
    rels.extend(str(s.get("screenshot") or "") for s in manifest.get("steps") or [])
    for rel in rels:
        if not rel or Path(rel).is_absolute():
            continue
        src = (src_dir / rel).resolve()
        if src.is_file() and src.is_relative_to(src_dir.resolve()):
            dst = out_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def render_demo_bundle(
    manifest: dict[str, Any], out_dir: Path, *, src_dir: Path | None = None
) -> Path:
    """Render a standalone phone-friendly HTML5 Video + Interactive Slideshow page."""
    out_dir.mkdir(parents=True, exist_ok=True)
    _copy_demo_media(manifest, src_dir, out_dir)
    steps = list(manifest.get("steps") or [])
    qa = manifest.get("qa") or {}
    vid_tab, vid_pane = _video_pane_html(manifest)
    thumbs = "".join(
        f'<button class="thumb" type="button">'
        f'<img src="{html.escape(str(s["screenshot"]))}" alt="{html.escape(str(s["title"]))}" loading="lazy" />'
        f'<span>{i + 1}. {html.escape(str(s["title"]))}</span></button>'
        for i, s in enumerate(steps)
    )
    guide_link = (
        f'<a class="badge" href="{html.escape(str(manifest["guide_url"]))}" style="text-decoration:none;">'
        "Illustrated Manual</a>"
        if manifest.get("guide_url")
        else ""
    )
    page_html = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\" />"
        '<meta name="viewport" content="width=device-width,initial-scale=1" />'
        f"<title>{html.escape(str(manifest.get('title') or 'SOV-APP Walkthrough'))}</title>"
        f"<style>{_DEMO_CSS}</style></head><body><div class=\"wrap\">"
        "<header><div>"
        f"<h1>{html.escape(str(manifest.get('title') or 'SOV-APP Walkthrough'))}</h1>"
        f"<p class=\"sub\">{html.escape(str(manifest.get('subtitle') or ''))}</p>"
        "</div><div class=\"badges\">"
        f'<span class="badge ok">{len(steps)} Verified Steps</span>'
        f'<span class="badge ok">{int(qa.get("console_errors", 0))} Console Errors</span>'
        f'<span class="badge ok">{int(qa.get("overflow_count", 0))} Overflow</span>'
        f"{guide_link}</div></header>"
        '<div class="tabs">'
        '<button id="tab-slides" class="tab active" type="button">Interactive Slideshow</button>'
        f"{vid_tab}</div>"
        '<section id="pane-slides" class="card">'
        '<div id="stage-frame" class="stage-frame" title="Click to zoom">'
        '<img id="slide-img" src="" alt="Walkthrough step" /></div>'
        '<div class="controls"><div class="ctrl-group">'
        '<button id="btn-prev" class="btn" type="button">Previous</button>'
        '<button id="btn-play" class="btn primary" type="button">Play Slideshow</button>'
        '<button id="btn-next" class="btn" type="button">Next</button>'
        '</div><span id="slide-counter" class="counter"></span></div>'
        '<div class="narration"><h2 id="slide-title"></h2>'
        '<p id="slide-narration"></p><div id="slide-caption" class="cap"></div></div>'
        f'<div class="strip">{thumbs}</div></section>'
        f"{vid_pane}"
        '<div id="lightbox" class="lb hidden" role="dialog" aria-label="Full resolution screenshot">'
        '<img id="lb-img" src="" alt="" /><div id="lb-cap" class="lb-cap"></div></div>'
        f"<script>window.__SOV_DEMO_STEPS__={_safe_json_for_script(steps)};{_DEMO_JS}</script>"
        "</div></body></html>"
    )
    index_path = out_dir / "index.html"
    index_path.write_text(page_html, encoding="utf-8")
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return index_path


def _format_step_md(idx: int, step: dict[str, Any]) -> str:
    shot_name = Path(str(step.get("screenshot") or "")).name
    block = [f"## {idx}. {step['title']}"]
    if shot_name:
        block.append(f"![{step['title']}](assets/{shot_name})")
    if step.get("narration"):
        block.append(str(step["narration"]))
    if step.get("caption"):
        block.append(f"> {step['caption']}")
    return "\n\n".join(block)


def compile_demo_to_manual(
    manifest: dict[str, Any], demo_dir: Path, manual_out: Path
) -> dict[str, Any]:
    """Compile a verified sov-demo run directly into a Galaxy-84 illustrated manual bundle."""
    title = str(manifest.get("manual_title") or manifest.get("title") or "App Walkthrough Guide")
    subtitle = str(manifest.get("subtitle") or "Auto-generated from a verified live run.")
    qa = manifest.get("qa") or {}
    steps = list(manifest.get("steps") or [])
    parts = [f"# {title}\n\n{subtitle}\n"] + [_format_step_md(i, s) for i, s in enumerate(steps, 1)]
    assets_src = demo_dir / "steps"
    slug = str(manifest.get("app_name") or "sov-app").lower().replace(" ", "-") + "-guide"
    return write_book_bundle(
        "\n\n".join(parts) + "\n",
        output_dir=manual_out,
        slug=slug,
        title=title,
        profile="galaxy-84",
        subtitle=subtitle,
        badges=[
            (f"{len(steps)} Verified Steps", True),
            (f"{int(qa.get('console_errors', 0))} Console Errors", int(qa.get("console_errors", 0)) == 0),
            (f"{int(qa.get('overflow_count', 0))} Overflow", int(qa.get("overflow_count", 0)) == 0),
        ],
        assets_dir=assets_src if assets_src.is_dir() else None,
        verification={
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "source_demo": str(manifest.get("title") or ""),
            "qa": qa,
        },
    )

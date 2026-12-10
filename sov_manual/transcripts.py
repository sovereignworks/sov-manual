"""Observed terminal transcripts. Invented screenshots are a failed build."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
_SECRET = re.compile(
    r"(?i)((?:api[_-]?key|access[_-]?token|secret|password|bearer)\s*[:=]\s*)\S+"
)


def redact(text: str) -> str:
    return _SECRET.sub(r"\1[redacted]", text or "")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def terminal_svg(title: str, body: str, *, width: int = 640) -> str:
    """A screen figure of observed terminal output. Not an invented product UI."""
    lines = (body or "").splitlines() or [""]
    lines = lines[:40]
    row, pad, chrome = 16, 14, 22
    height = chrome + pad + row * max(len(lines), 1) + pad
    texts = []
    y = chrome + pad + 11
    for line in lines:
        texts.append(
            f'<text x="{pad}" y="{y}" font-family="ui-monospace, Consolas, monospace" '
            f'font-size="12" fill="#171717">{xml_escape(line)}</text>'
        )
        y += row
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<rect width="{width}" height="{height}" fill="#F4F1EA" stroke="#C9C6BF" stroke-width="1"/>'
        f'<rect width="{width}" height="{chrome}" fill="#C92A22"/>'
        f'<text x="10" y="15" font-family="Georgia, serif" font-size="11" fill="#FCFBF7">'
        f"{xml_escape(title)}</text>"
        f"{''.join(texts)}</svg>\n"
    )


def publish_screens(build_dir: Path) -> None:
    """Copy captured screen figures next to the reader Markdown/HTML."""
    src = build_dir / "screenshots" / "annotated"
    dest = build_dir / "output" / "screens"
    dest.mkdir(parents=True, exist_ok=True)
    if not src.is_dir():
        return
    for path in src.glob("*.svg"):
        shutil.copy2(path, dest / path.name)


def write_transcripts(build_dir: Path, summary: dict) -> dict:
    """Persist stdout from successful product runs as versioned transcripts."""
    pin_path = build_dir / "evidence" / "pin.json"
    pin = json.loads(pin_path.read_text(encoding="utf-8")) if pin_path.is_file() else {}
    raw = build_dir / "screenshots" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    annotated = build_dir / "screenshots" / "annotated"
    annotated.mkdir(parents=True, exist_ok=True)
    captures = []
    by_subcommand: dict[str, dict] = {}
    for rec in summary.get("runs") or []:
        sub = rec.get("subcommand")
        if not sub or rec.get("exit_code") != 0:
            continue
        rid = rec.get("id") or f"cmd-{sub}"
        stdout = redact(rec.get("stdout") or "")
        stderr = redact(rec.get("stderr") or "")
        body = stdout if stdout.strip() else "(the command produced no output.)\n"
        txt = raw / f"{rid}.txt"
        txt.write_text(body, encoding="utf-8")
        title = " ".join(str(x) for x in (rec.get("observed_argv") or [sub]))
        if len(title) > 60:
            title = sub
        svg = terminal_svg(f"Terminal · {title}", body)
        svg_path = annotated / f"{rid}.svg"
        svg_path.write_text(svg, encoding="utf-8")
        meta = {
            "id": rid,
            "kind": "terminal-transcript",
            "subcommand": sub,
            "observed_argv": rec.get("observed_argv") or [sub],
            "argv": rec.get("argv") or [],
            "screen": f"screens/{rid}.svg",
            "repository_ref": pin.get("sha"),
            "isolation": summary.get("isolation"),
            "platform": sys.platform,
            "captured_at": rec.get("started")
            or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "exit_code": rec.get("exit_code"),
            "bytes": txt.stat().st_size,
            "sha256": _sha256_text(body),
            "stderr_redacted": bool(stderr.strip()),
        }
        (raw / f"{rid}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        captures.append(meta)
        by_subcommand[sub] = {
            "id": rid,
            "stdout": body,
            "path": str(txt.as_posix()),
            "screen": f"screens/{rid}.svg",
            **meta,
        }
    index = {
        "kind": "terminal-transcripts",
        "isolation": summary.get("isolation"),
        "captures": captures,
    }
    (build_dir / "screenshots" / "index.json").write_text(
        json.dumps(index, indent=2) + "\n", encoding="utf-8"
    )
    publish_screens(build_dir)
    return {"by_subcommand": by_subcommand, "captures": captures, "index": index}


def load_transcripts(build_dir: Path) -> dict:
    index_path = build_dir / "screenshots" / "index.json"
    by_subcommand: dict[str, dict] = {}
    captures: list[dict] = []
    if index_path.is_file():
        index = json.loads(index_path.read_text(encoding="utf-8"))
        captures = list(index.get("captures") or [])
        raw = build_dir / "screenshots" / "raw"
        for meta in captures:
            sub = meta.get("subcommand")
            rid = meta.get("id")
            if not sub or not rid:
                continue
            txt = raw / f"{rid}.txt"
            stdout = txt.read_text(encoding="utf-8") if txt.is_file() else ""
            by_subcommand[sub] = {
                **meta,
                "stdout": stdout,
                "path": str(txt.as_posix()),
                "screen": meta.get("screen") or f"screens/{rid}.svg",
            }
        return {"by_subcommand": by_subcommand, "captures": captures, "index": index}
    summary_path = build_dir / "evidence" / "runs" / "summary.json"
    if summary_path.is_file():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        return write_transcripts(build_dir, summary)
    return {"by_subcommand": {}, "captures": [], "index": None}


def invented_image_refs(markdown: str, build_dir: Path) -> list[str]:
    """Image refs that are not captured assets on disk. Those are invented."""
    bad = []
    for match in _IMAGE.finditer(markdown or ""):
        href = match.group(1).strip()
        if href.startswith(("http://", "https://", "data:")):
            bad.append(href)
            continue
        name = Path(href).name
        candidates = [
            build_dir / href,
            build_dir / "output" / href,
            build_dir / "screenshots" / "annotated" / name,
            build_dir / "screenshots" / "raw" / name,
        ]
        if not any(p.is_file() and p.stat().st_size > 0 for p in candidates):
            bad.append(href)
    return bad


def check_visuals(
    markdown: str,
    build_dir: Path,
    *,
    transcripts: dict | None,
    require: bool,
) -> dict:
    invented = invented_image_refs(markdown, build_dir)
    by_sub = (transcripts or {}).get("by_subcommand") or {}
    missing = []
    unmatched = []
    if require:
        if not by_sub:
            missing.append("no-transcripts")
        for sub, rec in by_sub.items():
            body = (rec.get("stdout") or "").strip()
            if body and body not in (markdown or ""):
                unmatched.append(sub)
    ok = not invented and not missing and not unmatched
    if invented:
        status = "failed"
        reason = "invented screenshot or image not captured from the pinned build"
    elif require and (missing or unmatched):
        status = "failed"
        reason = "observed transcript missing from the composed manual"
    elif not by_sub:
        status = "unknown"
        reason = "execute_product is off or no terminal transcripts were captured"
        ok = False
    else:
        status = "passed"
        reason = None
        ok = True
    return {
        "ok": ok and status == "passed",
        "status": status,
        "reason": reason,
        "invented": invented,
        "missing": missing,
        "unmatched": unmatched,
        "captured": sorted(by_sub),
    }

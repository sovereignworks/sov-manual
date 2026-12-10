"""Evidence fetch, allowlisted source reads, put_chapter. Build dir only."""

from __future__ import annotations

import json
import re
from pathlib import Path

from sov_manual.errors import Refusal
from sov_manual.rules import write_brief

_CHAPTER_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_SECRETISH = re.compile(r"(?i)(?:^\.env$|secret|credential|id_rsa|\.pem$)")
_EVIDENCE = {
    "pin": "evidence/pin.json",
    "product-map": "evidence/product-map.json",
    "claims": "evidence/claims.jsonl",
    "limitations": "limitations.md",
    "questions": "questions.md",
    "transcripts": "screenshots/index.json",
    "runs": "evidence/runs/summary.json",
    "writer-brief": "source/writer-brief.md",
}
_SOURCE_NAMES = ("README.md", "README", "MANUAL.md", "pyproject.toml")
_MAX_FILES = 8
_MAX_BYTES = 80_000


def _build(path: str | Path) -> Path:
    dest = Path(path).resolve()
    if not dest.is_dir():
        raise Refusal("missing_build", f"{dest} is not a build directory")
    return dest


def get_evidence(build_directory: str, name: str) -> dict:
    dest = _build(build_directory)
    key = (name or "").strip()
    if key not in _EVIDENCE:
        raise Refusal(
            "unknown_evidence",
            f"unknown evidence {name!r}",
            remedy="Use pin, product-map, claims, limitations, questions, transcripts, runs, writer-brief.",
        )
    if key == "writer-brief" and not (dest / _EVIDENCE[key]).is_file():
        write_brief(dest)
    path = dest / _EVIDENCE[key]
    if not path.is_file():
        return {"name": key, "present": False, "path": _EVIDENCE[key], "text": None}
    raw = path.read_bytes()[:_MAX_BYTES]
    text = raw.decode("utf-8", errors="replace")
    body: dict = {"name": key, "present": True, "path": _EVIDENCE[key], "bytes": len(raw)}
    if path.suffix == ".json":
        try:
            body["json"] = json.loads(text)
        except json.JSONDecodeError:
            body["text"] = text
    else:
        body["text"] = text
    return body


def list_sources(build_directory: str) -> dict:
    dest = _build(build_directory)
    pin_path = dest / "evidence" / "pin.json"
    if not pin_path.is_file():
        raise Refusal("missing_pin", "list_sources needs a pinned build")
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    root = Path(pin["repository"]).resolve()
    files = []
    for name in _SOURCE_NAMES:
        p = root / name
        if p.is_file():
            files.append(p)
    map_path = dest / "evidence" / "product-map.json"
    if map_path.is_file():
        product = json.loads(map_path.read_text(encoding="utf-8"))
        scripts = (product.get("product") or {}).get("entry_points") or []
        for py in root.rglob("*.py"):
            if any(part in {".git", "tests", ".venv", "node_modules"} for part in py.parts):
                continue
            text = py.read_text(encoding="utf-8", errors="replace")[:4000]
            if "add_parser(" in text or (scripts and any(s.replace("-", "_") in py.name for s in scripts)):
                files.append(py)
                break
    out = []
    for p in files[:_MAX_FILES]:
        try:
            p.resolve().relative_to(root)
        except ValueError:
            continue
        if _SECRETISH.search(p.name):
            continue
        data = p.read_bytes()[:_MAX_BYTES]
        out.append(
            {
                "path": str(p.relative_to(root)).replace("\\", "/"),
                "bytes": len(data),
                "text": data.decode("utf-8", errors="replace"),
            }
        )
    return {"repository": str(root), "files": out}


def put_chapter(build_directory: str, chapter_id: str, markdown: str) -> dict:
    dest = _build(build_directory)
    cid = (chapter_id or "").strip().lower()
    if not _CHAPTER_ID.match(cid):
        raise Refusal("bad_chapter_id", "chapter id must be lowercase letters, digits, and hyphens")
    if not (markdown or "").strip():
        raise Refusal("empty_chapter", "put_chapter needs markdown")
    folder = dest / "source" / "chapters"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{cid}.md"
    path.write_text(markdown, encoding="utf-8")
    return {"id": cid, "path": str(path.as_posix()), "bytes": path.stat().st_size}

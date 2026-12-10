"""Heuristic Galaxy lint. Shape and honesty — not warmth."""

from __future__ import annotations

import json
import re
from pathlib import Path

_FAIL_PHRASES = (
    "pile of flags",
    "configure as needed",
    "important!!!",
    "just click",
)
_FAIL_WORDS = ("obviously", "simply", "easy", "trivial")
_USE_CMD = re.compile(r"(?im)^###\s+Use\s+[a-z0-9][a-z0-9-]*\s*$")
_STEP = re.compile(r"(?m)^\d+\.\s+")
_IMPERATIVE = re.compile(
    r"^\d+\.\s+(?:\*\*)?(Type|Press|Run|Open|Choose|Enter|Select|Click|Drag|Install|Confirm)\b"
)
_RESULT = re.compile(r"\*\*You should now see:\*\*")
_UNKNOWN_FENCE = re.compile(r"(?m)^:::[a-zA-Z]")
_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
_JUST = re.compile(r"\bjust\b", re.I)
_YOU = re.compile(r"\byou\b", re.I)
_SENTENCE = re.compile(r"[^.!?]+[.!?]", re.S)
_COOKBOOK_HEAD = re.compile(r"(?m)^### (.+)$")


def _words_fail(text: str) -> list[str]:
    low = text.lower()
    found = [p for p in _FAIL_PHRASES if p in low]
    for w in _FAIL_WORDS:
        if re.search(rf"\b{w}\b", low):
            found.append(w)
    return found


def _cookbook_blocks(text: str) -> list[str]:
    parts = re.split(r"(?m)^## Cookbook\s*$", text, maxsplit=1)
    if len(parts) < 2:
        return []
    rest = re.split(r"(?m)^## ", parts[1], maxsplit=1)[0]
    blocks = re.split(r"(?m)^### ", rest)
    return ["### " + b for b in blocks[1:] if b.strip()]


def lint_markdown(
    text: str,
    *,
    build_dir: Path | None = None,
    require_results: bool = False,
    stale_tokens: list[str] | None = None,
    prog: str | None = None,
) -> dict:
    findings: list[dict] = []
    for phrase in _words_fail(text):
        findings.append({"level": "fail", "code": "banned_filler", "detail": phrase})
    if _USE_CMD.search(text):
        findings.append(
            {
                "level": "fail",
                "code": "use_subcommand_title",
                "detail": "Cookbook titles must be reader jobs, not 'Use inspect'",
            }
        )
    if _UNKNOWN_FENCE.search(text):
        findings.append({"level": "fail", "code": "unknown_tag", "detail": "only the five Galaxy tags are allowed"})
    for href in _IMAGE.findall(text):
        if href.startswith(("http://", "https://", "data:")):
            findings.append({"level": "fail", "code": "invented_image", "detail": href})
            continue
        if build_dir is not None:
            name = Path(href).name
            candidates = [
                build_dir / href,
                build_dir / "output" / href,
                build_dir / "screenshots" / "annotated" / name,
            ]
            if not any(p.is_file() for p in candidates):
                findings.append({"level": "fail", "code": "invented_image", "detail": href})
    tutorial = text.split("## Care")[0] if "## Care" in text else text
    if prog:
        for token in stale_tokens or []:
            if re.search(rf"`{re.escape(prog)}\s+{re.escape(token)}\b", tutorial):
                findings.append({"level": "fail", "code": "stale_command", "detail": token})
    welcome = text.split("## How to use this manual")[0] if "## Welcome" in text else text[:1500]
    if welcome and not _YOU.search(welcome):
        findings.append({"level": "warn", "code": "welcome_without_you", "detail": "Welcome never addresses the reader as you"})
    if _JUST.search(text) and "just click" not in text.lower():
        findings.append({"level": "warn", "code": "just", "detail": "avoid 'just'"})
    for block in _cookbook_blocks(text):
        steps = _STEP.findall(block)
        n = len(steps)
        if n and (n < 3 or n > 7):
            findings.append({"level": "warn", "code": "step_count", "detail": f"{n} steps"})
        for line in block.splitlines():
            if _STEP.match(line) and not _IMPERATIVE.match(line):
                findings.append({"level": "warn", "code": "step_not_imperative", "detail": line[:80]})
        if not _RESULT.search(block):
            hm = re.match(r"### (.+)", block)
            findings.append(
                {
                    "level": "fail" if require_results else "warn",
                    "code": "missing_result",
                    "detail": hm.group(1).strip() if hm else "cookbook",
                }
            )
        for sent in _SENTENCE.findall(block):
            if len(sent.split()) > 28:
                findings.append({"level": "warn", "code": "long_sentence", "detail": sent.strip()[:80]})
    failed = [f for f in findings if f["level"] == "fail"]
    return {
        "ok": not failed,
        "status": "passed" if not failed else "failed",
        "fail": failed,
        "warn": [f for f in findings if f["level"] == "warn"],
        "findings": findings,
    }


def lint_build(build_directory: str) -> dict:
    dest = Path(build_directory).resolve()
    md = None
    candidates = [dest / "source" / "chapters" / "users-guide.md"]
    out_dir = dest / "output"
    if out_dir.is_dir():
        candidates.extend(sorted(out_dir.glob("*-users-guide.md")))
    for candidate in candidates:
        if candidate.is_file():
            md = candidate.read_text(encoding="utf-8")
            break
    if md is None:
        return {
            "ok": False,
            "status": "failed",
            "fail": [{"level": "fail", "code": "no_markdown", "detail": "no users-guide markdown in the build"}],
            "warn": [],
            "findings": [],
        }
    require = (dest / "screenshots" / "index.json").is_file()
    stale: list[str] = []
    prog = None
    map_path = dest / "evidence" / "product-map.json"
    if map_path.is_file():
        product = json.loads(map_path.read_text(encoding="utf-8"))
        stale = [c["token"] for c in (product.get("conflicts") or []) if c.get("token")]
        scripts = (product.get("product") or {}).get("entry_points") or []
        name = (product.get("product") or {}).get("name")
        prog = scripts[0] if scripts else name
    report = lint_markdown(
        md,
        build_dir=dest,
        require_results=require,
        stale_tokens=stale,
        prog=prog,
    )
    qa = dest / "qa"
    qa.mkdir(parents=True, exist_ok=True)
    (qa / "galaxy-lint.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report

"""Index and search docs/PRODUCT.md. Stdlib only — the writer looks up rules."""

from __future__ import annotations

import re
from importlib import resources
from pathlib import Path

from sov_manual.errors import Refusal

_HEADING = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
_ID = re.compile(r"^(\d+(?:\.\d+)?)")


def _rulebook_path() -> Path:
    here = Path(__file__).resolve()
    repo = here.parents[1] / "docs" / "PRODUCT.md"
    if repo.is_file():
        return repo
    try:
        packed = resources.files("sov_manual.style.galaxy-84").joinpath("PRODUCT.md")
        if packed.is_file():
            return Path(str(packed))
    except Exception:
        pass
    raise Refusal("missing_rulebook", "docs/PRODUCT.md is not available")


def load_sections() -> list[dict]:
    text = _rulebook_path().read_text(encoding="utf-8")
    sections: list[dict] = []
    current: dict | None = None
    body: list[str] = []
    for line in text.splitlines():
        m = _HEADING.match(line)
        if m:
            if current is not None:
                current["body"] = "\n".join(body).strip()
                sections.append(current)
            hashes, title = m.group(1), m.group(2).strip()
            ident_m = _ID.match(title)
            ident = ident_m.group(1) if ident_m else title.lower().replace(" ", "-")[:40]
            current = {
                "id": ident,
                "title": title,
                "level": len(hashes),
            }
            body = []
            continue
        if current is not None:
            body.append(line)
    if current is not None:
        current["body"] = "\n".join(body).strip()
        sections.append(current)
    return sections


def rules_index() -> dict:
    sections = load_sections()
    return {
        "rulebook": "docs/PRODUCT.md",
        "profile": "galaxy-84",
        "sections": [{"id": s["id"], "title": s["title"], "level": s["level"]} for s in sections],
    }


def rules_search(query: str, *, limit: int = 8) -> dict:
    q = (query or "").strip().lower()
    if not q:
        raise Refusal("empty_search", "rules_search needs a query")
    terms = [t for t in re.split(r"\s+", q) if t]
    scored = []
    for s in load_sections():
        blob = (s["title"] + "\n" + s["body"]).lower()
        score = sum(blob.count(t) for t in terms)
        if s["id"] in q.replace(" ", ""):
            score += 5
        if score:
            scored.append((score, s))
    scored.sort(key=lambda x: (-x[0], x[1]["id"]))
    hits = []
    for score, s in scored[:limit]:
        snippet = s["body"][:280].replace("\n", " ")
        hits.append({"id": s["id"], "title": s["title"], "score": score, "snippet": snippet})
    return {"query": query, "hits": hits}


def rules_get(section_id: str) -> dict:
    want = (section_id or "").strip()
    if not want:
        raise Refusal("empty_section", "rules_get needs a section id such as 13.5")
    sections = load_sections()
    exact = next((s for s in sections if s["id"] == want), None)
    kids = [s for s in sections if s["id"].startswith(want + ".")]
    if exact is None and not kids:
        raise Refusal("unknown_section", f"no rulebook section {want!r}", remedy="Call rules_index.")
    if exact is not None and not kids:
        return {"id": exact["id"], "title": exact["title"], "body": exact["body"]}
    parts = ([exact] if exact else []) + kids
    body = "\n\n".join(f"### {p['title']}\n\n{p['body']}" for p in parts)
    title = exact["title"] if exact else parts[0]["title"]
    return {"id": want, "title": title, "body": body}


def rules_example(kind: str) -> dict:
    k = (kind or "").strip().lower()
    if k == "voice":
        return rules_get("16.6")
    if k == "cookbook":
        return rules_get("13.5")
    if k == "concept":
        return rules_get("13.6")
    raise Refusal(
        "unknown_example",
        f"unknown example kind {kind!r}",
        remedy="Use voice, cookbook, or concept.",
    )


def writer_brief() -> dict:
    try:
        text = resources.files("sov_manual.style.galaxy-84").joinpath("WRITER-BRIEF.md").read_text(
            encoding="utf-8"
        )
    except Exception:
        fallback = Path(__file__).resolve().parent / "style" / "galaxy-84" / "WRITER-BRIEF.md"
        text = fallback.read_text(encoding="utf-8") if fallback.is_file() else ""
    if not text.strip():
        raise Refusal("missing_brief", "WRITER-BRIEF.md is missing from the package")
    return {"path": "style/galaxy-84/WRITER-BRIEF.md", "text": text}


def write_brief(build_dir: Path) -> Path:
    dest = Path(build_dir) / "source"
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / "writer-brief.md"
    path.write_text(writer_brief()["text"], encoding="utf-8")
    return path

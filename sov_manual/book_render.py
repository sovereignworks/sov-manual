"""Browsable HTML5 + instant search + Markdown + manifest book renderer for galaxy-84 and nova."""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
from datetime import UTC, datetime
from importlib import resources
from pathlib import Path
from typing import Any

PROFILES = ("galaxy-84", "nova")

_SEARCH_JS = """
(function(){
  const input = document.getElementById('book-search');
  const meta = document.getElementById('search-meta');
  if (!input) return;
  const cards = Array.from(document.querySelectorAll('.section-card'));
  const tocItems = Array.from(document.querySelectorAll('.toc li'));
  input.addEventListener('input', function(){
    const q = input.value.trim().toLowerCase();
    if (!q) {
      cards.forEach(c => c.classList.remove('hidden'));
      tocItems.forEach(li => li.classList.remove('hidden'));
      meta.textContent = '';
      return;
    }
    let shown = 0;
    cards.forEach(c => {
      const hit = c.textContent.toLowerCase().includes(q);
      c.classList.toggle('hidden', !hit);
      if (hit) shown++;
    });
    tocItems.forEach(li => {
      const a = li.querySelector('a');
      const id = a ? a.getAttribute('href').slice(1) : '';
      const sec = id ? document.getElementById(id) : null;
      const card = sec ? sec.closest('.section-card') : null;
      li.classList.toggle('hidden', card ? card.classList.contains('hidden') : false);
    });
    meta.textContent = shown + ' section' + (shown === 1 ? '' : 's') + ' matched';
  });
})();
"""

_GALAXY_SHELL_EXTRA = """
.layout { display: grid; grid-template-columns: 260px minmax(0, 1fr); min-height: 100vh; }
.sidebar {
  position: sticky; top: 0; height: 100vh; overflow-y: auto;
  background: #F6F3EC; border-right: 1px solid #DFDAD0; padding: 20px 18px;
}
.brand { font-size: 11px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: #C92A22; margin-bottom: 4px; }
.book-title { font-family: "Cormorant Garamond", "Georgia", serif; font-size: 21px; font-weight: 600; margin: 0 0 6px; color: #171717; line-height: 1.2; }
.book-meta { font-size: 12px; color: #57534E; margin-bottom: 14px; }
.search-box { width: 100%; padding: 8px 10px; border: 1px solid #C9C6BF; border-radius: 5px; background: #FCFBF7; font-size: 13px; margin-bottom: 8px; }
.search-meta { font-size: 11px; color: #57534E; min-height: 15px; margin-bottom: 10px; }
.toc { list-style: none; padding: 0; margin: 0; }
.toc li { margin: 3px 0; }
.toc a { display: block; padding: 4px 7px; border-radius: 4px; text-decoration: none; color: #171717; font-size: 13px; }
.toc a:hover { background: #EDE8DC; color: #C92A22; }
.toc li.lvl-3 a { padding-left: 16px; font-size: 12px; color: #57534E; }
.content { padding: 28px 40px 64px; max-width: 78ch; width: 100%; min-width: 0; }
.section-card { margin-bottom: 26px; padding-bottom: 18px; border-bottom: 0.5pt solid #DFDAD0; }
.badge-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
.badge { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 11px; background: #F4F1EA; border: 0.6pt solid #C9C6BF; color: #171717; }
.badge.ok { border-color: #C92A22; color: #C92A22; }
.table-wrap { width: 100%; overflow-x: auto; margin: 10px 0 14px; }
.hidden { display: none !important; }
body { max-width: none; margin: 0; padding: 0; }
@media (max-width: 900px) {
  .layout { grid-template-columns: 1fr; }
  .sidebar { position: static; height: auto; border-right: none; border-bottom: 1px solid #DFDAD0; }
  .content { padding: 18px 16px 48px; }
}
@media print {
  .sidebar, .search-box, .search-meta { display: none !important; }
  .layout { display: block; }
  .content { padding: 0; max-width: 100%; }
}
"""


def _load_css(profile: str) -> str:
    pkg = "sov_manual.style.nova" if profile == "nova" else "sov_manual.style.galaxy-84"
    fname = "nova.css" if profile == "nova" else "galaxy.css"
    try:
        base = resources.files(pkg).joinpath(fname).read_text(encoding="utf-8")
    except Exception:
        p = Path(__file__).resolve().parent / "style" / profile / fname
        base = p.read_text(encoding="utf-8") if p.exists() else ""
    return base if profile == "nova" else (base + "\n" + _GALAXY_SHELL_EXTRA)


def _slugify(text: str, used: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"
    slug = base
    n = 2
    while slug in used:
        slug = f"{base}-{n}"
        n += 1
    used.add(slug)
    return slug


def _inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+|#[a-zA-Z0-9_-]+|[a-zA-Z0-9_./-]+\.(?:html|pdf|md))\)",
        r'<a href="\2">\1</a>',
        escaped,
    )
    return escaped


def _render_figure(alt: str, src: str, asset_root: Path | None) -> str:
    if asset_root and not src.startswith(("http://", "https://", "data:")):
        disk = (asset_root / src).resolve()
        try:
            disk.relative_to(asset_root.resolve())
        except ValueError:
            disk = None
        if disk and disk.suffix.lower() == ".svg" and disk.is_file():
            svg = disk.read_text(encoding="utf-8").strip()
            if svg.startswith("<?xml"):
                svg = svg.split(">", 1)[-1].strip()
            cap = f"<figcaption>{html.escape(alt)}</figcaption>" if alt else ""
            return f'<figure class="screen" aria-label="{html.escape(alt)}">{svg}{cap}</figure>'
    cap = f"<figcaption>{html.escape(alt)}</figcaption>" if alt else ""
    return (
        f'<figure class="screen"><img src="{html.escape(src)}" alt="{html.escape(alt)}"/>'
        f"{cap}</figure>"
    )


def _consume_fence(lines: list[str], start: int) -> tuple[str, int]:
    lang = lines[start][3:].strip()
    i = start + 1
    buf: list[str] = []
    while i < len(lines) and not lines[i].startswith("```"):
        buf.append(lines[i])
        i += 1
    cls = f' class="transcript lang-{html.escape(lang)}"' if lang else ' class="transcript"'
    return f"<pre{cls}><code>{html.escape(chr(10).join(buf))}</code></pre>", i + 1


def _consume_table(lines: list[str], start: int) -> tuple[str, int]:
    headers = [c.strip() for c in lines[start].strip("|").split("|")]
    i = start + 2
    rows: list[str] = [
        '<div class="table-wrap"><table><thead><tr>'
        + "".join(f"<th>{_inline(h)}</th>" for h in headers)
        + "</tr></thead><tbody>"
    ]
    while i < len(lines) and lines[i].startswith("|"):
        cells = [c.strip() for c in lines[i].strip("|").split("|")]
        rows.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>")
        i += 1
    rows.append("</tbody></table></div>")
    return "".join(rows), i


class _BlockBuilder:
    def __init__(self, asset_root: Path | None, used_slugs: set[str]) -> None:
        self.asset_root = asset_root
        self.used_slugs = used_slugs
        self.toc: list[dict[str, str]] = []
        self.sections: list[tuple[str, list[str]]] = []
        self.cur_id = "intro"
        self.cur_html: list[str] = []
        self.list_mode = ""

    def close_list(self) -> None:
        if self.list_mode:
            self.cur_html.append(f"</{self.list_mode}>")
            self.list_mode = ""

    def flush(self, next_id: str) -> None:
        self.close_list()
        if self.cur_html:
            self.sections.append((self.cur_id, self.cur_html))
        self.cur_id = next_id
        self.cur_html = []

    def add_list_item(self, mode: str, text: str) -> None:
        if self.list_mode != mode:
            self.close_list()
            self.cur_html.append(f"<{mode}>")
            self.list_mode = mode
        self.cur_html.append(f"<li>{_inline(text)}</li>")

    def add_heading(self, level: int, text: str) -> None:
        slug = _slugify(text, self.used_slugs)
        if level in (1, 2):
            self.flush(slug)
        else:
            self.close_list()
        self.cur_html.append(f'<h{level} id="{slug}">{_inline(text)}</h{level}>')
        self.toc.append({"id": slug, "level": str(level), "title": text.strip()})

    def feed_line(self, line: str) -> None:
        img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", line)
        if img:
            self.close_list()
            self.cur_html.append(_render_figure(img.group(1), img.group(2), self.asset_root))
        elif line.startswith("# "):
            self.add_heading(1, line[2:])
        elif line.startswith("## "):
            self.add_heading(2, line[3:])
        elif line.startswith("### "):
            self.add_heading(3, line[4:])
        elif line.startswith("---"):
            self.close_list()
            self.cur_html.append("<hr/>")
        elif line.startswith("> "):
            self.close_list()
            self.cur_html.append(f"<blockquote><p>{_inline(line[2:])}</p></blockquote>")
        elif re.match(r"^\d+\.\s", line):
            self.add_list_item("ol", re.sub(r"^\d+\.\s", "", line))
        elif line.startswith("- "):
            self.add_list_item("ul", line[2:])
        elif line.strip() == "":
            self.close_list()
        else:
            self.close_list()
            self.cur_html.append(f"<p>{_inline(line)}</p>")


def _render_blocks(
    lines: list[str], *, asset_root: Path | None, used_slugs: set[str]
) -> tuple[list[dict[str, str]], list[tuple[str, list[str]]]]:
    b = _BlockBuilder(asset_root, used_slugs)
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            b.close_list()
            chunk, i = _consume_fence(lines, i)
            b.cur_html.append(chunk)
        elif line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|\s*:?-+", lines[i + 1]):
            b.close_list()
            chunk, i = _consume_table(lines, i)
            b.cur_html.append(chunk)
        else:
            b.feed_line(line)
            i += 1
    b.flush("end")
    return b.toc, b.sections


def render_book_html(
    markdown: str,
    *,
    title: str,
    profile: str = "nova",
    subtitle: str = "",
    badges: list[tuple[str, bool]] | None = None,
    asset_root: Path | None = None,
) -> str:
    if profile not in PROFILES:
        raise ValueError(f"Unsupported profile {profile!r}; expected one of {PROFILES}")
    toc, sections = _render_blocks(markdown.splitlines(), asset_root=asset_root, used_slugs=set())
    css = _load_css(profile)
    brand = "NOVA TECH-LEAD COMPANION" if profile == "nova" else "GALAXY-84 OWNER'S GUIDE"
    toc_html = "".join(
        f'<li class="lvl-{item["level"]}"><a href="#{item["id"]}">{html.escape(item["title"])}</a></li>'
        for item in toc
    )
    badge_html = "".join(
        f'<span class="badge{" ok" if is_ok else ""}">{html.escape(label)}</span>'
        for label, is_ok in (badges or [])
    )
    cards_html = "\n".join(
        f'<section class="section-card" data-section="{sid}">\n'
        + "\n".join(chunks)
        + "\n</section>"
        for sid, chunks in sections
    )
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/>'
        '<meta name="viewport" content="width=device-width, initial-scale=1"/>'
        f"<title>{html.escape(title)}</title><style>{css}</style></head><body>"
        '<div class="layout">'
        '<aside class="sidebar">'
        f'<div class="brand">{brand}</div>'
        f'<div class="book-title">{html.escape(title)}</div>'
        f'<div class="book-meta">{html.escape(subtitle)}</div>'
        '<input id="book-search" class="search-box" type="search" placeholder="Search sections..." aria-label="Search sections"/>'
        '<div id="search-meta" class="search-meta"></div>'
        f'<ul class="toc">{toc_html}</ul>'
        "</aside>"
        '<main class="content">'
        f'<div class="badge-bar">{badge_html}</div>'
        f"{cards_html}"
        "</main></div>"
        f"<script>{_SEARCH_JS}</script>"
        "</body></html>\n"
    )


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_book_bundle(
    markdown: str,
    *,
    output_dir: Path,
    slug: str,
    title: str,
    profile: str = "nova",
    subtitle: str = "",
    badges: list[tuple[str, bool]] | None = None,
    assets_dir: Path | None = None,
    verification: dict[str, Any] | None = None,
) -> dict[str, Any]:
    out = output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if assets_dir and assets_dir.is_dir():
        dest_assets = out / "assets"
        dest_assets.mkdir(exist_ok=True)
        for item in sorted(assets_dir.iterdir()):
            if item.is_file() and not item.is_symlink():
                shutil.copy2(item, dest_assets / item.name)

    md_path = out / f"{slug}.md"
    html_path = out / "index.html"
    md_path.write_text(markdown, encoding="utf-8")
    html_text = render_book_html(
        markdown,
        title=title,
        profile=profile,
        subtitle=subtitle,
        badges=badges,
        asset_root=out,
    )
    html_path.write_text(html_text, encoding="utf-8")

    artifacts = {
        md_path.name: {"sha256": _sha256_file(md_path), "bytes": md_path.stat().st_size},
        html_path.name: {"sha256": _sha256_file(html_path), "bytes": html_path.stat().st_size},
    }
    manifest = {
        "schema": "sov.manual.book@1",
        "slug": slug,
        "title": title,
        "profile": profile,
        "generated_at": datetime.now(UTC).isoformat(),
        "verification": verification or {},
        "artifacts": artifacts,
    }
    manifest_path = out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "output_dir": str(out),
        "html_path": str(html_path),
        "markdown_path": str(md_path),
        "manifest_path": str(manifest_path),
        "profile": profile,
        "artifacts": artifacts,
    }

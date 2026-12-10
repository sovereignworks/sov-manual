"""Markdown → Galaxy HTML. Stdlib only."""

from __future__ import annotations

import html
import re
from importlib import resources
from pathlib import Path


def _css() -> str:
    try:
        return resources.files("sov_manual.style.galaxy-84").joinpath("galaxy.css").read_text(
            encoding="utf-8"
        )
    except Exception:
        fallback = Path(__file__).resolve().parent / "style" / "galaxy-84" / "galaxy.css"
        return fallback.read_text(encoding="utf-8") if fallback.exists() else ""


def _inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def markdown_to_html(md: str, *, title: str, asset_root: Path | None = None) -> str:
    body: list[str] = []
    lines = md.splitlines()
    i = 0
    in_ul = False
    in_ol = False
    in_table = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            body.append("</ul>")
            in_ul = False
        if in_ol:
            body.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|\s*-+", lines[i + 1]):
            close_lists()
            headers = [c.strip() for c in line.strip("|").split("|")]
            i += 2
            body.append("<table><thead><tr>" + "".join(f"<th>{_inline(h)}</th>" for h in headers) + "</tr></thead><tbody>")
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip("|").split("|")]
                body.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>")
                i += 1
            body.append("</tbody></table>")
            continue
        elif re.match(r"^!\[[^\]]*\]\([^)]+\)", line):
            close_lists()
            m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", line)
            alt, src = m.group(1), m.group(2)
            disk = None
            if asset_root and not src.startswith(("http://", "https://", "data:")):
                disk = (asset_root / src).resolve()
            if disk and disk.suffix.lower() == ".svg" and disk.is_file():
                svg = disk.read_text(encoding="utf-8").strip()
                if svg.startswith("<?xml"):
                    svg = svg.split(">", 1)[-1].strip()
                body.append(f'<figure class="screen" aria-label="{html.escape(alt)}">{svg}</figure>')
            else:
                body.append(
                    f'<figure class="screen"><img src="{html.escape(src)}" alt="{html.escape(alt)}"/></figure>'
                )
        elif line.startswith("```"):
            close_lists()
            i += 1
            chunk: list[str] = []
            while i < len(lines) and not lines[i].startswith("```"):
                chunk.append(lines[i])
                i += 1
            body.append(
                '<pre class="transcript"><code>'
                + html.escape("\n".join(chunk))
                + "</code></pre>"
            )
        elif line.startswith("# "):
            close_lists()
            body.append(f"<h1>{_inline(line[2:])}</h1>")
        elif line.startswith("## "):
            close_lists()
            body.append(f"<h2>{_inline(line[3:])}</h2>")
        elif line.startswith("### "):
            close_lists()
            body.append(f"<h3>{_inline(line[4:])}</h3>")
        elif line.startswith("---"):
            close_lists()
            body.append("<hr/>")
        elif line.startswith("> "):
            close_lists()
            body.append(f"<blockquote><p>{_inline(line[2:])}</p></blockquote>")
        elif re.match(r"^\d+\.\s", line):
            if in_ul:
                body.append("</ul>")
                in_ul = False
            if not in_ol:
                body.append("<ol>")
                in_ol = True
            body.append(f"<li>{_inline(re.sub(r'^\d+\.\s', '', line))}</li>")
        elif line.startswith("- "):
            if in_ol:
                body.append("</ol>")
                in_ol = False
            if not in_ul:
                body.append("<ul>")
                in_ul = True
            body.append(f"<li>{_inline(line[2:])}</li>")
        elif line.strip() == "":
            close_lists()
        else:
            close_lists()
            body.append(f"<p>{_inline(line)}</p>")
        i += 1
    close_lists()
    css = _css()
    return (
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"/>"
        f"<title>{html.escape(title)}</title><style>{css}</style></head><body>\n"
        + "\n".join(body)
        + "\n</body></html>\n"
    )


def write_html(build_dir: Path, product_map: dict, md: str) -> Path:
    name = product_map["product"]["name"]
    path = build_dir / "output" / f"{name}-users-guide.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    html_text = markdown_to_html(md, title=f"{name} User's Guide", asset_root=path.parent)
    path.write_text(html_text, encoding="utf-8")
    return path

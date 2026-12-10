"""Stdlib PDF writer. Galaxy trim 200 x 233 mm. No third-party renderer required.

The [render] extra (WeasyPrint) may replace this later. Until then, this writer
produces a real PDF with licensed built-in fonts — Helvetica, not a typewriter face.
"""

from __future__ import annotations

import re
from pathlib import Path

# 200mm x 233mm at 72 pt/inch
PAGE_W = 200.0 / 25.4 * 72.0
PAGE_H = 233.0 / 25.4 * 72.0
MARGIN_L = 18.0 / 25.4 * 72.0
MARGIN_R = 14.0 / 25.4 * 72.0
MARGIN_T = 15.0 / 25.4 * 72.0
MARGIN_B = 17.0 / 25.4 * 72.0

INK = (0.090, 0.090, 0.090)
RED = (0.788, 0.165, 0.133)
GRAY = (0.400, 0.400, 0.400)
PAPER = (0.988, 0.984, 0.969)
HAIR = (0.788, 0.776, 0.749)


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap(text: str, width: int = 62) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= width:
            cur = cur + " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


class _Page:
    def __init__(self, paper: bool) -> None:
        self.ops: list[str] = []
        if paper:
            r, g, b = PAPER
            self.ops.append(
                f"{r:.3f} {g:.3f} {b:.3f} rg 0 0 {PAGE_W:.2f} {PAGE_H:.2f} re f"
            )
        self.y = PAGE_H - MARGIN_T

    def _rgb(self, rgb: tuple[float, float, float]) -> str:
        return f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg"

    def rule(self) -> None:
        y = self.y
        self.ops.append(
            f"{RED[0]:.3f} {RED[1]:.3f} {RED[2]:.3f} RG 0.6 w "
            f"{MARGIN_L:.2f} {y:.2f} m {PAGE_W - MARGIN_R:.2f} {y:.2f} l S"
        )
        self.y -= 10

    def text(self, s: str, *, size: float = 10.5, bold: bool = False, color=INK, leading: float = 14.5) -> None:
        font = "F2" if bold else "F1"
        x = MARGIN_L
        for line in _wrap(s, 62 if size <= 11 else 42):
            if self.y < MARGIN_B + 20:
                return
            self.ops.append("BT")
            self.ops.append(f"/{font} {size:.1f} Tf")
            self.ops.append(self._rgb(color))
            self.ops.append(f"1 0 0 1 {x:.2f} {self.y:.2f} Tm")
            self.ops.append(f"({_esc(line)}) Tj")
            self.ops.append("ET")
            self.y -= leading

    def screen(self, lines: list[str]) -> None:
        body = lines[:24] or [""]
        box_h = 14 + 11 * len(body) + 10
        if self.y - box_h < MARGIN_B + 16:
            return
        x0, x1 = MARGIN_L, PAGE_W - MARGIN_R
        y1 = self.y
        y0 = self.y - box_h
        self.ops.append(
            f"{HAIR[0]:.3f} {HAIR[1]:.3f} {HAIR[2]:.3f} RG 0.6 w "
            f"{x0:.2f} {y0:.2f} {x1 - x0:.2f} {box_h:.2f} re S"
        )
        self.ops.append(
            f"{RED[0]:.3f} {RED[1]:.3f} {RED[2]:.3f} rg "
            f"{x0:.2f} {y1 - 10:.2f} {x1 - x0:.2f} 10 re f"
        )
        self.y -= 12
        for line in body:
            self.text(line[:90], size=8, color=INK, leading=11)
        self.y = y0 - 8

    def gap(self, n: float = 8) -> None:
        self.y -= n


def markdown_to_pages(md: str, *, paper: bool) -> list[_Page]:
    pages: list[_Page] = []
    page = _Page(paper)
    pages.append(page)
    in_fence = False
    fence: list[str] = []
    for raw in md.splitlines():
        if page.y < MARGIN_B + 48:
            page = _Page(paper)
            pages.append(page)
        line = raw.rstrip()
        if line.startswith("```"):
            if in_fence:
                page.screen(fence)
                fence = []
                in_fence = False
            else:
                in_fence = True
            continue
        if in_fence:
            fence.append(line)
            continue
        if line.startswith("# "):
            page.gap(6)
            page.text(line[2:], size=20, bold=True, leading=24)
            page.rule()
        elif line.startswith("## "):
            page.gap(10)
            page.text(line[3:], size=13, bold=True, leading=18)
            page.rule()
        elif line.startswith("### "):
            page.gap(6)
            page.text(line[4:], size=11.5, bold=True, leading=16)
        elif line.startswith("> "):
            page.text(line[2:], size=9.5, color=GRAY, leading=13)
        elif line.startswith("!["):
            m = re.match(r"!\[([^\]]*)\]", line)
            if m and m.group(1):
                page.text(m.group(1), size=9, color=GRAY, leading=12)
        elif line.startswith("- ") or re_ol(line):
            body = re_ol_body(line)
            page.text(body, size=10.5, leading=14.5)
        elif line.startswith("---") or line.strip() == "":
            page.gap(6)
        elif line.startswith("|"):
            continue
        else:
            stripped = line.replace("**", "").replace("`", "")
            color = RED if line.startswith("**") else INK
            page.text(stripped, size=10.5, color=color, leading=14.5)
    if in_fence:
        page.screen(fence)
    return pages


def re_ol(line: str) -> bool:
    if len(line) < 3:
        return False
    i = 0
    while i < len(line) and line[i].isdigit():
        i += 1
    return i > 0 and line[i:i + 2] == ". "


def re_ol_body(line: str) -> str:
    if line.startswith("- "):
        return "- " + line[2:]
    return line


def _pdf_bytes(pages: list[_Page]) -> bytes:
    objects: list[bytes | None] = [None]  # 1-based
    n_pages = len(pages)
    # We'll assign: catalog=1, pages=2, font1=3, font2=4, then pairs of page+content
    font1 = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    font2 = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"

    content_ids = []
    page_ids = []
    payload: list[bytes] = []
    # We'll build in order after we know ids.
    # Layout: 1 catalog, 2 pages, 3 F1, 4 F2, then for i in pages: page_obj, content_obj
    next_id = 5
    for p in pages:
        page_ids.append(next_id)
        content_ids.append(next_id + 1)
        next_id += 2

    kids = " ".join(f"{i} 0 R" for i in page_ids)
    catalog = f"<< /Type /Catalog /Pages 2 0 R >>".encode()
    pages_obj = (
        f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} /MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] >>"
    ).encode()

    objs: dict[int, bytes] = {
        1: catalog,
        2: pages_obj,
        3: font1,
        4: font2,
    }
    for page, pid, cid in zip(pages, page_ids, content_ids):
        stream = ("\n".join(page.ops) + "\n").encode("latin-1", errors="replace")
        objs[cid] = f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream"
        objs[pid] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >>"
        ).encode()

    max_id = max(objs)
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {0: 0}
    for i in range(1, max_id + 1):
        offsets[i] = len(out)
        out.extend(f"{i} 0 obj\n".encode())
        out.extend(objs[i])
        if not objs[i].startswith(b"<< /Length"):
            out.extend(b"\n")
        out.extend(b"endobj\n")
    xref_pos = len(out)
    out.extend(f"xref\n0 {max_id + 1}\n".encode())
    out.extend(b"0000000000 65535 f \n")
    for i in range(1, max_id + 1):
        out.extend(f"{offsets[i]:010d} 00000 n \n".encode())
    out.extend(
        f"trailer << /Size {max_id + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    )
    return bytes(out)


def write_pdfs(build_dir: Path, product_map: dict, md: str) -> dict[str, Path]:
    name = product_map["product"]["name"]
    out = build_dir / "output"
    out.mkdir(parents=True, exist_ok=True)
    screen = out / f"{name}-users-guide-screen.pdf"
    printp = out / f"{name}-users-guide-print.pdf"
    screen.write_bytes(_pdf_bytes(markdown_to_pages(md, paper=True)))
    printp.write_bytes(_pdf_bytes(markdown_to_pages(md, paper=False)))
    try:
        import weasyprint  # type: ignore  # noqa: F401

        html_path = out / f"{name}-users-guide.html"
        if html_path.exists():
            from weasyprint import HTML

            HTML(filename=str(html_path)).write_pdf(screen)
            HTML(filename=str(html_path)).write_pdf(printp)
    except Exception:
        pass
    return {"screen": screen, "print": printp}

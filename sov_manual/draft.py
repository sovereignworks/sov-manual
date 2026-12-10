"""Draft the reader Markdown. Same teaching as the PDF; no fake page furniture."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path


def _forbidden(text: str) -> None:
    for word in ("obviously", "simply", "just click", "easy", "trivial"):
        if word in text.lower():
            raise ValueError(f"prohibited filler: {word!r}")


def _typed(prog: str, command: str, transcripts: dict | None) -> str:
    rec = ((transcripts or {}).get("by_subcommand") or {}).get(command) or {}
    args = rec.get("observed_argv") or [command]
    return f"{prog} {' '.join(args)}"


def _result_pane(prog: str, command: str, transcripts: dict | None) -> list[str]:
    rec = ((transcripts or {}).get("by_subcommand") or {}).get(command)
    if rec and (rec.get("stdout") or "").strip():
        body = rec["stdout"].rstrip("\n")
        screen = rec.get("screen") or f"screens/{rec.get('id') or 'cmd-' + command}.svg"
        typed = _typed(prog, command, transcripts)
        return [
            "**You should now see:**",
            "",
            f"![{typed}]({screen})",
            "",
            "```",
            body,
            "```",
            "",
            f"*Terminal after `{typed}`. Captured from the pinned build.*",
            "",
        ]
    return [
        "**You should now see:** the command finishes and returns you to the prompt.",
        "",
        "> This edition did not capture a terminal transcript. The result is not shown, because it was not observed.",
        "",
    ]


def _lede(name: str, surface: str, promise: str) -> str:
    p = (promise or "").strip().rstrip(".")
    if not p:
        return f"{name} is a {surface} program you run from a terminal."
    if name.lower() in p.lower():
        return p + "."
    return f"{name} — {p}."


def draft_markdown(product_map: dict, board: dict, pin: dict, transcripts: dict | None = None) -> str:
    name = product_map["product"]["name"]
    surface = product_map["product"]["primary_surface"]
    reader = product_map["primary_reader"]
    promise = product_map["product"].get("promise") or ""
    sha = pin["short_sha"]
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    scripts = product_map["product"].get("entry_points") or [name]
    prog = scripts[0]
    subcmds = product_map["product"].get("subcommands") or []
    stale = {c["token"] for c in product_map.get("conflicts") or []}

    lines: list[str] = []
    lines += [
        f"# {name} User's Guide",
        "",
        f"*{name} · documented revision `{sha}` · {date}*",
        "",
        "---",
        "",
        "## Edition",
        "",
        f"- Product: **{name}**",
        f"- Source revision: `{pin['sha']}`",
        f"- Manual edition: 1.0",
        f"- Platform: the machine that built this book",
        f"- Status: **verified-draft**",
        "",
        "## Contents",
        "",
        "1. Welcome",
        "2. How to use this manual",
        "3. Meet the product",
        "4. Your first success",
        "5. Cookbook",
        "6. How it works",
        "7. Care and recovery",
        "8. Glossary",
        "",
        "## Welcome",
        "",
        _lede(name, surface, promise),
        f"This book is for {reader[0].lower() + reader[1:] if reader else 'a new reader.'}",
        "",
        "You will:",
        "",
        f"- understand what {name} is for within a couple of minutes;",
        "- complete one meaningful task;",
        "- know where to look when you come back later.",
        "",
        "## How to use this manual",
        "",
        "| If you are… | Start here |",
        "| --- | --- |",
        "| New to the product | Welcome, then Your first success |",
        "| Coming back for a task | Cookbook |",
        "| Installing, updating, or removing | Care and recovery |",
        "",
        "Red in the PDF, and **bold** here, marks an action you take. Gray notes are optional.",
        "You can skip them and still finish the task.",
        "",
        "## Meet the product",
        "",
        f"The program you type is `{prog}`. You run it in a terminal.",
        "",
        "### What you need",
        "",
        "A working Python environment if you install from source, and this repository at the",
        f"revision printed on the edition page (`{sha}`).",
        "",
        "### Installation",
        "",
        "1. Open a terminal in the project directory.",
        "2. Run `pip install .`",
        f"3. Confirm the command exists by running `{prog} --help`.",
        "",
        "**If installation fails:** stay with the revision on the edition page. Do not switch",
        "branches to “make it work.”",
        "",
        "## Your first success",
        "",
        "This chapter ends when you have run a real command and seen its result.",
        "",
        "### Before you begin",
        "",
        f"`{prog}` must be on your PATH from the install step.",
        "",
    ]

    prefer = ("health", "version", "start")
    first = next((s for s in prefer if s in subcmds and s not in stale), None)
    if first is None:
        first = next((s for s in subcmds if s not in stale), None)
    if first:
        typed = _typed(prog, first, transcripts)
        lines += [
            "### Steps",
            "",
            "1. **Open** a terminal.",
            f"2. **Type** `{typed}`.",
            "3. **Press** Return.",
            "",
        ]
        lines += _result_pane(prog, first, transcripts)
    else:
        lines += [
            "### Steps",
            "",
            "1. **Open** a terminal.",
            f"2. **Type** `{prog} --help`.",
            "3. **Press** Return.",
            "",
            "**You should now see:** a help listing. You know the names of the commands this guide will use.",
            "",
        ]

    lines += [
        "## Cookbook",
        "",
        "Each task below is one job. Finish it, then stop if that was all you needed.",
        "",
    ]
    for spread in board["spreads"]:
        if spread["kind"] != "cookbook":
            continue
        cmd = spread.get("command")
        if not cmd or cmd in stale:
            continue
        typed = _typed(prog, cmd, transcripts)
        lines += [
            f"### {spread['title']}",
            "",
            f"**Type** `{typed}` to {spread['title'][0].lower() + spread['title'][1:]}.",
            "",
            "1. **Open** a terminal.",
            f"2. **Type** `{typed}`.",
            "3. **Press** Return.",
            "",
        ]
        lines += _result_pane(prog, cmd, transcripts)
        lines += [
            "> Optional: add flags only after the command succeeds without them.",
            "",
        ]

    lines += [
        "## How it works",
        "",
        f"{name} is a program you run. It does not keep a hidden account on someone else's computer",
        "unless a later chapter (backed by evidence) says so. Your work is whatever this program",
        "writes where you asked it to write — usually the terminal, or a file in the directory you were in.",
        "",
        "**In practice:** if you can see the result in the terminal, that is the result. If a command",
        "creates a file, the cookbook step names that file.",
        "",
        "## Care and recovery",
        "",
        "### Stop",
        "",
        "Close the terminal, or finish the command and return to the prompt. There is no always-on service in this slice.",
        "",
        "### Update",
        "",
        "Install the revision you intend to document. This book is valid for the SHA on the edition page, not “latest.”",
        "",
        "### Remove",
        "",
        f"1. Run `pip uninstall {name}` if you installed with pip.",
        f"2. Confirm `{prog}` is no longer found.",
        "",
        "**Warning:** uninstall removes the program, not files you created while using it.",
        "",
        "## Glossary",
        "",
        f"- **{name}** — the product this book describes.",
        f"- **`{prog}`** — the command you type.",
        "- **Revision** — the exact git commit this book was built from.",
        "- **Verified-draft** — automated checks passed; a first-time human has not yet used this book as a test.",
        "",
        "## Index",
        "",
        f"- care, *see* Care and recovery",
        f"- commands, *see* Cookbook",
        f"- first success, *see* Your first success",
        f"- install, *see* Meet the product",
        f"- `{prog}`",
        "",
    ]
    text = "\n".join(lines)
    _forbidden(text)
    for token in stale:
        # The word may appear in "do not run serve" — allow in evidence, not as instruction
        if f"{prog} {token}" in text and f"Do not" not in text:
            # cookbook must not instruct the stale token
            if f"`{prog} {token}`" in text.split("## Care")[0]:
                raise ValueError(f"stale command leaked into prose: {token}")
    return text


def write_markdown(build_dir: Path, product_map: dict, text: str) -> Path:
    out = build_dir / "output"
    out.mkdir(parents=True, exist_ok=True)
    name = product_map["product"]["name"]
    path = out / f"{name}-users-guide.md"
    path.write_text(text, encoding="utf-8")
    src = build_dir / "source" / "chapters"
    src.mkdir(parents=True, exist_ok=True)
    (src / "users-guide.md").write_text(text, encoding="utf-8")
    return path

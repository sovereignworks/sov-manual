# sov-manual — MANUAL

**What it is.** A SOV-\* package that writes a Galaxy-style user's guide from a pinned git
repository: a Markdown book and print-ready PDFs. Completion is derived from artifacts.
An agent saying the job is done is not success.

| | |
|---|---|
| **Install (this fleet)** | `pip install "C:/Users/markc/Projects/sov-manual"` or the wheel in `dist/`. RAN: a clean venv in `%TEMP%` (checkout absent) installed `sov_manual-0.0.1.dev1+no.git.metadata.g5ea22529c-py3-none-any.whl`. `[server]` `[mcp]` `[dev]` `[render]` `[all]` are extras. Base install pulls nothing. |
| **Alive check** | `sov-manual health --json` → `{"ok": true, "service": "sov-manual", "version": "0.0.1.dev1+no.git.metadata.g5ea22529c"}` |
| **Remote** | https://github.com/markcromwell/sov-manual |
| **HTTP** | `sov-manual serve` binds `127.0.0.1:18776`. Non-loopback refused without `SOV_MANUAL_TOKEN` |
| **Verified** | 2026-08-30, Python 3.14 on Windows. `python -m pytest -q` → `43 passed`. Clean-venv import leaked no fastapi/mcp. |
| **MCP** | `sov-manual mcp` (stdio; needs `[mcp]`) |
| **Not built** | Docker isolation (refuses; does not silently become a venv), GUI screenshot capture, sov-agent drafting dispatch, human status above `verified-draft` |

README vs MANUAL. README = why. This file = how. Commands below were run on this host.

---

# PART 1 — USING IT

## §1 Agent quick card

```
sov-manual health --json
sov-manual inspect REPOSITORY --output BUILD --json
sov-manual build REPOSITORY --output BUILD --json
sov-manual build REPOSITORY --execute off --output BUILD --json
sov-manual exercise REPOSITORY --output BUILD --json
sov-manual verify BUILD --json
sov-manual rules index --json
sov-manual rules get 13.5 --json
sov-manual evidence BUILD pin --json
sov-manual lint BUILD --json
```

`build` installs the product in a disposable venv (default `--execute venv`), runs the commands the book will teach, then writes Markdown and PDFs. Observed terminal output is copied into the book as a transcript; the book does not invent a screenshot. The host lints the prose (`galaxy-lint`); filler titles like `Use inspect` fail `completed`. Writer agents look up rules and evidence through the Port — they do not get the product tree dumped into a prompt. `completed` is true only when those exist, hashes match, required validators passed, and (when execute is on) procedure-replay and observed-transcripts passed. `--execute off` skips runtime and leaves those validators UNKNOWN. `--execute docker` refuses rather than pretending a venv is a container.

Dirty trees refuse (`dirty_worktree`, exit 20) unless `source.dirty_worktree` in a JSON config is `"record"`.

A README command that the parser does not implement is recorded as a conflict and is **not** taught.

## §2 Surfaces

Library: `LocalManualPort`. HTTP: `HttpManualPort` over urllib. MCP: tools wrapping the same port.
`tests/test_surfaces_agree.py` is the proof they do not diverge.

## §3 When it goes wrong

| Symptom | Meaning |
|---|---|
| exit 20, `dirty_worktree` | commit or stash; the book will not guess |
| exit 20, `not_a_repository` | pass a git checkout |
| exit 30, `sandbox_unavailable` / `sandbox_not_implemented` | you asked for docker; install it or use `--execute venv` |
| `completed: false` | a required PDF or Markdown is missing, procedure-replay failed, an invented screenshot was used, or galaxy-lint failed |
| bind refused | you passed a non-loopback host without `SOV_MANUAL_TOKEN` |

---

# PART 2 — HOW IT WORKS

Pin → inspect → storyboard → disposable-venv exercise → draft (with observed terminal transcripts) → Galaxy lint → replay taught commands → HTML + PDF → derive manifest.
`--execute off` skips exercise; procedure-replay and observed-transcripts stay UNKNOWN and do not block `completed`. An invented screenshot always fails. The template draft is a fill-in-the-blank; an agentic writer (optional; not dispatched in this slice) uses `rules` / `evidence` / `chapter` / `lint` on the same Port.

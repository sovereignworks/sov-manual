# SOV-MANUAL — model brief (base d6761ed7)

**Time / scope:** ~90 min reading at d6761ed7; round-1 claims review applied 2026-10-04. `uv sync --frozen --all-packages --extra dev --extra plane --extra compose --extra deliver --extra server --extra schedule` OK; `pytest packages/sov-manual/tests --collect-only -q` → 45 tests.

## Components

| Layer | Modules |
|-------|---------|
| Surfaces | `cli.py`, `local.py`, `server.py`, `mcp_server.py`, `webapi/client.py` |
| Orchestration | `engine.py` (inspect/plan/build/exercise/verify/render) |
| Target repo | `pin.py`, `inspect.py`, `storyboard.py`, `exercise.py`, `replay.py` |
| Book | `draft.py`, `html.py`, `pdf.py`, `transcripts.py`, `chapters.py` |
| Quality | `lint.py`, `package.py` (manifest), `evidence.py`, `rules.py` |
| Shared | `port.py`, `errors.py`, `skew.py`, `verdict.py` (mostly tests) |

**Rung:** 8 with `sov-ops`, `sov-console`, `sov-works`, `sov-works-site`; `sov-qual` is rung 9. Runtime deps: none (stdlib + subprocess git/pip on target). Host also runs target entry point in disposable venv and optional WeasyPrint in `write_pdfs`. Dev: `sov-log`. Extras: server/mcp/render/all.

**Surfaces:** CLI/library/HTTP share full `ManualPort` (incl. `plan`, `render`, `skew`, `config`). MCP omits `plan`/`render`/`skew` and cannot pass `config` on inspect/build/exercise.

## Invariants (accurate)

- `completed` derived in `write_manifest` (`package.py:195-211`); `verify` only checks artifact hashes + stored `completed` (`package.py:255-284`), not validator re-run.
- `require_core_replay` from `verification.require_core_task_replay` or default `execute_product != off` (`exercise.py:77-81`). When false, procedure-replay UNKNOWN or failed rows do not block; observed-transcript failed still blocks.
- Dirty refusal only when `dirty_worktree == "fail"` (`pin.py:51`); other policies continue.
- `--ref` is rev-parse only; inspect/exercise use working tree (`pin.py:38-46`, `engine.py:79-80`). Default build dir `<repo>/manual-build` (`engine.py:33-39`) can dirty next build.
- Stale README conflicts only if `implemented` non-empty and filters pass (`inspect.py:159-162`); empty discovery → `questions.md` all-clear (`inspect.py:220-224`).
- `build()` overwrites `source/chapters/users-guide.md` (`draft.py:255-263`); `put_chapter` wiped on rebuild; `render` keeps custom chapter via `_composed_markdown`.
- Stdlib PDF may drop fenced boxes (`pdf.py:85-86`) and skip tables (`pdf.py:151-152`); both PDFs required for `completed`.
- `write_pdfs`: stdlib first, WeasyPrint overwrite when import works, exceptions swallowed (`pdf.py:236-255`).

## Critical paths (steps)

**A Build → completed** — `engine.build` (`engine.py:73-125`); `_validator_ok`; CLI exit 60 (`cli.py:207-212`).

**B Honest commands** — conditional stale conflicts; draft skips stale cookbook spreads.

**C Pin / source honesty** — porcelain + `fail` policy; SHA recorded ≠ tree exercised.

**D Replay** — `bool(taught)` fails empty list but template always teaches `--help` (`draft.py:130`).

**E Verify** — hash-only integrity check.

## WTF (severity after review)

**High (story 86c74c76):** ref≠tree exercised; in-repo `manual-build`; `build` overwrites chapter; stdlib PDF truncation + required PDFs; empty discovery all-clear `questions.md`.

**High:** verify trusts stored validators; verified-draft before lint/replay; regex empty discovery + completed; HTTP token presence-only bind.

**Medium:** WeasyPrint silent overwrite; MANUAL 43 vs 45 tests.

**Low:** replay empty taught edge; dead `if False` in `_artifact`; Verdict unused; classify defaults `cli`.

**Disputed (review finding 5 “wire WeasyPrint”):** already implemented at `pdf.py:244-254`; real issue is silent failure/truncation.

## Counts

- **LOC:** 3226 non-blank lines across 26 non-empty `sov_manual/**/*.py` modules.
- **Tests:** 14 files, 45 `def test_` functions (collect-only).

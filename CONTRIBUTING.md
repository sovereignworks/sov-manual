# Contributing to sov-manual

## Build and test

```
pip install -e .
pip install pytest
pytest tests/ -q
```

Base install only. **No siblings, no extras.** That is not a shortcut -- it is the test.

## The one rule that will fail your PR if you miss it

> **`tests/` must pass with every sibling package uninstalled.**

This package is `dependencies = []` and independently useful. If your change makes the suite need
`sov_jobs`, `sov_agent` or any other family package to go green, the change is wrong even if the
tests pass on your machine, because yours has them installed.

⚠ And do not reach for `pytest.importorskip("sov_...")` to get around it. A skipped test renders
GREEN, so that converts "I could not check" into "it passed" -- the exact collapse this family
forbids everywhere else.

## What a reviewer checks

| | |
|---|---|
| `dependencies = []` | HTTP and MCP are extras. `import sov_manual` must not pull a web framework. |
| one port, three surfaces | `ManualPort` in `sov_manual/port.py` is the ABC. A new verb goes on the port first, never on a single surface. CLI, HTTP and MCP are facades over it and cannot answer the same question differently. |
| ports, not imports | No sibling import. Peers are called over HTTP, optionally, failing loud when configured-but-unreachable. |
| PASS / FAIL / UNKNOWN | `bool` is forbidden for a verdict. UNKNOWN is never collapsed. |
| refuse, don't fake | An unimplemented verb raises with a `code`. It never returns a plausible empty value -- `[]` is indistinguishable from a real empty result. |
| OS-agnostic | pathlib. No drive letters, no `/tmp`, no `/home/...`. CI runs Linux **and** Windows. |
| MCP is intentions | A new port verb needs an MCP decision. "Not exposed, because ..." is a decision; silence is not. |

The machine-readable version is `standards/package-contract.json` in the `sov-plan` repository, and
`standards/interface_check.py` checks most of it without running anything.

## Commits

Say what changed and **why it was wrong before**. A commit that a reader can act on six months
later beats a tidy subject line. Where a decision was measured, put the number in the message.

## Where the design lives

Family plan, standards and decisions: the `sov-plan` repository. Do not add SOV-\* charter
documents here -- point at that one instead.

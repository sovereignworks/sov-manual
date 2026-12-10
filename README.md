# sov-manual

A SOV-\* package that turns a pinned source repository into a user's guide in
the spirit of Apple's 1984–1991 customer manuals: calm, paced, easy to follow.

It produces **two objects with the same teaching**:

- a print-ready PDF (Galaxy page grammar: short measure, red as action, one
  task per spread)
- a standard Markdown book you can read on GitHub

The Markdown is a reader edition, not compositor scrap. Neither object is a
decorated README.

This is not the charter. Family rules live in
[sov-plan](https://github.com/markcromwell/sov-plan). How to run this package
is in `MANUAL.md`.

## Install

```text
pip install .
```

Base install pulls nothing. Extras: `[server]`, `[mcp]`, `[render]`, `[dev]`, `[all]`.

## Usage

```text
sov-manual health --json
sov-manual inspect REPOSITORY --output BUILD --json
sov-manual build REPOSITORY --output BUILD --json
sov-manual verify BUILD --json
```

`build` exercises the product in a disposable venv by default. Pass
`--execute` with the value off to skip runtime. The docker execute mode
refuses rather than pretending a venv is a container.

**Not this package:** API dumps, contributor guides, Apple facsimile page
furniture, invented screenshots, or a claim that an agent saying "done" means
the book is complete. Completion is derived from artifacts and validators.

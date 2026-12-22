---
name: indesign-inbook
description: Format chapters that already sit inside an InDesign book (raw, usually Word-converted, no .docx) to match the book's finished chapters or an author-finished sample - styles, tables, baked-in figure captions, figure sizing and page fill, unit pages, verification, chapter/range export as indd/idml/pdf. Works for any book through a per-book config file.
---

# In-book chapter formatting (any book)

Read first: `reference/layout-quality.md`, `reference/indesign-gotchas.md`, and the book's own style spec if one exists.
Run from the toolkit root. `python3` on macOS, `python` on Windows. InDesign must be running.

## Rules
- Never modify an original. Copy it to `output/<job>/book_work.indd`; the scripts refuse any `work` path outside `output/` or `work/`.
- Never close documents you did not open (close by exact path with `indesign-chapter/scripts/close_doc.jsx`).
- Never change author text silently; log every edit and list queries for the author.
- Follow the gates in CLAUDE.md unless the user has approved running straight through.

## Setup (once per book)
1. Copy `scripts/config.example.json` to `work/<job>/config.json`. Set `work`, `reference`, `outDir`, `chapters`, then the
   book's style names, fonts, patterns, table and figure settings.
2. Write the book's style spec from `reference/style-spec-template.md` (save it as `reference/books/<book>.md`).
3. `python3 $S/inbook.py <config> dump ...` on the finished chapters to read the real values; do not guess them.

## Flow
`S=.claude/skills/indesign-inbook/scripts`, `C=work/<job>/config.json`

| Step | Command | Check |
|---|---|---|
| 1 Learn the target | `inbook.py $C dump reference 1 14 work/<job>/SAMPLE` | fill the style spec |
| 2 Compare (if we already have a version) | `dump work ... OURS` then `compare SAMPLE OURS` | list differences, record them |
| 3 Format text and tables | `format N dry`, review classes, then `format N apply` | `verify body=PASS tables=PASS` |
| 4 Figures: extract + OCR | `figures N N+1 ...` | previews in `outDir/figs/chN/preview` |
| 5 Review every crop | `layout-reviewer` agents, prompt in `reference/review-prompts.md`; corrections go in `overrides.json` | none left |
| 6 Add pages, then size figures | `paginate add 50`, `fit <firstChapter>` | no `FAILED` lines |
| 7 Trim and check | `paginate trim`, `check <firstChapter>` | overset false, no caption split |
| 8 Verify text | `verify <originalCopy.indd>` | PASS / PASS |
| 9 Visual review | `pages <first> <last>` + `layout-reviewer` agents in parallel | verdict ship; repeat 6-9 |
| 10 Deliver | `extract <chapter> <outBase>` (indd, idml, pdf) | spot-check the exported file |
| 11 Learn | add to gotchas / layout-quality / book spec | tell the user what was added |

`verify` allows "Chapter N:" prefix removal and "Fig N.N" relabelling. Other deliberate edits go in the config key
`verifyIgnore` (regex list) and in the change log.

## Not covered by scripts yet
- **Unit/part pages**: copy how the book does them (own text frame, or put the block in a 1-cell shaded table on a
  `NEXT_ODD_PAGE` blank lead paragraph). Master pages: openers and blank pages `[None]`, body pages the chapter master.
- **Master assignment, single-chapter file split, missing images**: see `reference/indesign-gotchas.md`.

## Test status
Verified end to end on a book: the method and the book-specific originals of these scripts (Biological Control, 2026-11).
Of the generic versions here, only `format` (dry and apply) and `verify` have been run in InDesign. Treat the first use of
`figures`, `fit`, `paginate`, `check`, `dump`, `pages` and `extract` as a test: try one chapter on a copy first, and record fixes.

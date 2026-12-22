---
name: indesign-chapter
description: Replace or add a chapter in an existing InDesign book from an author's Word file, in the book's exact house style (styles, figures, tables, running heads, pagination). Use when the user gives a .docx chapter and an .indd book.
---

# InDesign chapter replacement

Principle: **scripts do the work; Claude decides only where scripts flag doubt**, and every decision is written
to `work/chNN/decisions.json` so the run is repeatable. Recurring decisions get promoted into `classify.py` rules.
Read `reference/learnings.md` before starting. InDesign (CS6 or later) must be running on this computer.
Run every command from the toolkit root; use `python` (Windows) or `python3` (macOS).

## The flow (2 commands, 2 gates)
```
S=.claude/skills/indesign-chapter/scripts
python $S/pipeline.py prepare "input/<book>.indd" "input/<chapter>.docx" <N>   # -> work/chNN/review.md
#   GATE 1  style-reviewer agent reads review.md -> proposes decisions.json entries + author queries.
#           Show the user, apply what they approve, re-run prepare.
python $S/pipeline.py build "input/<book>.indd" <N> --fresh                    # build + checks + pages + PDF
#   RESULT: PASS (every word matches Word, other chapters untouched, chapter ends before next opener,
#            running heads right, no hidden text, no missing links)
#   RESULT: FAIL / STOPPED -> build-debugger agent with the output. Anything outside chapter N is serious.
#   GATE 2  layout-reviewer agent reads work/chNN/sheet*.png -> proposes decisions.json fixes;
#           user approves, apply, re-run prepare + build (max 3 rounds); editor approves output/Chapter N review.pdf.
```
Several chapters in one book: run `build` without `--fresh` for the 2nd, 3rd ... chapter (builds on the _v2 copy).
**New book:** run the `book-profiler` agent first; it drafts `style-rules.md` for that book and lists style
names classify.py / build_chapter.jsx expect that the book lacks. Agree the mapping with the user before building.
`reference/style-rules.md` currently describes "Basics of Mutation Breeding" (the book the toolkit was built on).

## Outputs
- `output/<book>_v2.indd` (original never written), images in `output/Links/chNN/`
- `output/Chapter N review.pdf`, `work/chNN/review.md` (queries for the author), `build-report.json`
- page images `work/chNN/pages/` (PNG on InDesign CC+, JPEG on CS6) and contact sheets `work/chNN/sheet*.png`

## Scripts
pipeline.py (the two commands), jsx.py (runs any .jsx in InDesign on macOS or Windows), parse_docx.py,
classify.py (rules + decisions), build_chapter.jsx (insert + pagination + table auto-fit), check_book.jsx +
compare_book.py (whole-book checks), export_pages.jsx, contact_sheet.py, export_pdf.jsx,
open_working_copy.jsx / close_doc.jsx / revert_doc.jsx (safe document handling), profile_book.jsx,
inspect_paras.jsx / inspect_figure.jsx / find_tables.jsx (learning a new book's format).

## After every run
Append new gotchas to `reference/learnings.md`; update style-rules.md if the book's format taught something new.

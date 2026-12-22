---
name: indesign-word-book
description: Build NEW InDesign chapters/units (.indd + .idml + .pdf) from an author's Word (.docx) book, in the house style of any finished InDesign file (e.g. our Biological Control Chapters 15-20) - styles and running-head master imported from it, unit page + blank + recto opener, Word tables/figures/lists/equations, page-filling figure sizing, word-for-word verification. Use when the user gives a Word manuscript and wants it typeset like an existing book, with no InDesign file for the new book yet.
---

# Word manuscript -> new InDesign chapters in an existing house style

Principle: **scripts do the work, Claude decides only where a script flags doubt** (QUERY lines, FAIL, reviewer findings).
Every typographic change is logged; text is verified word for word. Read before a run:
`reference/workflow.md` (decisions, new-book setup, editor feedback loop, lessons), `../indesign-inbook/reference/indesign-gotchas.md`,
`../indesign-inbook/reference/layout-quality.md`, and the book file `../indesign-inbook/reference/books/<book>.md` if it exists.
Run from the toolkit root. `python3` on macOS, `python` on Windows. InDesign must be running.

## Inputs
- the Word book/chapters (`.docx`, only read - never copied over or edited);
- a **style source**: a finished `.indd` whose look the user wants (for example
  `output/ch15-20/final/BIOLOGICAL CONTROL OF PESTS AND WEEDS 20x26 - Chapters 15-20.indd`). It is only read: styles via
  `importStyles`, the running-head master via `loadMasters`.

## Flow
`S=.claude/skills/indesign-word-book/scripts`

| Step | Command | Check / gate |
|---|---|---|
| 1 Set up a job | `python3 $S/wordbook.py init <job> <book.docx> <styleSource.indd>` | prints the units found; edit `work/<job>/config.json` (`book`, `replaceHeaderText`, anything that differs from `config.example.json`) |
| 2 Units | `wordbook.py units work/<job>/config.json` | every unit has a number, title and block range; if not, set `patterns.unitBannerTable` / `unitHeading` / `tocTitle` or `titles` |
| 3 Dry run | `wordbook.py prep <cfg> N` | class counts; every `QUERY` line resolved (caption counts, missing images, title). **GATE 1:** tell the user what you found |
| 4 Build | `wordbook.py build <cfg> N` | `RESULT: PASS` = built, verify PASS (word for word incl. table cells), preflight clean (fonts, overset, links) |
| 5 Look | `word-book-reviewer` agents (or the book's own reviewer) on `<outBase>_pages/` (page 1 is `p.jpg`), split 1-14 / 15-end, in parallel | **GATE 2:** report defects + planned fixes, wait for go-ahead |
| 6 Fix | change the **config** (or a generic rule in the scripts), rebuild | never hand-edit the .indd |
| 7 Deliver | `.idml` / `.indd` / `.pdf` in `outDir`, change log + author queries `.md` | back up an approved version before rebuilding over it |
| 8 Learn | general lessons -> `../indesign-inbook/reference/`, book rules -> the book's own folder (`.claude/skills/<book>-book/`) | tell the user what was added |

## What the build does
- New document at `page.*`; imports styles and the running-head master from the style source, replaces its book title.
- Optional unit page (banner + contents box from Word tables), blank verso, recto opener with `BANNER | N` and title; even page count.
- Body: headings (number + tab, hanging indent), bullets, Word numbering rebuilt, review groups / questions / options, references
  (optional number removal and A-Z sort), equations, run-in bold terms, chemical formulas (`text.chemFormulas`), fallback glyph font.
- Figures: full column width, caption label `captions.figureLabel`, white-margin trim, placed after first mention; page-fill passes
  (move later / small shrink / table squeeze / tighten spacing). Lossless PDF.
- Tables: table + cell styles from `table.*` (header fill, zebra, repeat header), overset cells fixed, tall wide tables on a rotated page.
- Checks: word-for-word verify, preflight (fonts, overset text and cells, links).

## Scripts
`wordbook.py` (init/units/prep/build/verify), `build_chapter.jsx`, `preflight.jsx`, `combine_units.jsx`, `dump_book.jsx`
(read-only dump to compare an editor's file with ours), `config.example.json`.

## Options added for "Textbook on Aquaculture" (all off by default; see that book's work/aqua/config.json)
- `unitList`: chapters as explicit Word block ranges (+ `part`, `exclude`) when only a CONTENTS list identifies them.
- `headings.infer` (+ `mergeLabelHeadings`): heading levels inferred from Word heading styles / bold lines; "1. Term" / "A. Term"
  under a higher heading become list items, run in with their paragraph ("A. Term: text", colon logged); decimal-only chapters
  get their top decimal level as Subhead-1. `lists.nested`: levels 1-3, continuation lines, `twoColumnMaxChars` pairs.
- `styles.bodyFirst` (no indent after headings), `styles.caption` (caption look from the source), `captions.allBold`,
  `captions.noBreakUrls`, `headings.h2Style` (creates Subhead-2), `opener.numberLine` ("Chapter {n}"), `opener.keepFirstHeadSpace`.
- `partPage` (copies the sample's part-page frame, label + title replaced, fitted), `fontMap`, `figures.naturalSize`,
  `figures.crops` (screenshot -> cropped parts side by side + caption; `title`/`source`/`erase`/`split`+`titles`, auto "Fig. N."), unit `figTitles` (title line -> caption), `figures.partGap`, `text.smartQuotes`,
  `text.skipParaPattern`, `pageFill.lastPageAnyParity`.
- `figures.asTableDir` (pictures of tables typed out as `<dir>/<image>.json`: caption, headerRows, rows with span/b/i/sup, notes
  as last row, widths, upright, italic cols), `pageFill.lastPageBackPages` (pages before the last one the rescue may tighten), `pageFill.passes` (default 2). `figures.titleKeep` (figure title line kept with its figure).
- `clean_fonts_idml.py`: a font-clean copy of a style source whose fonts are not installed (see indesign-gotchas.md).

## Not covered yet (add a config option + script rule, then list here)
Learning-objectives box, "Box N.N" tables, key-term lists, rotated figures, figures wider than the column,
EMF/WMF images, footnotes. Word text boxes are read as paragraph text (check `txbxContent` first). Fill measurement and
balancing are tuned for single-column pages.

## Test status
Used on "Textbook on Aquaculture" (2026-11-28/29): 67 chapters from one compiled Word file, style learned from the editor's
Chapter 1 sample; all verify PASS, preflight clean; Chapter 1 compared page by page with the editor's (reviewer: ship).
Used on "Principles of Plant Physiology" (2026-11-28): Units 1-12 and 14-17 built, verify PASS and preflight clean (Unit 1 rebuild
not visually reviewed). Combined file checked page by page. Not yet tried on a second book, on Windows or on CS6.
Generic defaults were separated from that book's settings afterwards (its resolved config is unchanged); `dump_book.jsx` is the
copy used for that book. Treat the first build of a new book as a test.

## Combining units into one file
`python3 .claude/skills/indesign-chapter/scripts/jsx.py .claude/skills/indesign-word-book/scripts/combine_units.jsx "<output/.../Combined name>" unit1.indd unit2.indd ...`
-> one .indd + .idml + .pdf in the given order, continuous page numbers; checks every unit's main story arrived intact and nothing is overset.

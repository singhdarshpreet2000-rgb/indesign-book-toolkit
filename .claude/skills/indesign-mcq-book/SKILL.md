---
name: indesign-mcq-book
description: Build a whole bilingual (English/Hindi) MCQ book in InDesign from one typeset model chapter (.indd) plus Word chapters, in the model chapter's exact house style and with supplied fonts. Use when the user gives a typeset chapter-1 .indd and the remaining chapters as .docx (e.g. data_folder_hindi).
---

# InDesign MCQ book (model chapter + Word chapters -> one .indd)

Principle (same as `indesign-chapter`): **scripts do the work, every text change is logged, verification is
word-for-word.** Claude only decides where a script stops with an error or a check FAILs.
Scripts: `.claude/skills/indesign-chapter/scripts/mcq/` (they reuse `../jsx.py`, `../export_pages.jsx`,
`../contact_sheet.py`, `../export_pdf.jsx`). InDesign (CS6 or later) must be running on this computer.

## One command (from the toolkit root; `python` on Windows, `python3` on macOS)
```
copy examples/mcq-book-hindi/mcq-book.json to ./mcq-book.json   # once per book: paths, chapter range, titles
python .claude/skills/indesign-chapter/scripts/mcq/build_book.py mcq-book.json [--setup]
```
`--setup` rebuilds the base from the model chapter (needed after changing the model or `ch1_running_head`).
Takes ~15-25 min for 20 chapters. Ends with `RESULT: PASS` or `RESULT: FAIL` / `STOPPED:`. Writes (names from
the config; Hindi example shown):
- `output/hindibook/First Year Vet MCQs - Hindi.indd` (+ `Document fonts/` = the supplied TTFs) and `.pdf`
- `work/hindi/changes.md` – every change to the Word text, grouped by kind (send to the editor)
- `work/hindi/verify.txt` – text, glyph and layout checks (all must PASS)
- `work/hindi/chNN.json|.expected.txt|.build.txt` – parsed chapter, expected text, build stats

When it stops: `parse_mcq.py` ERROR -> `mcq-rule-writer` agent; any other STOPPED/FAIL -> `build-debugger` agent.
Then visually review some spreads (GATE): export pages with `../export_pages.jsx` + `../contact_sheet.py` and hand
the sheets to the `layout-reviewer` agent.

**New MCQ book?** `parse_mcq.py` knows the "First Year Vet MCQs" Word patterns listed below. A different book will
likely stop with `ERROR` on unknown paragraphs: that is by design (never guess). Check that the model chapter uses
the same style names (`Indent`, `Indent-1`, `Chapter head`, `Chapter no`, `Subhead-1`, `Table`, `A-Master`); if
not, explain the gap to the user before building. The glyph fallbacks in `setup_base.jsx` / `check_glyphs.py`
were chosen for Nirmala UI; other fonts may need other fallbacks.
**Fonts on Windows/CS6:** install the supplied TTFs in Windows (right-click > Install) - Windows 7 has no
Nirmala UI and CS6 may not load the `Document fonts` folder. Bodoni MT usually comes with Microsoft Office.

## What the pipeline does
1. **Base (once):** copy `chap-1.indd` (never opened in place), open (it converts from an older InDesign),
   save as `output/hindibook/_ch1-base.indd`, run `setup_base.jsx`:
   - GREP styles route characters the supplied Nirmala UI files lack (→, Greek, ⁺, ★) to Times New Roman /
     Segoe UI Symbol (both already used by Chapter 1). Formatting only.
   - A-Master right-hand running head (config `ch1_running_head`, e.g. "General Veterinary Anatomy") -> text variable "Chapter Title"
     (paragraph style `Chapter head`, first on page) so each chapter shows its own title.
   - Chapter 1 text is checked identical to the original after every build.
2. **Fonts:** the supplied TTFs sit in `Document fonts/` next to the .indd -> InDesign CC uses them for this
   document only (verified on InDesign 2026). On CS6 install them in the OS instead.
3. **Parse** (`parse_mcq.py`): Word paragraphs classified by text pattern (Word styles are not used by authors):
   `Chapter N`, title, authors (superscripts), affiliations, `Corresponding author:`, `Topic:`, `Q12.`,
   `Assertion (A):` / `Reason (R):` / `अभिकथन (A):` / `कारण (R):`, `(A)`..`(D)`, `1.` items,
   `List-I — List-II` / `P. … — 1. …` match lists, `ANSWER KEY`, 10x10 key tables, `★ High-confusion …`.
   Validates numbering 1..N, four options per question, key covers every question (key cells corrected
   from grid position, logged). Unknown paragraph -> exit with ERROR (fix rule, never guess).
4. **Prep** (`prep_mcq.py`): ops for InDesign + `chNN.expected.txt` (exact text InDesign must contain).
5. **Build** (`build_mcq.jsx`, per chapter): blank verso if needed -> optional section title page (copy of
   Chapter 1 page 1) + blank verso -> opener page (master None, Chapter 1 decorations) -> opener paragraphs,
   section boxes, answer-key box/tables **cloned from Chapter 1** -> text in `Indent` -> pages added ->
   layout passes: options/items paired two per line when both fit (A/C end <= 198 pt, B/D <= 216 pt),
   wrapping options -> `Indent-1`, A/R options always `Indent-1`, wide match lists -> tabs 42/240/258,
   section boxes fitted to text -> trim.
6. **Verify:** `export_text.jsx` + `verify_mcq.py` (Ch1 == original; ChN == expected), `check_glyphs.py`,
   `check_layout.jsx` (no overset, openers on right-hand pages without running head, fonts present).

## House format (learned from chap-1.indd)
Page 540x738 pt, facing, one column 396 pt. Styles: `Indent` (Nirmala UI 10/14, li 24 fi -24, tabs 42/204/222),
`Indent-1` (li 42 fi -42, tabs 24/42/198/216), `Chapter no` box "CHAPTER - N" (1x1 table, Grey 15%),
`Chapter head` (Bodoni MT Bold 22, all caps), `Author head` (TNR Bold 11, superscript numbers, `*` after the
corresponding author), `Author add` (TNR Italic 9, superscript numbers, forced line breaks, last line
"*Corresponding author: e-mail" with the label Bold Italic), section boxes `Subhead-1` (Calibri Bold 12 in a
1x1 Grey 15% table), answer key: "ANSWER KEY / उत्तर कुंजी" box + 10x10 tables (`Table`, Cell Style 1) +
"★ High-confusion questions (for teacher reference):" lines (TNR, label bold). Question number bold, text regular;
A/R labels bold. Section title pages (Chapter 1 page 1 style) before the first chapter of each subject.

## Decisions taken for the Hindi book (user, 2026-11-08)
- One InDesign file for the whole book; Chapter 1 kept as typeset.
- Fonts exactly as Chapter 1, with Nirmala UI from the supplied TTFs; missing symbols -> Chapter 1's own fonts.
- Bodoni MT (chapter titles, running head) is not on this Mac and is a licensed Monotype font: not downloaded.
  The document keeps "Bodoni MT" in its styles; install the font (or open on the typesetter's machine) before the
  final PDF. Until then InDesign substitutes it.
- Text changes allowed but every one is listed in `changes.md`.
- Sections: Veterinary Anatomy (Ch 1-8), Veterinary Physiology (Ch 9-12), Livestock Production Management (Ch 13-21).

## Gotchas (see also indesign-chapter/reference/learnings.md)
- `page.pageItems[i]` returns generic `PageItem`: use `pageItems.everyItem().getElements()` before type checks.
- InDesign's *typographer's quotes* converts `'`/`"` when scripts set `contents` -> turned off during the build;
  quotes are converted in `parse_mcq.py` instead so the change is logged and verified.
- Measuring (`horizontalOffset`, `lines`) fails on overset text: re-flow (add pages) and retry (`relX`, `nLines`).
- Closing a large half-modified document crashed InDesign once: build_book.py copies the base file on disk instead.
- Hanging indents on match rows broke tab alignment: wrapped match rows stay at Chapter 1's default indent.
- Enum is `StartParagraph.NEXT_FRAME`; character styles must be found via `allCharacterStyles`.
- ExtendScript chokes on `\uXXXX` escapes inside regex literals sent through osascript: use split/join.

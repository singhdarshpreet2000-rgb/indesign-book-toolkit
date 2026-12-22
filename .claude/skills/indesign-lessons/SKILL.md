---
name: indesign-lessons
description: Format lessons that already sit inside an existing InDesign book (no Word files) in the house style of hand-formatted Lesson 1 - styles, lists, captions, tables, figures, lesson page breaks. Use for books like "Green Manuring Technology 20x26" where all lessons are one threaded story.
---

# In-book lesson formatting

Read `reference/lesson1-house-style.md` (the full Lesson 1 spec) and `.claude/skills/indesign-chapter/reference/learnings.md` (Green Manuring sections) first. Run from the toolkit root.
Scripts live in `.claude/skills/indesign-chapter/scripts/`. Scripts first; decide only where a flag or check stops. Stop and
explain at every gate (CLAUDE.md). Never open or modify the original .indd.

## Workflow
1. **Copy**: `cp "input/<book>.indd" output/<book>_v2.indd` (never touch the original).
2. **Open**: `open_working_copy.jsx` opens the copy in InDesign.
3. **Classify (dry run, read-only)**: `classify_lessons.jsx <from> <to>` -> save TSV as `work/gm/classification.tsv`.
   GATE 1: agent `lesson-formatter` reviews it; show proposals to the user, apply only after agreement (rule in the .jsx, log in `work/gm/decisions.json`).
4. **Format**: `format_lessons.jsx <from> <to>` (e.g. 2 25; try the smallest range first). Has a word-for-word check
   and saves only on PASS. Dump styles/runs afterwards and run agent `lesson-qa`.
4b. **Fix-ups** (each word-for-word verified): `fix_headings.jsx`, `fix_split_headings.jsx`; after pagination and unit pages:
   `fix_finish.jsx` (tables, heading keeps, Keywords) and `fix_finish2.jsx dry` -> review the list -> `fix_finish2.jsx apply`.
   Re-check that every opener is on an odd page after each pass. Full order: see the last Green Manuring section of learnings.md.
5. **Paginate**: `paginate_lessons.jsx <stage>` with stages `breaks` -> `pages` -> `masters` -> `trim`. Run each as a separate
   call. `pages` can take >10 min or crash InDesign; do not retry in a loop.
5b. **Final fix-ups**: `fix_table_headers.jsx` (heading keeps; never touches headerRowCount) and, if table heading rows were lost,
   `restore_table_headers.jsx <original.indd> -1 yes` (test first with `0 no`).
5c. **Verify against the original**: `verify_against_original.jsx <original.indd> <final copy>` -> RESULT: PASS (story, per lesson,
   every table cell, banner texts; 4 fewer inline anchors = the unit banners moved to own pages is expected).
6. **GATE 2**: export page images and give them to agent `layout-reviewer` (keep images out of the main conversation).
7. **Learn**: append new gotchas to `learnings.md` and tell the user.

## Gotchas
- NEVER set `Table.headerRowCount` (1 inserts an empty row, 0 crashed InDesign 2026); use `rows[0].rowType = RowTypes.HEADER_ROW`.
- Story word-for-word checks do not see table cells - verify tables separately against the original.
- Scripts act only on a document saved under `output/` (the user's own window may be open with the same book).
- After creating a .jsx with the Write tool, grep for non-ASCII and restore `\uXXXX` escapes.
- ExtendScript ternary chains gave wrong results: use if/else.
- `textStyleRanges` of a paragraph extend beyond the paragraph: clip to paragraph start/end using absolute story character indexes.
- Never edit runs by index while changing them: snapshot the runs first, then apply.
- Write literal U+2028, U+00A0, U+0016, U+FFFC in .jsx files as `\uXXXX` escapes, never as raw characters.
- A modal dialog in InDesign blocks scripting: tell the user to close it; do not retry in a loop.
- An InDesign crash can leave a truncated output copy: recopy from the original and start again.
- `clearOverrides(OverrideType.PARAGRAPH_ONLY)` keeps bold/italic runs.
- Do not copy Lesson 1's own leftovers (10 pt list numbers, "o" bullets in `Indent`).

## Decisions already taken (Green Manuring)
Tables follow Lesson 2's Table 1; captions use `Caption`; "o"/"•" after a numbered item -> `Indent-1` `\to\t`, otherwise `Indent` `o\t` ("•" -> "o" Courier New 10); Subhead-2 right after Subhead-1 -> space before 0; figures centred; forced line breaks -> paragraph returns;
blank paragraphs deleted except one NEXT_ODD_PAGE blank before each 'Lesson Plan N'; Subhead styles keep-with-next. Details in learnings.md.

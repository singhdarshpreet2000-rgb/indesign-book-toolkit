---
name: pe-book
description: Book-specific rules for "Handbook of Agricultural Engineering for Basic & Practicals" (B.Tech Ag Engg practical handbook, one Word file, 23 chapters / ~200 "Practical N.M" sections) - builds chapters with the generic indesign-word-book skill in the house style of the publisher's hand-typeset Chapter 1 (first 46 pages of their .indd; 504x720 pt; publisher's style sheet ONLY, strict mode). Use for any chapter of this book.
---

# Handbook of Agricultural Engineering - book skill

Builds on `../indesign-word-book/SKILL.md` (read it and its `reference/workflow.md` first). Only book facts live here;
general lessons go to `../indesign-inbook/reference/`.

- Word file: `practal eng book/Hndbook of Practicals and Basic for B.Tech Ag Engg.docx` (only read).
- Publisher sample: `practal eng book/Handbook of Agricultural Engineering for Basic & Practicals 20x26.indd` (only read).
  ONLY pages 1-46 are the model (Ch 1, Practicals 1.1-1.10); pages 47-505 are unformatted Word import - ignore them.
  Work copy + IDML + page JPEGs + notes: `work/pe/editor/` (`sample.idml`, `sample_paras.json`, `visual_notes.md`).
- Job config: `work/pe/config.json`. Rules: `reference/house-rules.md`. Run history / decisions: `memory.md`.

## User decisions (2026-12-03)
- Use ONLY the publisher's style sheet (the sample's paragraph/cell styles); never create or redefine styles
  (`styles.strict` in the config). Local overrides on a paragraph are allowed where the editor used them.
- Test first: build Ch 1 Practicals 1.1-1.10, compare with the sample's 46 pages, fix gaps; then a ~100-page sample
  (Ch 1 complete + following chapters) for the user; the whole book only after the user's feedback.

## Plan
1. Learn the sample (done 2026-12-03): IDML styles/runs, figure sizes vs Word, page images (agent) -> house-rules.md.
2. Generic additions (indesign-word-book): `styles.strict`, `textRules`, text-box captions + picture groups
   (`figures.txbxCaptions`), Word equations (OMML) rendered as images, side-by-side caption row.
3. Build Ch 1 test unit (blocks of Practicals 1.1-1.10) -> dump/compare with the sample (styles per paragraph, figure
   sizes, page count, page images side by side) -> gap table in memory.md -> fix by rules -> rebuild until it matches.
4. 100-page sample: Ch 1 complete + Ch 2, 3 (+ 4 if needed), reviewed (word-book-reviewer with house-rules.md),
   combined .indd/.idml/.pdf in `output/pe/`. Hand to the user.
5. After feedback: all 23 chapters, figure/caption survey per chapter, full-book review, combine, queries list.

## Gates
GATE 1 after `prep` (class counts, QUERY lines); GATE 2 after `build` (reviewer agents on page JPEGs vs house-rules.md
and the sample pages). The user approved running straight through to the 100-page sample (2026-12-03).

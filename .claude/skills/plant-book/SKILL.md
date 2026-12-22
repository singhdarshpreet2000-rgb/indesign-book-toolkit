---
name: plant-book
description: Book-specific rules for "Plantation Crops: Production, Processing and Utilization" (Rifat Bhat; one Word file, 12 chapters + References) - builds chapters with the generic indesign-word-book skill in the house style of the publisher's hand-typeset Chapters 1-2 (504x720 pt, publisher's style sheet ONLY / strict, grey "CHAPTER - N" cell + Bodoni MT title with species in Bold Italic, numbered Title Case subheads, black-header zebra tables, 7+ column tables on rotated pages). Use for any chapter of this book.
---

# Plantation Crops - book skill

Builds on `../indesign-word-book/SKILL.md`. This folder holds only what is specific to this book; general lessons go to
`../indesign-inbook/reference/`.

- Word file: `plantation book/Plantation Book-Rifat Bhat.docx` (read only).
- Style source + publisher sample (Ch 1-2 finished by hand, pp 1-37):
  `plantation book/Plantation Crops Production Processing and Utilization 20x26.indd` (read only).
  Work copy, IDML, page JPEGs, paragraph dump: `work/plant/editor/` (`PL_sample.indd`, `sample.idml`, `pages/`, `visual_notes.md`).
- Job config: `work/plant/config.json` (every rule below is already encoded there - do not re-derive).
- Rules: `reference/house-rules.md`. Run history, decisions, open queries: `memory.md`.

## Build
```
python3 .claude/skills/indesign-word-book/scripts/wordbook.py build work/plant/config.json N   # N = 1..12, 13 = References
```
Must print verify PASS + RESULT: PASS. Compare with the publisher (Ch 1-2 only):
`compare_idml.py` against `work/plant/editor/sample.idml`.
InDesign runs ONE script at a time: never build two chapters in parallel. Do not rebuild a chapter while a
reviewer agent reads its `_pages` folder (the build deletes the old JPEGs).

## Gates
GATE 2: `word-book-reviewer` agents given `reference/house-rules.md` (about 90 pages per agent, several agents in parallel).

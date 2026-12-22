---
name: aqua-book
description: Book-specific rules for "Textbook on Aquaculture: Principles, Production Technology and Practices" (one compiled Word file, 4 Parts / 69 chapters) - builds chapters with the generic indesign-word-book skill in the house style of the editor's hand-formatted Chapter 1 (540x738 pt, part page with black PART tab on a grey band, grey "CHAPTER N" band + Bodoni title with rule, TNR 10.5 body, Indent lists, natural-size centred figures with bold centred captions). Use for any chapter of this book.
---

# Textbook on Aquaculture - book skill

Builds on `../indesign-word-book/SKILL.md` (read it and its `reference/workflow.md` first). This folder holds only what is
specific to this book; general lessons go to `../indesign-inbook/reference/`.

- Word file: `textbook contents final (AutoRecovered).docx` (toolkit root; only read).
- Style source + editor sample: `TEXTBOOK  ON AQUACULTURE  PRINCIPLES PRODUCTION TECHNOLOGY AND PRACTICES 20x30.indd`
  (toolkit root; only read). Work copy, dumps (`ED_*`), IDML and page JPEGs: `work/aqua/editor/`.
- Job config: `work/aqua/config.json`.
- Rules: `reference/house-rules.md`. Where each chapter is in the Word file: `reference/manuscript-map.md`.
- Run history and decisions: `memory.md`.

## Before the first build (open decisions, see memory.md)
Fonts (Bodoni MT Bold, Cambria Bold), which Part II copy, missing / extra chapters, chapter numbering, table look,
mini-heading merge and two-column lists as rules. The build script still needs: part page, banded opener, `body left`
after headings, natural-size figures, Subhead-2 italic (see house-rules.md `[ ]` lines).

## Gates (CLAUDE.md)
GATE 1 after `prep`; GATE 2 after `build` with `word-book-reviewer` agents given `reference/house-rules.md`.
Build Chapter 1 first and compare it with the editor's file (`dump_book.jsx` both, diff) before any batch.

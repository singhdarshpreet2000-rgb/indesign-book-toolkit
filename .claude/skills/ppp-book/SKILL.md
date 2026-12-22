---
name: ppp-book
description: Book-specific rules for "Principles of Plant Physiology" (Dr Shailesh Kumar, 17 units from one Word file) - builds each unit with the generic indesign-word-book skill plus this book's editor-approved rules (Word-like zebra tables, page-fill by moving figures not shrinking them, unnumbered A-Z references, review group labels, unit page + blank + recto opener, even page count). Use for any unit of this book.
---

# Principles of Plant Physiology - book skill

Builds on `../indesign-word-book/SKILL.md` (read it first, plus its `reference/workflow.md`).
This file holds only what is specific to this book; general lessons still go to `../indesign-inbook/reference/`.

- Word file: `~/Downloads/Principles_of_Plant_Physiology.docx` (read in place; the copy in the toolkit root is a 0-byte placeholder).
- Job config: `work/ppp/config.json` (style source = Biological Control Chapters 15-20 .indd).
- Build one unit: `python3 .claude/skills/indesign-word-book/scripts/wordbook.py build work/ppp/config.json N`
- Outputs: `output/ppp/Unit NN - <title>.indd/.idml/.pdf` + change log / queries `.md`. Approved versions are kept in `output/ppp/vN_*/`.
- References: `reference/house-rules.md` (all rules for this book), `reference/editor-ch1-gaps.md` (what the editor changed in Unit 1
  and why), `../indesign-inbook/reference/books/principles-plant-physiology.md` (Word file facts).

## Gates (CLAUDE.md)
GATE 1 after `prep` (class counts, QUERY lines) - GATE 2 after `build` (layout-reviewer agents on the page JPEGs, compared with
`reference/house-rules.md`). Show findings + planned fixes, wait for go-ahead. When the editor sends back a corrected unit:
dump both with `work/ppp/editor/dump_book.jsx`, diff, add every new rule to `reference/house-rules.md` and the gap table.

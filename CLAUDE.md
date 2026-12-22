# InDesign Book Toolkit — instructions for Claude

This folder automates typesetting authors' Word (.docx) chapters into InDesign (.indd) books in the book's exact
house style. InDesign (CS6 or later) runs on this computer and is driven by scripts (macOS: AppleScript,
Windows: COM). Always run commands from this folder (the toolkit root): scripts write to `./work` and `./output`.
Use `python` on Windows, `python3` on macOS.

## Which skill / agent to use
| Situation | Use |
|---|---|
| First time on this computer | run `python check_setup.py` and fix every FAIL before anything else |
| One chapter into an existing book (replace or add) | skill `indesign-chapter` |
| Whole MCQ book from a typeset Chapter 1 + Word chapters | skill `indesign-mcq-book` |
| A book the toolkit has not seen before | agent `book-profiler` first, then the skill |
| GATE 1: after `pipeline.py prepare` | agent `style-reviewer` on `work/chNN` |
| GATE 2: after a build, visual check | agent `layout-reviewer` on the page sheets |
| Any `STOPPED:`, `ERROR`, `RESULT: FAIL` | agent `build-debugger` with the full output |
| `parse_mcq.py` ERROR on a Word chapter | agent `mcq-rule-writer` |
| Lessons already inside an InDesign book, to format like Lesson 1 | skill `indesign-lessons` |
| Raw chapters already inside an InDesign book, to match its finished chapters or an author's sample | skill `indesign-inbook` |
| A Word manuscript with no InDesign book yet, to typeset like an existing finished book (e.g. BC Ch 15-20) | skill `indesign-word-book` |
| GATE 2 for an `indesign-word-book` build | agent `word-book-reviewer` (or the book's own, e.g. `ppp-reviewer`) |
| Any work on "Principles of Plant Physiology" | skill `ppp-book` (its rules stay in that folder) |
| After `classify_lessons.jsx` (before formatting) | agent `lesson-formatter` on `work/gm/classification.tsv` |
| After `format_lessons.jsx`, QA of a styles/runs dump | agent `lesson-qa` |

Before any run, read the skill's SKILL.md **and** `.claude/skills/indesign-chapter/reference/learnings.md`.
For any book also read `.claude/skills/indesign-inbook/reference/indesign-gotchas.md` and `layout-quality.md`.
Agents only propose; you show the proposal to the user and apply it after they agree.

## How to work (mandatory)
1. **Scripts first, judgement only where flagged.** Run the pipeline scripts; never hand-edit InDesign files or
   patch scripts to get past one problem. Decide only where a script stops, a check FAILs, or review.md flags a
   doubt. Write each decision to `work/chNN/decisions.json` so the run is repeatable. When the same decision is
   needed twice, propose a rule in `classify.py` / `parse_mcq.py`.
2. **Stop at every gate and explain before changing anything.** After `prepare` (GATE 1), after `build`
   (GATE 2) and after any FAIL: tell the user in plain words what you found and the fix you plan, then wait for
   a go-ahead. Never loop through fixes on your own.
3. **Never write to originals.** Inputs live in `input/` and are never modified or opened in place; all work
   happens on copies in `output/`. Never call `doc.revert()`, never close InDesign documents the scripts did not open.
4. **Never change the author's text silently.** Every change is logged (review.md queries / changes.md) and
   verification is word-for-word. Spelling, facts and wording problems become queries, not edits.
5. **Keep page images out of the main conversation** – the layout-reviewer agent looks at them.
6. **Learn.** After each run, add general lessons to `indesign-inbook/reference/` (`indesign-gotchas.md`,
   `layout-quality.md`), book facts to `reference/books/<book>.md` (or `style-rules.md`), run history to
   `learnings.md`, and tell the user what you added.
7. **Compatibility.** Python code must run on Python 3.8 (Windows 7 limit). ExtendScript must run on InDesign CS6
   (ES3, no PNG export). Test changes on the smallest case first.

## Signals
- `pipeline.py build` / `build_book.py` print `RESULT: PASS` (exit 0) or `RESULT: FAIL` (exit 1); `STOPPED:` = a step failed.
- A script result starting with `ERROR line N:` came from ExtendScript inside InDesign.
- `ERROR cannot reach InDesign` / AppleEvent timeout: tell the user (InDesign closed, busy with a dialog, or
  permissions); do not retry in a loop.

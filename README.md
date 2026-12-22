# InDesign Book Toolkit

Typesets authors' Word chapters into InDesign books in the book's exact house style, with Claude (Sonnet) handling
the judgement calls and scripts doing the repeatable work. Two tools:

| Tool | Input | Output |
|---|---|---|
| **Chapter replacement** | an existing book `.indd` + one new chapter `.docx` | `<book>_v2.indd` with the chapter replaced, a review PDF, author queries |
| **MCQ book builder** | a typeset Chapter 1 `.indd` (the style model) + Chapters 2..N as `.docx` + fonts | one complete `.indd` + PDF, a list of every text change, a verification report |

Every run checks itself: every word in InDesign is compared with the Word file, other chapters must be untouched,
and nothing is hidden or missing. Your original files are never modified.

---

## 1. What you need

| | Recommended setup | If you stay on Windows 7 |
|---|---|---|
| Computer | Windows 10/11 (or a Mac) | Windows 7 SP1 |
| InDesign | CS6 or later, installed and running | CS6 |
| Python | 3.8 or newer from python.org | **3.8.10** (the last version that installs on Windows 7) |
| Claude Code | yes – runs the pipeline, reviews, fixes | **not available** (Claude Code needs Windows 10+) |

> **Windows 7:** the scripts work, but Claude cannot run on that PC. You can run the commands by hand
> (section 5), and do the review steps with Claude Code on a second computer (Windows 10/11 or Mac) that opens
> the same toolkit folder over a shared drive – the reviews only read `work/` files. Agents that need InDesign
> (`book-profiler`, the probes of `build-debugger`) only work on the PC with InDesign. Upgrading that PC to
> Windows 10 (CS6 runs on it) gives you the full toolkit.

## 2. Setup (once per computer)

1. Copy this whole folder somewhere simple, e.g. `C:\books\indesign-book-toolkit` (keep the hidden `.claude` folder).
2. Install Python from https://www.python.org/downloads/ – tick **"Add Python to PATH"**.
3. Open a Command Prompt in the folder and install the two packages:
   ```
   cd C:\books\indesign-book-toolkit
   python -m pip install -r requirements.txt
   ```
4. Fonts: install every font the book uses in Windows (right-click the .ttf > *Install*). For the Hindi MCQ
   book that is the supplied Nirmala UI files (Windows 7 does not have Nirmala UI), Times New Roman, Calibri,
   Segoe UI Symbol and Bodoni MT (comes with Microsoft Office).
5. Start InDesign, then run the check (add the font names you want verified):
   ```
   python check_setup.py "Nirmala UI" "Bodoni MT"
   ```
   Every line must say OK. If *InDesign reachable* fails and several InDesign versions are installed:
   `set INDESIGN_PROGID=InDesign.Application.CS6` and run again.
6. Claude Code (Windows 10/11 or Mac only): install from https://claude.com/claude-code (on Windows it also
   needs Git for Windows), sign in, then in this folder start it with Sonnet:
   ```
   claude --model sonnet
   ```
   Claude reads `CLAUDE.md` automatically and knows the skills and agents in `.claude/`.

## 3. Folder layout

```
indesign-book-toolkit/
  README.md            this guide
  CLAUDE.md            rules Claude follows in this folder (read it once – it is short)
  check_setup.py       environment check
  requirements.txt     Python packages (Pillow, fonttools)
  input/               put the original .indd / .docx / fonts here (never modified)
  work/                per-chapter working files: review.md, decisions.json, page images, reports
  output/              finished InDesign files and PDFs
  examples/            real results from the first two books (what good output looks like)
  .claude/
    skills/indesign-chapter/     chapter replacement: SKILL.md, scripts/, reference/
      reference/learnings.md     every lesson learned so far - read it, add to it
      reference/style-rules.md   house style of the book it was built on
      reference/qa-checklist.md  what a correct page looks like
      scripts/mcq/               MCQ book builder scripts
    skills/indesign-mcq-book/    MCQ book builder: SKILL.md
    agents/                      the five reviewers/helpers (below)
    settings.json                lets Claude run the toolkit scripts without asking each time
```

## 4. Using it with Claude (recommended)

Put the files in `input/`, start `claude --model sonnet` in the folder, and ask in plain words, e.g.:

- *"Replace chapter 12 of input/Plant Genetics.indd with input/Chapter 12.docx."*
- *"Build the MCQ book from input/hindi (chap-1.indd + Chapter 2..21.docx), fonts in input/hindi/fonts."*
- *"This is a new book we have not done before: input/Soil Science.indd. Profile it first."*

Claude follows the gates: it runs the scripts, **stops and explains** what it found at each gate, and changes
nothing until you say go. You stay in charge of every decision; Claude records each one so a re-run gives the
same result.

**The agents** (Claude calls them itself; you can also ask for one by name):

| Agent | When | What it does |
|---|---|---|
| `style-reviewer` | after *prepare* (GATE 1) | checks which InDesign style each Word paragraph got; proposes corrections and author queries |
| `layout-reviewer` | after *build* (GATE 2) | looks at the page images; proposes figure size / table font / style fixes |
| `build-debugger` | any FAIL / STOPPED / ERROR | finds the root cause (read-only), proposes the smallest fix |
| `book-profiler` | a new book | learns its styles and layout; drafts its style rules; lists what must be mapped |
| `mcq-rule-writer` | MCQ Word file not recognised | shows the odd paragraph; proposes a new rule or an author query |

## 5. Using it by hand (no Claude, e.g. on Windows 7)

Run from the toolkit folder (`python3` instead of `python` on a Mac).

**Chapter replacement**
```
python .claude\skills\indesign-chapter\scripts\pipeline.py prepare "input\Book.indd" "input\Chapter 9.docx" 9
   -> read work\ch09\review.md (style per paragraph + queries). Corrections go in work\ch09\decisions.json
      (format: examples\chapter-replacement-ch09\decisions.json); re-run prepare after editing it.
python .claude\skills\indesign-chapter\scripts\pipeline.py build "input\Book.indd" 9 --fresh
   -> RESULT: PASS / FAIL. Look at work\ch09\sheet*.png and output\Chapter 9 review.pdf.
```
More chapters of the same book: run `build` again for the next chapter **without** `--fresh`.

**MCQ book**
```
copy examples\mcq-book-hindi\mcq-book.json mcq-book.json      (then edit paths, chapters, titles)
python .claude\skills\indesign-chapter\scripts\mcq\build_book.py mcq-book.json --setup
   -> RESULT: PASS / FAIL; read work\<book>\verify.txt and send work\<book>\changes.md to the editor.
```
Settings in `mcq-book.json`: `model_indd` (typeset Chapter 1), `docx_dir` (holds `Chapter N.docx`), `first`/`last`
chapter numbers, `fonts` (copied next to the book), `glyph_fonts` (Regular + Bold, checked for missing
characters), `out_name`, `out_dir`, `work_dir`, `ch1_running_head` (Chapter 1's running-head text, turned into a
per-chapter variable), `part_titles` (section title pages before given chapters).

## 6. New books

- **Chapter replacement for a different book:** the rules in `reference/style-rules.md` describe *Basics of
  Mutation Breeding*. Ask Claude to run `book-profiler` first; agree the style mapping before building.
- **A different MCQ book:** the parser knows the *First Year Vet MCQs* Word layout. Other layouts will stop with
  a clear `ERROR` (on purpose – it never guesses); `mcq-rule-writer` proposes the new rule.

## 7. Keep it getting better

After each book, add what surprised you to `.claude/skills/indesign-chapter/reference/learnings.md` (Claude does
this when asked, and is told to in CLAUDE.md). Decisions that keep repeating should become rules in the scripts.
Keep a copy of the folder per release so you can go back.

## 8. Status and first run on Windows

- Built and proven on macOS with InDesign 2026 on two books: Chapter 9 of *Basics of Mutation Breeding*
  (replaced, 3019/3019 words verified, all whole-book checks PASS) and the 21-chapter Hindi MCQ book.
- The Windows/CS6 path (COM runner, JPEG page images, Python 3.8) was written for your setup but **has not been
  run on Windows yet**. First run: `check_setup.py`, then the Chapter 9 example on a copy of the book, and compare
  with `examples/chapter-replacement-ch09`. If something fails, give the output to Claude
  (`build-debugger`) and record the fix in learnings.md.

## 9. Troubleshooting

| Message | Meaning / fix |
|---|---|
| `ERROR cannot reach InDesign` | InDesign not running, a dialog is open in it, or wrong version: set `INDESIGN_PROGID` |
| `ERROR line N: ...` | an InDesign script failed at line N – give it to `build-debugger` |
| `STOPPED: parse_mcq.py stopped ...` | a Word paragraph the parser does not know – `mcq-rule-writer` |
| `RESULT: FAIL` + `FAIL` lines | a check failed; anything about another chapter is serious – do not deliver |
| Fonts shown pink in InDesign / glyph FAIL | install the missing font in the OS and rebuild |
| Book will not open | it was saved by a newer InDesign: ask for an IDML export from that version |
| InDesign crashed mid-build | restart InDesign and re-run the same command (`--fresh` / `--setup` starts clean) |

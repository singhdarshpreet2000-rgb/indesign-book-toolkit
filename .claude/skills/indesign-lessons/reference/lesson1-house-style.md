# Green Manuring Technology 20x26 — Lesson 1 house style (the model for Lessons 2-25)

Read from the file itself on 2026-11-24 (dump: `work/gm/lesson1_dump_v3.txt`, 88 paragraphs, pages 3-10).
All measurements in points. All text is colour **Black**. No character styles are used — bold/italic are local runs.
Lesson 1 is never modified; every script must prove that (signature check in `format_lessons.jsx`).

## 1. Page pattern
| Page | Content | Master |
|---|---|---|
| right (odd) | Unit banner (separate frame, not in the lesson story): "Unit-I" + unit subtitle | [None] |
| left (even) | blank | [None] |
| right (odd) | Lesson opener: `Lesson Plan N` + title + text | [None] (no running head, no folio) |
| following | lesson text | A-Master (running head = lesson title via `Running Header` variable reading `Chapter head`; folio) |

- Every lesson starts on a **right-hand page**. The paragraph before each `Lesson Plan N` is an empty `Body Text`
  paragraph carrying the page break (Lesson 1 shows `NEXT_PAGE`; the book uses `NEXT_ODD_PAGE` so the opener is always right-hand).
- The whole book is one threaded story (story id 8221 in this file); para 0 is an empty `Body Text` before `Lesson Plan 1`.

## 2. Paragraph styles (style definition -> what Lesson 1 shows)
| Element | Style | Font | Size/leading | Align | Indents | Space before/after |
|---|---|---|---|---|---|---|
| `Lesson Plan N` | Chapter no | Times New Roman Bold | 14 / auto | centre | 0 | 0 / 6 |
| Lesson title | Chapter head | **Bodoni MT Bold** | 20 / auto | centre | 0 | 0 / 24 |
| `Preamble`, `1. Introduction`, `References`, `N. Section` | Subhead-1 | TNR Bold | 12 / 14 | justified | left 30, first -30, tab 30 | 12 / 6 |
| `N.N Sub-section` | Subhead-2 | TNR Bold | 11 / 14 | justified | left 30, first -30 | **0 if directly after a Subhead-1**, else 12 / 6 |
| Normal paragraph | Body Text | TNR Regular | 11 / 14 | justified | 0 | 0 / 4 |
| Preamble paragraph (the one after "Preamble") | Body Text | TNR Regular **10** | 10 / 14 | justified | 0 | 0 / 4 |
| `Keywords:` line | Body Text | "Keywords:" TNR Bold 11, list Regular 11 | 11 / 14 | | | |
| Numbered list item | Indent | TNR 11 | 11 / 14 | justified | left 18, first -18 | 0 / 3 |
| First-level bullet | Indent | bullet "o" Courier New 10 | 11 / 14 | justified | left 18, first -18 | 0 / 3 |
| Sub-bullet under a numbered item | Indent-1 | tab + "o" Courier New 10 + tab | 11 / 14 | justified | left 36, first -36, tabs 18, 36 | 0 / 3 |
| Answer line (Q&A) | Indent | tab + "Answer:" TNR Bold Italic, answer Regular | | | left 18, first -18 | 0 / 3 |
| End-of-lesson page break | Body Text (empty) | | | | | start NEXT_(ODD_)PAGE |

Hyphenation is off in all styles. Styles in the file that Lesson 1 does not use: Body left, Indent-2, Indent 9.5, Table, Table copy, Normal.

## 3. How the text inside paragraphs is marked (runs)
- **Numbered items**: typed number + `.` + TAB (`1.\t`), not auto-numbering. The number is regular 11 pt (Lesson 1's 10 pt bold numbers are leftovers).
- **Lead-in terms**: `Term:` in bold, the rest regular: `1.\t` **`Aggregate Stabilization:`** `As microorganisms…`.
- **Sub-bullet lead-ins** (Indent-1) are *italic*: `\to\t` *`Site A (Degraded):`* `Intensively tilled…`.
- **Run-in headings** without a number (e.g. "Summative Short Questions", "Low C:N Ratios (<20:1, e.g., …):") stay `Body Text`, all bold;
  species names inside them are **bold italic**. Bullets that follow a run-in heading are first-level `Indent` "o" bullets.
- **Species / Latin names** italic (*Crotalaria juncea*, *Rhizobium*, *in situ*), bold italic inside bold text.
- **Key terms** inside a sentence may be bold (**net mineralization**, **20:1 to 25:1**).
- **Conclusion** paragraphs start with a bold lead-in (`Physical Regeneration:`) in `Body Text`.
- **Assessment questions**: `Indent`, number + question all bold; the answer is the next `Indent` paragraph (`\tAnswer:` bold italic).
- **References**: `Indent`, `N.\t` regular, **authors bold**, year/title/journal regular.
- Subhead-1 numbers are typed `N. Title` (space, sometimes `N. \t`) — the hanging indent + tab 30 aligns them.

## 4. Leftovers in Lesson 1 — do NOT copy
- Para 20: a list item ("3.\tCation Exchange Capacity…") styled Subhead-2 with a 10 pt number.
- Para 21: "2.3 Biological Properties…" is bold `Body Text` instead of Subhead-2.
- Para 41: "4.\tData Interpretation:" is bold `Body Text` instead of `Indent`.
- Indent numbers at 10 pt bold next to 11 pt terms; "o" bullets in `Indent` under run-in headings are correct (first-level), not leftovers.

## 5. What the raw lessons (2-25) look like and the mapping
| Raw | Becomes |
|---|---|
| everything `Body Text`, numbers 10 pt, blank paragraphs between blocks | styles above, blanks deleted |
| `Lesson Plan N` + blank + title | Chapter no + Chapter head |
| `Preamble<LF>text` (forced line break) | Subhead-1 "Preamble" + 10 pt Body Text |
| `N. Title` (no tab, no period at end) | Subhead-1 |
| `N.N Title` / `N.N. Title` | Subhead-2 |
| `N.\t…` | Indent |
| `o\t…` (Courier New) after a numbered item | Indent-1, leading tab added (`\to\t`) |
| `•\t…` (Symbol) or `o\t…` after a heading/run-in line | Indent, "•" replaced by "o" Courier New 10 |
| `Table N:` / `Figure N:` | Caption (bold 10 centred; table captions keep-with-next) |
| tables (U+0016), figures (U+FFFC) | Lesson 2 Table 1 look; figures centred |
| heading split over two paragraphs ("4.1. Leguminous Specimen " + "1: *Crotalaria*…", Lesson 2 only) | joined into one Subhead-2 (`fix_split_headings.jsx`) |

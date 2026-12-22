# House style: "Basics of Mutation Breeding" (23x36)

Learned from the existing InDesign book with `profile_book.jsx` + `inspect_paras.jsx`.
Page 468 x 666 pt, facing, margins top 96 / bottom 72 / inner 72 / outer 72, one column, text width ~324 pt.

| Content | InDesign paragraph style | Overrides / notes |
|---|---|---|
| Chapter number | `Chapter no` holding a 1x2 table: "Chapter" (Grey fill) + number (Black fill) | keep existing table, check number |
| Chapter title | `Chapter head` (Bodoni MT Bold 18, ALL CAPS) | |
| `N.N Heading` | `Subhead-1` (Calibri Bold 12, ALL CAPS) | first one after chapter head: space before 0 |
| `N.N.N Heading` | `Subhead-2` (Calibri Bold 12) | keep with next |
| First paragraph after any heading | `Body left` (no indent) | |
| Other paragraphs | `Body Text` (Times 11/14, first-line indent 24) | |
| Bullets | `Indent`, typed `•` + space + tab | |
| Lettered list (A., B.) | `Indent`, typed `A.` + tab | |
| Review questions | `Indent` + automatic numbered list, first indent -18 / left 18 | restart at 1 |
| Bold run-in mini heading | `Body left` + Bold | there is no Subhead-3 |
| Figure | inline image in its own `Table head` paragraph, centred, space before 6 / after 0 | width ~300-315 pt, max height ~260 pt |
| Figure caption (below) | `Table head`, all bold, left-justified, space before 6 / after 4 | "Figure 9.1 Text" (no colon) |
| Table caption (above) | `Table head`, bold, centred | "Table 9.1 Text" (chapter-number prefix) |
| Table | in `Body left` paragraph; width 323.25 pt; `Cell Style 1`; 0.75 pt black strokes; header row bold; cell text `Table` 9.5 pt | space before 4 / after -4 |
| Bold / italic in text | local font style (Bold, Italic, Bold Italic) — the book has no character styles in use | |

Typography fixes always applied: straight quotes -> curly, collapse double spaces, trim.
Content is never changed silently: renumbering (Table 1 -> Table 9.1) and every doubt goes into the query list.

Open question: figures currently show a thin frame border — confirm against an existing chapter before fixing.

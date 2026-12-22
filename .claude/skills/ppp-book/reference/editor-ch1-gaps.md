# Principles of Plant Physiology - editor's Chapter 1 vs ours (2026-11-28)

Editor's file: `1.indd` (toolkit root, saved 13:32; copy `work/ppp/editor/editor_ch1.indd`, md5 dfcc5454...).
Ours: `output/ppp/Unit 01 - Soil and Plant Water Relations.indd` (v2, Chapter 15 style). The editor worked ON our file
(same 27 pages / 224 paragraphs / styles). Dumps: `work/ppp/editor/{ED,OURS}_{doc,paras,tables,figs,pages,stories}.txt|tsv`
(`dump_book.jsx`, read-only).

## What the editor changed (= the rules we were missing)
| # | Where | Ours | Editor | Rule to learn |
|---|---|---|---|---|
| 1 | Fig 2 (p11-12) | heading 6.5 -> text para -> Fig 2 (jumped to p12, p11 81 %, p12 70 %) | heading 6.5 -> **Fig 2 -> caption -> text para** | a figure may go ABOVE the paragraph that introduces it, if it then fits on the page; the paragraph flows after it |
| 2 | Fig 5 (p19) | shrunk to **228 x 181** (48.6 %) right after heading 10.2 - text unreadable | **full size 356 x 283** (76 %), placed AFTER the intro + 7 bullets (end of 10.2) | never shrink a figure below a readable size; instead let text (heading + intro + bullets) fill the page and put the figure after that block |
| 3 | p10, p11, p18 | Body Text / bullet sa 4 / 2 | sa 0 on 5 paragraphs (77, 79, 81, 131, 138) | small local space-after cuts are allowed to pull 1-2 lines back and fill a page |
| 4 | Fig 3 caption | sa 8 | sa 0 | (consequence of fitting Fig 3 on p12) |
| 5 | Review groups "A. Short Answer Type", "B. Long Answer / Essay Type" | Subhead-2 (Calibri, sb12) - Word tagged them Heading2 | **`Indent` Bold TNR 11, "A.<TAB>", sb 0 sa 3** | in Review Questions, letter group labels are Indent Bold with a tab (Chapter 15 rule), even when Word calls them headings |
| 6 | References | "1.<TAB>Brady ..." numbered, Word order | **numbers removed, sorted A-Z**, `Indent` (hanging 18) | references: no numbers, alphabetical by first author |
| 7 | Master A, recto | black folio box 413-520 pt (runs 16 pt past the 504 pt trim) | box ends at 431.75 (text edge) | folio box must stay inside the trim; 2 empty master frames removed |
| 8 | Last page | unit ends p27 (recto) | text ends p26 (verso, 71 %); p27 left empty | unit must end so that the NEXT unit page falls on a recto: end on a verso, or add a blank verso |

Not changed by the editor (and fine): unit page, blank p2, opener p3, running heads, body/heading styles, tables, Figs 1, 3, 4, 6 sizes.

## Effect on page fill (main text frame, % of type area used)
| page | 10 | 11 | 12 | 13 | 16 | 17 | 18 | 21 | 22 | 24 | end |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ours | 89 | 81 | **70** | 97 | 99 | 87 | 99 | **66** | 83 | 89 | p27 |
| editor | 98 | 98 | 98 | 99 | 93 | 99 | 95 | 99 | 99 | 98 | p26 |
Editor: every body page >= 93 %, one page shorter, no figure below 76 % scale.

## New feedback from the user (not in the editor file)
1. Tables: Word-like styling - header row bold, **alternating body rows 15 % black**, as a real table style.
2. Blank space: try to bring at least a heading + 2 lines (that sit below a figure) back to the previous page; or move the
   figure above its heading/paragraph - compare both and pick the better page fill.
3. Figures must stay readable (do not shrink like Fig 5).
4. References without numbers, alphabetical.
5. Heading space may be adjusted if needed.
6. Unit page (recto) is always followed by a blank page; every unit starts on a recto; after a unit ends, a blank page if needed.

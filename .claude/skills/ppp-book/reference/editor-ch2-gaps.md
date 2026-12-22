# Principles of Plant Physiology - editor's Unit 2 (`2.indd`) vs ours (2026-11-28)

Editor's file: `2.indd` (toolkit root, 15:52; copy `work/ppp/editor/editor_ch2.indd`). Ours: `output/ppp/Unit 02 - Water Absorption
and Translocation.indd` (final, reviewer "ship"). The editor worked on our file: same 24 pages, 139 vs 141 main-story paragraphs.
Dumps: `work/ppp/editor/{ED2,OURS2}_*` (`dump_book.jsx`).

## What the editor changed
| # | Where | Ours | Editor | Rule to learn |
|---|---|---|---|---|
| 1 | Subhead-1 / Subhead-2 (all 30) | hanging indent li 30 / fi -30 | **li 18 / fi -18** | heading number + tab hang at 18 pt |
| 2 | Fig 3 | placed ABOVE its introducing paragraph (our "figure earlier") | **after** "Two broad strategies ... (Fig. 3)" | figure goes AFTER the paragraph that first mentions it; the editor undid our "figure earlier" move |
| 3 | Fig 5 | p15, after section 6.6 (2 pages after its first mention) | **p13, right after the section-6 intro that cites it** | home position = after the first-mention paragraph, even if that is early in the section |
| 4 | Fig 6 | after the 7.2 bullet list | **after the lead-in "Plant genomes ... (Fig. 6):"**, before the list; lead-in keep-with-next 2 -> 0 | a figure may sit between a lead-in (its mention) and the list |
| 5 | Fig 1 | after "In transverse section ... (Fig. 2)" | after the 2.3 list ("Storage ...") | Fig 1 & 2 kept as a pair at page tops |
| 6 | Fig 4 | after "The dominant explanation ..." | after "The efficiency of the cohesion ..." (5.3), with 5.3 heading pulled up | figure after the paragraph that discusses it |
| 7 | Table 1 (5 columns) | in the text flow, p15-16, split | **taken out of the flow into its own frame on p15** (frame 331 x 552 pt = full type-area height, probably rotated landscape; to be confirmed in InDesign) | wide tables (5+ columns) get their own (landscape) page |
| 8 | Fig 6 frame | 360 x 274 | 360 x 261 | artwork cropped a little (bottom white / legend) |
| 9 | 2 body paragraphs | Body Text | Body left, first-line indent 18 | probably an experiment - watch in later units (not a rule yet) |
| 10 | Swatches | tint only inside the table style | new swatch **[Black] 15%** | use a named tint swatch for table rows |

Not changed: unit page, opener, running heads, masters, page count, body text, references, review questions, other tables.

## User feedback with this file
1. Tables: **header row black** (white bold text), body rows **alternating 15 % black** - as in `2.indd`.
2. "Figure quality is not good in Unit 2 onwards" - analysis below.
3. Work on Unit 5 onwards with all learnings.

## Figure quality analysis (2026-11-28)
- Source images are NOT worse than Unit 1: 1620-1950 px wide, 324-390 effective ppi at column width; sharpness scores equal to Unit 1.
- Causes we control:
  a) Word shows figures 468 pt wide; we fit them to the 360 pt column (77 %) -> dense diagrams in Units 2+ get 5-6 pt lettering.
  b) PDF export with "[High Quality Print]" JPEG-compresses images -> fuzzy edges on line art and small text.
  c) Some artworks have 11-17 % white margins (u02 Fig 1, Fig 6; u04 Fig 1; u05) that waste width.
- Fixes: trim white margins (copy, 1 % padding kept); allow landscape figures up to 380 pt (10 pt into each margin, centred);
  PDF with no downsampling and lossless ZIP compression; never shrink below 85 %; tell the editor to view at
  View > Display Performance > High Quality (Typical display shows low-resolution proxies).

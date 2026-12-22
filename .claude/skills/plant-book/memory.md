# Plantation Crops - run history and decisions

## 2026-12-04
- Studied publisher Ch 1-2 (IDML + page images); rules in reference/house-rules.md, encoded in work/plant/config.json.
- Word block map: chapter titles 93,169,545,1029,1311,1648,1862,2006,2241,2859,3028,3149; species lines
  170,1030,1312,1649,1863,2007,2242,3029,3150; References 4105-4211 (unit 13, noBanner, all REF in Indent).
- Ch 1: 11 pages (publisher 11), verify PASS, 0 bold/italic diffs vs publisher. Ch 2: verify PASS, 29 pages vs publisher 26.
- Fixes made for this book (generic, in indesign-word-book scripts): Word list heading numbering, title case, italic
  patterns, Word crop, Source-line styling, sub-marker nesting from Word indents, strict black/zebra tables,
  grey opener cell, species Bold Italic in title, rotated table frame 404 wide + Source rotates with it,
  keepLinesTogether cleared in rotated frames, empty rotated continuation page removed.
- Bodoni MT is not installed on the Mac: kept (publisher font), allowed in preflight; PDFs here show a substitute.
- Queries to collect: caption numbers without chapter number (Ch 6 "Table 13/14", Ch 9 "Table 6", Ch 12 "Table 1"),
  uncaptioned tables/pictures, "8.4" heading prefix.

## 2026-12-05
- Author caption variants now accepted (config patterns + CAPLBL): "Table.3.5.", "Figure: 3.4.", "Figure .3.5.", "Table 7.7..",
  unnumbered "Table:" (kept as is, author query). Ch 1-2 content unchanged by this.
- Author queries (21) in work/plant/author_queries.md (missing Fig 2.6/3.8, Table 5.3/7.3/11.7, duplicate Fig 6.4 / Table 8.1,
  uncaptioned tables 970, 974, 2198, 2491, 2944, Fig 11.2 caption vs labels, ...).
- Rotated Table 2.2: last row + Source went to a 2nd rotated page although ~50 pt free (stale composition; re-touching the
  anchor paragraph's keeps fits it). Forcing a one-page fit made InDesign hang in PDF export (100% CPU, 0-byte PDF);
  trial fix: table space-after 0 in the rotated frame. Build writes <out>_trace.txt and stops itself after 10 min.
- Deliverable is IDML only (user): config exportPdf false, pageImages false in builds; review JPEGs via
  work/plant/scripts/export_pages.jsx; batch builds with work/plant/build_all.sh <units...> (log work/plant/build_all.log).
- All 13 units verify PASS (2026-12-05). Rotated tables fit one page except Table 3.6 (long, 4 pages). Table 1.3 now one
  page (publisher used two) - user asked for one-page fit.
- Reviews (4 agents, all 310 pages) + Ch2 publisher diff analysis (work/plant/compare_ch2_analysis.md: 96 rows = 13
  publisher slips, 49 cosmetic, 34 rule gaps -> list nesting under short bullet labels, Indent vs Indent-1 by wrap,
  run-in bold only where publisher bolds, bold auto numbers when Word para mark bold, lead-in lines).
- Author text kept as supplied (queries): Ch3 species glued to para end, Ch12 "| Family:", Ch12 duplicate 12.2.1,
  references Harries/Xiao run order and merged IARC entry.

## 2026-12-05 final review round
- 4 GATE 2 reviewers (all 305 pages). Fixed by rule: header-cell letter-spacing, empty rotated page (Ch9), wrapped
  caps headings squeezed/stretched, bold title lines indented at random, all-italic heading, long roman markers,
  bullet label alone at page foot, picture grid split from its caption (Ch3 Fig 3.4).
- Rebuilt all 13 units: all PASS word for word. Book 305 pages (Ch3 44, Ch9 30), IDML only.
- Open: a heading fully italic in Word that holds a species name loses the species italic too (3.14.2 Leaf Rot).
  Weak pages accepted: Ch2 p9/p18/p27, Ch5 p3, Ch7 p10, Ch8 p13, Ch10 p16. Table 3.6 column widths (4 rotated pages).

# Textbook on Aquaculture - book memory

## Run history
- 2026-11-28 Onboarding. `wordbook.py init aqua` parsed the Word file (19,380 blocks, 205 images); `units` found nothing
  (no unit banners - chapters must come from the CONTENTS list). Editor's Chapter 1 copied to work/aqua/editor/, dumped
  (dump_book.jsx + IDML + page JPEGs), diffed word for word with Word blocks 103-366, page images described by an agent.
  Rules -> reference/house-rules.md; chapter locations -> reference/manuscript-map.md. Nothing built yet.

## Open decisions (asked 2026-11-28)
1. Fonts: Bodoni MT Bold substituted, Cambria Bold missing on this Mac - get font files or approve replacements.
2. Part II is in the Word file twice (copy A 887-4500, copy B 7739-13342, 98-100 % identical; B has extra Oyster,
   Pearl Oyster, IMTA chapters). Which copy is the master?
3. Part I Ch 2 missing; blocks 13343-17562 (hatchery management, "Chapter 49") are not in the CONTENTS; Part II banner title
   differs from the CONTENTS. Author queries.
4. Chapter numbering: continuous 1-69 across Parts (Ch 1 = "Chapter 1") or per Part?
5. Table style (262 Word tables, none in Ch 1).
6. Mini-heading merge ("A. Term" + paragraph -> "A. Term: text", adds a colon) and two-column short lists: adopt as rules?
7. Trim: file name says 20x30 but the page is 540x738 pt (19.05 x 26.03 cm).

## Decisions taken 2026-11-28 (user: "decide yourself and complete the book")
- Chapters numbered by CONTENTS position, continuous 1-69. Ch 2 and Ch 36 have no text in Word -> not built (queries).
- Part II from Word copy A (887-4500, cleaner styles; holds Oyster + Pearl Oyster inside "Methods"), except Ch 31 Seahorse from
  copy B (13238-13342, superset incl. the references after it). Copy B (7739-13342) otherwise not used (duplicate).
- Blocks 13343-17562 (hatchery management, induced breeding, "Chapter 49/57", not in CONTENTS) not typeset, except
  17086-17310 "Breeding and Seed Production of Crab" = Ch 35 (Mud Crabs). IMTA "23." (copy B) not in CONTENTS -> not typeset.
- Ch 56 starts 17576 ("Chapter 7: Live Feed..." label at 17563 dropped); Ch 57 starts 17654 - block 17653 is an AI-chat
  preamble ("Below is an elaborate, textbook-style treatment ...") left out and logged.
- Part titles from CONTENTS (Part I keeps the editor's "INTRODUCTION & GLOBAL OVERVIEW").
- Tables plain; fonts Bodoni 72 / TNR (see house-rules.md Fonts). Screenshot figures cropped (work/aqua/crops.json); FAO SOFIA
  page screenshots keep their own printed titles (no caption added) - author query: permission + resolution.
- All decisions are in work/aqua/config.json (unitList, crops, options).

## Run history 2026-11-28/29
- Ch 1 built and compared with the editor's sample (reviewer x2 -> ship). Fixes found by that comparison: Word character styles
  Strong/Emphasis were ignored by parse_docx (bold run-ins, labels, italics lost book-wide); inherited 18 pt tab stops broke
  two-column lists; caption punctuation; natural title break.
- All 67 chapters built (3 passes). Round-2 reviews found: white table text (sample's `Table copy` = Paper), letter-spaced
  forced-break lines, part title size, author's "13." heading typed as a bullet, ~250 missing sentence spaces, figure keep chains
  (pages 17-37 % full), lost pictures from a whole-block exclude (now `dropText`). All fixed by rules; rechecked.
- Combined book: output/aqua/Textbook on Aquaculture - Complete Book.indd/.idml, 726 pages, 67 openers on rectos, 4 part
  pages, fonts all installed, nothing overset. 16 mid-chapter pages < 85 % (2.3 %) accepted: tall figures in fixed order.
- InDesign got stuck 80+ min on a whole-book lossless PDF; force-quit is not allowed for Claude (user restarted it). Combine
  with --no-pdf; export the PDF separately only when asked.
- Open (minor): Ch 34 list levels follow the author's uneven Word levels; Ch 69 references are author junk (queried).

## Run 2026-11-29 (table pictures -> real tables)
- 2 agents sorted all 176 figures: 10 table pictures (Ch 3: FAO 1.1, 1.3; Ch 7: 4 FAO group tables; Ch 10: FAO Table 1; Ch 12: seed
  tables, 2 pictures = 1 table). 5 agents typed them (JSON), 1 proof agent compared every cell with the full-size pictures: 0 text
  differences. Ch 3, 7, 10, 12 rebuilt (verify PASS incl. the typed cells, preflight clean), reviewed twice (word-book-reviewer).
  Ch 3 now 14 pages (was 16), Ch 10 last-page tail pulled back (`pageFill.lastPageBackPages` 4). Source lines now move with their figures;
  `pageFill.passes` 3 (Ch 7 one page shorter, Source lines no longer stranded). Backups: output/aqua/v_before_image_tables/.
- Open: author queries (footnote texts of Ch 3 Table 1.1 / Ch 10 Table 1, Ch 7 finfish table cut off before "Total", factor-10
  slips in Ch 7 text). Ch 10 p8-9 (78/82 %) and Ch 7 p4-5 (75/70 %): tall pictures in fixed order, accepted.

## Run 2026-11-29 (figure titles -> captions below, book-wide)
- User: crop titles printed in pictures, caption below as in Ch 1, in all chapters. 5 survey agents (pixel-measured crop boxes,
  previews checked) + 4 caption agents + 2 GATE-2 reviewers. 32 crops (17 printed titles; Ch 34 title painted white; Ch 21 one
  picture -> Fig. 1 + Fig. 2; FAO SOURCE lines kept as text), 21 author title lines moved into captions, 123 captions for the
  remaining pictures (88 from headings/labels, 35 editor-written = queries). All in work/aqua/fig_decisions.json ->
  work/aqua/apply_fig_decisions.py -> config.json. Backups: output/aqua/v_before_figcaps/.
- Open: author approval of editor captions; Ch 13 species-name capitals; Ch 7 title years; watermarks (Ch 13 dreamstime,
  Ch 33 infovisual); Ch 23 empty table at the end (reviewer) - check.
- Full-book page review 2026-11-29 (every page, 14 reviewer runs): fixes by rule (see indesign-gotchas.md "Full-book page
  review"); all 67 chapters verify 0 diffs; whole-book word count (work/aqua/wordcount_check.py) shows only logged changes.
  Author-text problems (cut endings Ch 38/41/54, duplicates Ch 7/17/28/32/40, drafting notes, LaTeX Ch 44/50, source tags Ch 57,
  markdown Ch 58) are queries in CHANGES_and_QUERIES.md. Open layout (author structure): mixed list levels from Word (Ch 15, 17,
  27, 34), a few figure-jump pages (Ch 27 p16 79 %, Ch 42 p11 72 %, Ch 44 p10 ~62 %).

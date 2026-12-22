# Handbook of Agricultural Engineering - book memory

## Run history
- 2026-12-03 Onboarding. Word parsed (`wordbook.py init pe`): 9083 blocks, 303 images (DrawingML: 260 floating, 50 inline),
  139 tables, 181 OMML equations, 196 VML text boxes (= figure captions, glued into paragraphs). CONTENTS lists 23 chapters,
  202 practicals; body has 194 "Practical N.M" headings. Ch 1 = blocks 134-1103 (1.1 at 139, 1.11 at 1004, 2.1 at 1104).
- Sample .indd = 505 pages; only 1-46 finished (paragraphs 0-797 of story u1d6, ends with Practical 1.10). dump_book.jsx
  on all 505 pages crashed InDesign ("Connection is invalid") -> new `sample_export.jsx` (IDML + JPEGs only, < 1 min).
- parse_docx.py: added `txbx` (text-box text per block) and `anchored` per image (block text unchanged for all books).
- Equations (OMML, 157 in the book): rendered as pictures in MathType's default look (Times New Roman, italic variables,
  display fractions) by `eqrender.py` - user asked for MathType ("math type 4"), not installed here (licensed; Word not
  installed either). Run-together words from Word's equation editor ("Totalgraininput") split with the manuscript's own
  vocabulary; author typos kept ("efficienct", "Demage"); every split logged as a change (author to confirm).
- Fonts: Bodoni MT (Chapter head) NOT available on this Mac -> fontMap Bodoni MT -> Bodoni 72 for previews only (the
  one change to a publisher style; drop `fontMap` on the publisher's machine). Calibri, TNR, Symbol installed.

## Gap analysis round 1 (2026-12-03, compare_idml.py editor vs ours, Practicals 1.1-1.10)
- R1 build: PASS (15,595 words, 47 captions, 10 equations), 51 pages vs editor 46.
- Editor list styling (majority rule from 300+ matched items): items <= ~75 chars stay `Body Text` with marker + tab;
  longer items hang (`Indent`; typed a)/b) -> `Indent-1`). Word sub-levels flattened to level 1. Run-in label
  paragraphs stay `Body Text`. -> `lists.shortAsBody` 75.
- Editor sets runs of very short items two per line (17 pairs in Ch 1) -> `lists.twoColumnMaxChars` 30.
- Editor wraps small figures flush right (text wrap) exactly where Word floats them at the right -> `figures.wrap`
  (Word width x 1.1 <= 172 pt, Word left offset >= 150 pt). Editor used loose page items; we anchor them in the text.
- "Practical: 1.6" + title paragraph joined (`joinTitle`).
- Picture pairing: Word anchors can be out of visual order -> sort by Word left offset (1.6.1/1.6.2 fixed).

## Decision 2026-12-03: equations = LIVE TEXT (user: "I don't want equations to be pictures"; publisher uses MathType 4 on Windows)
- Editor's Ch 1: stacked-fraction equations were WMF pictures (1.wmf-4.wmf, created by InDesign's Word import, linked to a
  word/media folder on their D: drive, not editable); all other formulas typed as plain text ("(Output×100)/Input", "S × t").
- Ours: every Word equation (OMML) -> live formatted text (`equations.mode: text`, omml.to_runs): italic single-letter
  variables, real sub/superscripts, fractions linear "(a)/(b)", spaces around = + - × ∝. Editable in any InDesign; verify
  checks equation text word for word. Glyphs TNR lacks (∝) set LOCALLY in a fallback font (strict: no GREP style).
- `output/pe/Equations/Chapter NN equations.md`: every equation (Word block, as set, LaTeX) so the publisher can set a
  complex one in MathType 4 by retyping (MathType 4 may not take LaTeX paste - newer versions do).
- Picture mode (eqrender.py, MathType look, linked for relinking) stays available: `equations.render: true`.
- Fixes from GATE 2 round 2: frame stroke order (weight 0 BEFORE colour None), wrap anchored at the previous paragraph
  end (anchor line is never wrapped), Word page-number boxes dropped, cell text left-aligned (strict), Practical heading
  maxLen 320, list runs styled as a whole, captions typed at a paragraph end after 8+ spaces, frameless picture tables.

## 2026-12-03 later: equations, user's final rule
- User: "whatever is in fraction equations create images for them with upon and clear images; else live text".
  `equations`: mode text + fractionPictures + vector -> Word equations with a fraction/root become vector PDF pictures
  (Times New Roman, stacked), the rest live text. Author-pasted equation pictures (Ch 3, 6, 7): typed by agents
  (pictureText, work/pe/eqpic_ch6/7.json) and, where they hold fractions/roots/sums, re-rendered from markup
  (pictureTex, work/pe/eqpic_tex.json, 35). Author queries from transcription: image163 bracket, image159 arithmetic
  (1.58 vs 1.535), image121 "(20.1b)", image162 cut-off first letter.
- Ch 6 image117.emf (infiltration graph) cannot be placed on macOS: left as a query (places on Windows InDesign).
- Second 100 pages = Chapters 5-9 (~104 pages).

## 2026-12-04 Complete book
- All 23 chapters built (verify PASS, preflight clean each), combined: output/pe/complete_book/ (464 pages, .indd/.idml/.pdf).
- Full page review by 5 reviewer agents (all pages) + re-checks; fixed by rules: caption-picture pairing priority,
  strict-mode figure keep, unwrap paragraph bug, two-up lists (left aligned, bullets only), PUA marker fonts, equation
  baseline (single picture only), dash leaders -> right tab, Practical title continuation (joinCont), tab lines left,
  typed three-line fractions, no-break spaces, table-caption text boxes, verify for table-cell captions.
- Open (author): AUTHOR_QUERIES.md - missing pictures/symbols in Word, typos, equation forms; Ch 6 EMF picture.
- Rebuild one chapter: python3 .claude/skills/indesign-word-book/scripts/wordbook.py build work/pe/config.json N;
  whole book: work/pe/build_all.sh, then combine_units.jsx (see SKILL.md).

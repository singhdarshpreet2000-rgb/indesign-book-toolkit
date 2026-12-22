# Handbook of Agricultural Engineering - house rules (publisher's Ch 1 sample, pages 1-46)
Status per line: [x] built into config/scripts, [ ] planned. Source: work/pe/editor (IDML + page images), 2026-12-03.

## Pages and structure
- [x] Page 504x720 pt, facing, margins top 96, bottom 72, inside 72, outside 72; one column 360 pt. Master `A-Master`.
- [x] Opener on a recto, no running head/folio: blank `Body Text` line, `Chapter no` paragraph holding a 2-cell table
      "Chapter" | "N" (number cell black, white text; columns 78 / 27.3 pt), `Chapter head` title (Bodoni MT Bold 20,
      centred, caps, rule below in the style), then "Syllabus" (`Subhead-2`) + syllabus text (`Body Text`).
- [x] Practicals run on (no page break). Running heads from A-Master: verso folio | book title, recto chapter title | folio.

## Styles (publisher's sheet only - styles.strict)
- [x] "Practical N.M: Title" -> `Subhead-1` (Calibri Bold 11, centred); a following "(subtitle)" line joins with a forced break.
- [x] "Objective N: ..." lines right after the Practical heading -> `Body Text`, all bold.
- [x] "Objective N: ..." section heading (own bold line in Word) -> `Subhead-2` (Calibri Bold 10).
- [x] Bold / bold-italic own-line sub-heads and run-in labels: `Body Text` (or the list style they sit in) with Word's bold/italic kept.
- [x] Body: `Body Text` (TNR 10, justified, no indent, sa 2).
- [x] Lists: level 1 `Indent` (li18 fi-18), level 2 `Indent-1` (li36 fi-36), level 3 `Indent-2`. Marker typed + tab
      ("1)<tab>", "i)<tab>", "a)<tab>", "•<tab>"); markers from Word numbering or typed by the author are kept as written.
- [x] Continuation paragraphs / run-in labels under a numbered item keep the item's indent.
- [x] Runs of 4+ very short items (<= 30 chars) two per line on tabs (lists.twoColumnMaxChars).
- [x] One-line items (<= 75 chars) stay `Body Text` with marker + tab; longer items hang (lists.shortAsBody; editor majority).
- [x] Under a typed "1) Term: ..." item: sub-items level 2 (marker 18, text 36), run-in paragraphs at 18, until "2)".
- [x] Arrow bullets kept in Wingdings (editor); numbers take their run-in label's bold/italic.

## Figures
- [x] Captions come from Word text boxes ("Fig. 1.1.1 Parts of MB plough"); text kept as the author wrote it (label spelling).
- [x] Picture + caption in `Figure` style (TNR Bold 9, centred) - picture paragraph and caption paragraph both `Figure`.
- [x] Size ~ Word size x 1.17 (median of 44 figures vs editor), never wider than the column; centred; white margins trimmed.
- [x] Two narrow pictures each with its own caption: side by side, caption centred under each.
- [x] Several pictures with one caption: rows (2 per row) then the caption.
- [x] Placed after the paragraph/list the caption text box sat in (the editor's position), not at first mention.
- [x] Small figures Word floats at the right: anchored flush right with text wrap (figures.wrap; editor used loose items).

## Tables
- [x] `Table` paragraph style in cells, `Cell Style 1` (thin black rules all round), no shading, width ~360. No table captions in Ch 1.

## Equations (user decisions 2026-12-03/04)
- [x] Equations WITH a fraction / root / sum: stacked vector PDF pictures (Times New Roman, body size, 1.5 pt margin),
      inline where the equation sits, 3 pt space above/below the line; no frame.
- [x] All other equations: live text (italic single-letter variables, real sub/superscripts, spaces around = + − ×).
- [x] Equations the author pasted as pictures: typed (pictureText) and, with fractions, re-rendered stacked (pictureTex).
- [x] Fractions the author typed over three lines (numerator / "label = -------" / denominator): one stacked picture.
- [x] Equation list per chapter in output/pe/Equations/ (for MathType if the publisher wants it).

## Text
- [x] No-break spaces between words become normal spaces (kept next to digits) - glued sentences cannot break.
- [x] Word auto-number kept when the author also typed one ("2. 2) Double seam ..."), as Word shows it.
- [x] Second-level "o" bullets set as "◦"; Wingdings arrows kept in Wingdings.
- [x] Word page-number boxes (1-cell tables with a lone digit) left out.
- [x] Author text kept as written (typos, "Practical: 1.6", duplicate "Fig. 1.1.11" -> author queries, not edits).

## Author queries seen
- Two captions "Fig. 1.1.11" (Practical 1.1); "Practical: 1.6"; "Objectives 2:"; Fig 1.6.6 & 1.6.7 one picture.

## Known differences accepted for now
- Chapter title in Bodoni 72 on this Mac (Bodoni MT not installed); remove `fontMap` on the publisher's machine.
- Editor not consistent on short-item indents; we follow the majority rule.

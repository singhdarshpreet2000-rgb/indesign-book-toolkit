# Plantation Crops - house rules learned from the publisher's Ch 1-2 (2026-12-04)

Source of truth: publisher IDML (`work/plant/editor/sample.idml`). Publisher's own slips are NOT rules:
"1.13.1.1." misnumber, "Pplantation", "Nnuts", missing space after some numbers, mixed bullet levels.

## Styles - publisher's style sheet only (`styles.strict`), never new styles; local overrides allowed
| Use | Style | Look |
|---|---|---|
| Body, later paras | Body Text | TNR 11, justified, first-line indent 18, space after 4, no hyphenation |
| First para after heading / list lead-in | Body left | same, no indent |
| Level-1 heading | Subhead-1 | TNR Bold 12 ALL CAPS, hang 18, sb 12 / sa 6, keep with next |
| Level-2 and level-3 heading | Subhead-2 | Bold 11, Title Case, sb 9 / sa 4 |
| Bullet list L1 | Indent | "•<tab>", li 18 / fi -18 |
| Nested / multi-line items | Indent-1 (li 36), Indent-2 (li 54) | leading tabs + marker + tab |
| Table cells | Table (9.5 pt) ; header Table copy (bold, white) | Cell Style 1: 0.75 pt black rules, inset 4 |
| Table caption / Source after table | Table caption | above table, bold "Table N.N." label; Source bold label, rest roman |
| Picture paragraph | Figure | centred locally |
| Figure caption / Source after figure | Figure caption | below figure, bold "Figure N.N." label |
| Opener number | Chapter no (Calibri Bold 12) in a 1-cell 15% grey borderless table "CHAPTER - N" | |
| Chapter title | Chapter head (Bodoni MT Bold 20, caps, centred, rule below) | species after title in same para: local Bold Italic, Capitalization Normal |

## Page / opener
- 504x720, margins top 96 / bottom 72 / inside 72 / outside 72, column 360, master A-Master.
- Chapter opens on the NEXT page, either side (no recto rule, no blank pages, no even page count, no part/unit pages).
- Opener: blank Body Text line, grey CHAPTER cell, title (Word Title Case text, style caps it), then first heading.
- Running heads on body pages incl. rotated pages; none on the opener.

## Headings
- Numbered per chapter from Word's multilevel list (its own numbers are broken - compute them): "2.1." / "2.2.1." / "2.13.1.1.".
  Ch 3-12 have typed numbers; a typed number missing the chapter prefix ("8.4.") is completed and logged.
- Title Case (publisher changed the author's sentence case); italic words and words with capitals kept.

## Lists
- Wingdings check U+F0FC and arrow U+F0D8 markers kept as typed.
- Level from Word indent; items under "i)" / "i." label items are nested one level; short items keep Indent + leading tab,
  multi-line items Indent-1.
- Bold numbered label line followed by its paragraph: run in as "i) Label: text" (logged).
- Bold run-in "Term:" in list items. "et al." italic.

## Tables
- Width 360; header row solid black + Table copy white, white dividing rules; header repeats; body rows zebra 15% black
  (none for picture tables); picture cells capped at 92 pt height.
- 7+ columns -> own rotated page, frame 552x404 (into the side margins), caption + Source rotate with it; shrink cell text
  to >= 8.5 pt rather than continue to a second rotated page.

## Figures
- No frame, centred; Word size capped at 360, shrunk to >= 80 % to fill a page; Word crops (srcRect) applied.
- Caption below. Figures not moved before their first mention.

## Text
- Word-for-word. Caption labels normalised to "Table N.N." / "Figure N.N." (logged; missing chapter number -> query).
- Fill pages ~90 %; acceptable weak pages: chapter end, page before a figure that cannot fit.

## Confirmed by the paragraph-by-paragraph comparison with the publisher's Ch 1-2 (2026-12-05)
(config keys in work/plant/config.json; analysis in work/plant/compare_ch2_analysis.md)
- Check-mark lists after a SHORT bullet label (<= 50 chars, no final ".") nest one level under it (lists.nestUnderBulletLabels),
  only in sections whose bullets also hold sentence items.
- Nested items: Indent while they fit one line, Indent-1/Indent-2 when they wrap; if 2+ items of a Word list wrap, the whole
  list takes the deeper style (lists.nestStyleByWidth).
- Run-in "Term:" bold: Word's own bold always kept; bold ADDED only in nested items or short (<= 40 chars) items
  (text.boldRunInTermsWhen = nestedOrShort). Auto numbers bold when the Word paragraph is all bold.
- Lead-in line before a list ("...:" <= 80 chars, or a short title line) sits flush in the list style without marker.
- An all-bold short line inside a numbered list -> unnumbered Subhead-2.
- Headings keep the publisher's style alignment (no local left align).
- Table cells keep Word's alignment (centred cells centred, incl. headers); others left. Single-word justified lines in cells
  are set flush left (no letter-spacing).
- Tables split (header repeats) but leave >= 2 body rows each side; <= 3 body rows or picture grids stay whole.
- Rotated tables: fit one page (8.5 pt, then 2 pt padding / 7.5 pt when the spill is small); 10+ columns always rotated.
- Figures may shrink to 75 % of natural size to stay on their page (publisher 80-90 %).
- Publisher slips NOT copied: check items set as Body Text (Ch2 2.7.1), bold first table column in only 2 of 5 tables,
  stray Bold Italic "2" in 2.3, arrows one level deeper under "At this stage:", Figure 2.1/2.7 moved off Word position.

## Added after the final page review (2026-12-05)
- Table header cells: flush left (or Word's centre/right) after the "Table copy" style is applied — the style itself is
  justified, so header text was letter-spaced (publisher overrides headers to LeftAlign/CenterAlign).
- A Subhead-1/2 that wraps to 2+ lines: flush left, letter-spacing 0 (justified wrapped caps headings were squeezed or
  stretched). One-line headings keep the publisher's alignment (headings.wrappedFlushLeft).
- Short all-bold title lines ("1. Black rot", "Important characteristics:") always Body left, flush (headings.subheadFlush).
- A heading all italic in Word is set roman; italic species names inside headings stay (headings.dropAllItalic).
- Lists with long markers ("viii.", "xiii.") get the hang widened 8 pt for the whole run (lists.widenLongMarkers).
- A short bullet label with a nested list under it keeps with the next line (never alone at a page foot).
- A picture grid keeps with its caption (caption never pushed past a rotated table).
- An empty rotated continuation page (left after later fitting) is removed.

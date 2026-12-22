# Textbook on Aquaculture - house rules (learned from the editor's Chapter 1)

Source of every rule: the editor's hand-formatted Chapter 1
(`TEXTBOOK  ON AQUACULTURE  PRINCIPLES PRODUCTION TECHNOLOGY AND PRACTICES 20x30.indd`, 11 pages, copy in `work/aqua/editor/`),
compared word for word with Word blocks 103-366 (2026-11-28).
Status: [x] = already done by indesign-word-book, [ ] = needs a config option / script rule, [?] = decide with the user.

## Pages and structure
- [x] Page 540 x 738 pt (19.05 x 26.03 cm, NOT 20 x 30 cm as the file name says - query), facing pages.
      Margins top 96, bottom 72, inside 72, outside 72 -> text frame 396 x 576 pt, 1 column.
- [x] **Part page** (first chapter of each Part only), master [None], recto:
      a 15 % grey band across the full text width at about 45-56 % of the page height (about 76 pt tall, no stroke);
      a black tab with "PART-I" in white (Bodoni MT Bold 20), centred on the band's top edge;
      the part title in capitals ("INTRODUCTION & GLOBAL OVERVIEW", Chapter head style, 24 pt), centred in the band.
      Then a blank verso (p2). Nothing else on these pages.
- [x] **Chapter opener** (recto, master [None], no running head, no folio):
      "CHAPTER 1" (style `Chapter no`: Cambria Bold 12, all caps, centred) on a 15 % grey band across the full text width,
      about 12 pt below the top margin; title (style `Chapter head`: Bodoni MT Bold 22, all caps, centred, sb 9, sa 36)
      with a 0.75 pt black rule below (offset 6); about 46 pt to the first heading.
      Word's "Chapter 1:Title" is split into the number line and the title (colon dropped).
- [x] Running heads from the A-Master: a grey band with a rule under it above the top margin; black folio box on the outside edge
      (white bold number). Verso = book title "Textbook on Aquaculture: Principles, Production Technology and Practices";
      recto = chapter title in title case (Running Header variable).
- [x] Chapter end: every chapter file ends on a verso (blank verso added) so the next chapter opens on a recto, as Ch 1 -> Ch 2.

## Text styles (all Times New Roman unless stated)
- [x] `Body Text` 10.5 / auto (120 %), justified (last line left), sa 3, first-line indent 18; no hyphenation.
- [x] `body left` = the same with no indent: used for the FIRST paragraph after every heading (the editor did this every time).
- [x] `Subhead-1` TNR Bold 12, sb 9, sa 3, left, not numbered. **ALL Word heading levels that act as section headings
      (Heading 1/2/3/4, plain bold lines) become Subhead-1**; the Word file uses them at random.
- [x] Second level (rare): an italic body-size line ("Ancient Origins (3000 B.C. - 500 B.C.)"), no extra space
      (the editor used `Indent` + Italic; we should make a real `Subhead-2` = TNR Italic 10.5, sb 3, sa 0, keep with next).
- [x] Bold run-in terms up to the colon at the start of list items ("Nutritional Security:"), kept from Word.
- [x] Bold key phrases and italic species / book names inside running text kept exactly from Word.
- [x] Straight quotes -> curly quotes ("..." -> “...”, world's -> world’s).
- [ ] A short quoted definition paragraph (FAO definition) was set Bold in Body Text - copy Word's formatting; do not invent.

## Lists
- [x] Level 1 `Indent` (li 18, fi -18, sa 2): typed "•<TAB>" (bullet in Symbol font) or "1.<TAB>"; Word auto numbers typed in.
- [x] Level 2 `Indent 1` (li 36, fi -36): "A.<TAB>" lettered items, letter + run-in term bold.
- [x] Level 3 `Indent 2` (li 54, fi -54): bullets under a lettered item; "Examples:" / "Characteristics:" labels bold at the
      level-2 text position.
- [x] **Mini-heading merge (text change, decided 2026-11-28: adopt)**: a Word numbered/lettered heading line ("A. Freshwater aquaculture",
      "1. Site Selection and Culture Environment") followed by its paragraph was merged into ONE list paragraph with a colon:
      "A.<TAB>**Freshwater aquaculture:** Freshwater aquaculture involves ...". 48 such merges in Ch 1. It adds a colon to the
      author's text, so it must be logged (changes.md) and approved as a rule.
- [x] **Two-column short lists** (decided: adopt; the whole list must be short items, >= 2 items, <= 32 characters, no run-in colon): bullet lists of short items (examples, characteristics; each item about <= 30 characters)
      were set two per line with tabs. The editor's tab stops differ (x 413 vs x 385 px) - we would use ONE tab stop at
      half the column and set the odd item alone in column 1.

## Figures
- [x] NOT full column width: figures keep a natural size (about 40-85 % of the 396 pt column), centred, no frame,
      directly after the paragraph that introduces them. Side-by-side pictures sit in one centred paragraph.
- [x] (2026-11-29, user) EVERY chapter like Ch 1: no title printed inside a picture; the title is cropped off (or painted white
      when it shares rows with labels) and set as the caption BELOW: "Fig. N." numbered from 1 per chapter + the title. Author
      title lines typed above/below a picture (often as H1) become that caption; two-photo label lines are split, one caption
      per photo; genus/species labels italic. FAO capitals -> sentence case. Printed SOURCE lines are kept as text Source
      lines under the caption; printed NOTES are dropped. A picture holding two printed figures is split into two figures.
      Every picture gets a caption: from the heading/label line naming it (copied, numbers dropped; a line that only names the
      picture moves into the caption, `figTitles` 'moved' / `gluedLabels`), else the editor writes a short factual one (query,
      `figCaptions` editor:true). A heading-styled "Source:" line is set as text. Decisions: work/aqua/fig_decisions.json -> apply_fig_decisions.py -> config.
- [x] Caption below the figure: "Fig. N." label, whole caption TNR Bold 10.5, centred (the editor used the `Table head` style;
      we should make a real `Figure caption` style with the same look).
- [?] Author's figures are often screenshots: Fig. 1 in Word is a whole Windows screen (PDF viewer, taskbar) of a published
      article; the editor cropped the drawings out and retyped the caption from the screenshot. 11 such full-screen images in
      the book; 97 of 205 images are under 600 px wide (too low for print at this size). Query the author; ask for originals.

## Tables
- [x] Tables (decided 2026-11-28, user: "simpler, plainer"): 0.5 pt black rules, no fills, header row bold and repeated,
      cells `Table copy` TNR 9.5 left, insets 3/4/3/4, caption above in the bold centred caption style.
      Chapter 1 has no table, so the editor has not shown a table style yet (the file has `Table head` TNR Bold 10.5 centred
      and `Table copy` TNR 9.5). The Word file has 262 tables - decide the look before building chapters with tables.

## Fonts (decided 2026-11-28)
- Bodoni MT Bold (title, part page) is a commercial Monotype font, not on this Mac and not legally downloadable -> **Bodoni 72 Bold**
  (macOS). Cambria Bold ("CHAPTER N") exists only inside Microsoft Office here and InDesign cannot embed it in a PDF
  ("Failed to export" on the opener page, even for the editor's own file) -> **Times New Roman Bold**.
  To restore the editor's fonts on a machine that has them: change the styles `Chapter head` and `Chapter no` (one place each).
- The style source is a font-cleaned copy: `work/aqua/style_source.indd` made by
  `clean_fonts_idml.py work/aqua/editor/ED.idml work/aqua/style_source.idml "Cambria (TT)=Times New Roman" "Bodoni MT=Bodoni 72"`
  + open/save in InDesign (a missing font's record in the source made InDesign map the installed font back to the missing one).

## Editor inconsistencies NOT to copy
- p6 "Classification of Aquaculture" Subhead-1 at 10.5 pt (local override) - use real Subhead-1 12 pt.
- p5 two Subhead-1 stacked with a forced line break ("History and Institutional Growth ... / Traditional Practice ...").
- p9 item "9. Classification Based on Purpose" at the letter level; item 8A list at level-1 indents; uneven number weights
  (bold in some numbered lists, regular in others); second-column tab stops differ; locally squeezed (tracked) lines on
  p3, p5, p10; Fig. 2 still carries the source's URL watermark.

## Author queries seen (Chapter 1)
- "Cooper fish hooks" (Copper?); "Fan Lai" vs "Fan Li"; "fao.Org"; "Grow More Food" quote not closed / sentence cut off;
  "raceways, raceways" duplicated; "food ponds" without full stop before Fig. 1.

## Page fill (user, 2026-11-28: "no extra spacing in the chapter pages")
- [x] Every page >= 92 % full except a chapter's last text page; gaps are closed by moving the text that follows a figure/table
      up before it (heading + 2 lines may come up), squeezing a table's first rows, tightening space-after on a few paragraphs,
      and only then a small figure shrink (never below 85 %). A page is left short only when no option works; it is listed.

## Round 2 (reviews of Ch 7, 10, 14, 28, 34, 37, 42, 45, 56, 59, 69 - 2026-11-29)
- [x] Table cell text black: the sample's `Table copy` style has Paper (white) text - every table printed empty.
- [x] Paragraphs with forced line breaks (arrow chains, line lists) set left-aligned: justified + 25 % letter spacing stretched them.
- [x] Part title: one size and caps for the whole title; long titles step down (max 4 pt), then the band grows to 2 lines.
- [x] "carps.Indian" (missing space between sentences in Word, ~hundreds of places) -> "carps. Indian", logged; not in URLs.
- [x] "1. Term" headings become list items only as a run 1., 2., 3. under an unnumbered higher heading; a "13. Title" line typed
      as a List Bullet that continues the section numbers (12. -> 13.) is a Subhead-1.
- [x] Figures keep with their caption / "Source:" line only (a figure kept with a heading made chains: pages 17-37 % full).
- [x] Near-empty last pages (<= 8 lines) pulled back by tightening space-after.
- Accepted short pages (tall figures in fixed order, no text to move): see the CHANGES_and_QUERIES file per chapter.
- Author text left as is, queried: drafting notes ("Your notes mention ...", "Important editorial recommendation", "uploaded
  source"), web labels in Ch 69 references ("FAOHome", "ScienceDirect"), duplicated bullet Ch 14, broken bullet Ch 10.

## Tables typed from pictures (2026-11-29, user: "replace the table images with tables in the book's table format")
- [x] 10 of 176 figures were pictures of tables (Ch 3, 7, 10, 12). Typed out in `work/aqua/image_tables/<image>.json`
      (`figures.asTableDir`), proofread against the pictures, set with the SAME table/cell/caption styles as the Word tables
      (Plain Table, Table cell TNR 9.5, header bold repeated, 0.5 pt black rules, insets 3/4/3/4, Table caption bold centred above).
- [x] Printed title -> caption (sentence case, "Table N." as printed); notes / SOURCE under the table -> the table's last row
      (spanning), so they travel with a rotated table; thousands joined by no-break spaces; Latin names italic (`italic.cols`,
      `afterComma`); footnote marks as superscripts (`sup`, `captionSup`); photos in cells dropped; coloured arrows black.
- [x] 7-column tables that fit the 396 pt column stay upright (`upright`); only Table 1.3 (12 columns) is rotated.
- [x] A figure's "Source:" line and its title line above it (short line, no stop) stay with the figure (`figures.titleKeep`).
- [x] Group rows in tables keep with the next row (never alone at a page foot).
- Accepted (2026-11-29): Ch 7 p5 63 % (title + tall FAO picture in fixed order), Ch 7 last page 5 lines (pages before it are
  tables, nothing to tighten), Ch 10 p8-9 78/82 % (stacked oyster pictures).

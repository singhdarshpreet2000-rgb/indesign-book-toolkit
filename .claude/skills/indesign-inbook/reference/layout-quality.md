# Layout quality rules (all books)

When the book has finished chapters or an author-finished sample, **it overrides these defaults**.

## Method
1. Study the finished chapters before formatting: styles, openers, unit pages, tables, figures, page fill.
2. If a version of ours was rejected, compare it with the author's paragraph by paragraph, figure by figure and page by page,
   write the differences down, then change the approach.
3. Automated text checks do not prove the layout is good. Always look at page images (use review agents, not the main chat).

## Page fill
- No odd-looking blank space. Some is fine: chapter end, unit page, before a figure that cannot fit.
- Aim for most pages at least 80 % full. Investigate any page under about 55 % that is not a chapter end.
- Size each figure to the space left on its page, down to a readable minimum; only then let it move to the next page.

## Figures
- Remove captions baked into the image by cropping the frame; keep the image data. Keep the real caption as text.
- Caption on the same page as its figure, directly below (or as the sample does it).
- Prefer upright. Rotate only if the book does, and then **rotate the caption with the figure**.
- Proportional scaling only (fix Word-import distortion). Check the smallest text is still readable.
- Frame stroke, width limits and rotation follow the book, not a generic default.
- A blank, truncated or missing image is an author query.

## Headings, lists, tables
- No heading, box header bar or table header row alone at a page foot.
- Caption/heading keeps must not form a chain (heading + full-page figure + caption) that cannot fit a page.
- No letter-spaced lines (forced line breaks in justified text).
- Tables inside the column, readable (not below about 7.5 pt), no overset cells.

## Chapter structure
- Copy the sample's opener exactly (including blank lines, banners, title line breaks, odd/even start).
- Running heads on body pages only; none on openers, unit pages or blank pages.

## Author text
- Keep numbering, spelling and punctuation as supplied unless the sample clearly does otherwise; raise queries.
- Do not remove list numbers, merge or split headings without logging it and telling the user.

## Defaults for a new book with no sample (first used: Principles of Plant Physiology)
- Follow the Word file's own look (fonts, heading rules, table colours) at the house trim; derive greys as pure-black tints.
- Tables: no hyphenation in cells; keep "(Ψw, Ψs)"-type groups and "≈ −1500" together with a No-break GREP style.
- Hyphenate only words of 8+ letters and never the last word of a paragraph (avoids "bond-/ing.").
- A paragraph ending in ":" keeps with the equation/list after it. Wrapped centred equations: balance ragged lines.
- Subscripts at 70 % size / 25 % position for legibility of Ψ components; bullets in text colour, not grey.

## Learned with an editor on a Word-built book (apply unless the book's sample says otherwise)
- Figure after its first mention, never above its introducing paragraph; fill pages by moving text, not by shrinking figures.
- Review every page image after each rule change, including units approved earlier.

## Learned on "Textbook on Aquaculture" (2026-11-28; user: "no extra spacing in the chapter pages")
- Order of page-fill moves: text after a figure/table comes up first (heading + 2 lines allowed), table first-row squeeze,
  space-after tightening, then a figure shrink. For chapters that are mostly stacked charts with little text, allow a shrink
  to 75 % of the natural size (not below); accept and list the pages no move can fill.
- An editor's sample may size figures at their natural (Word) size, centred, not full column width: copy that, never enlarge.
- Short-item lists (all items short, no run-in colon) may be set two per line with ONE tab position for the whole book.

## Learned from an editor's hand-typeset sample (Handbook of Agricultural Engineering, 2026-12-03)
- Learn list styling as MAJORITY rules from a paragraph-by-paragraph match (compare_idml.py): this editor kept one-line
  items in the body style (marker + tab) and gave hanging indents only to multi-line items.
- Small pictures that Word floats at the right with text wrap: the editor kept them flush right with wrap - anchor them
  in the text they sat beside (do not use loose page items, they do not move when text reflows).
- Sub-items and run-in paragraphs under a typed "1) Term: ..." item belong to it (level 2 / item indent) until "2)".

## Learned on "Plantation Crops" (publisher Ch 1-2 sample + user, 2026-12-05)
- Rotated tables: a continuation page that would be mostly empty is not acceptable (user). Shrink to fit one page: cell text
  to 8.5 pt, then 2 pt cell padding and down to 7.5 pt when the spill is small (<= ~35 % of a page). Long tables keep their
  continuation pages. Tables with 10+ columns are rotated however short; a short "Unit: ..." line between caption and table
  rotates with them.
- Tables may split (header repeats) but never leave fewer than 2 body rows on either side; tables of <= 3 body rows stay
  whole. "Small table never splits" made whole tables jump and left 35-70 % pages.
- A single word on a justified table-cell line is letter-spaced: set singleWordJustification LEFT_ALIGN in cells.
- Captions keep all lines together (a rotated page inserted mid-caption splits it across 5 pages otherwise).
- Source lines come as "Source:", "Sources:", "Source/Note:" and (after a table/figure) "Note:" - one Source style for all.
- Word "o" bullets (Courier New) print as a letter in TNR: map them to the book's level-3 marker.

- Justified headings that wrap look squeezed (words touching) or letter-spaced: set wrapped headings flush left.
- Marker wider than the list hang ("viii.") runs into the text: widen the hang for the whole run, not per item.
- Bold title lines inside text need ONE treatment everywhere; "flush only right after a heading" reads as random indents.
- Page fill order: (1) move an unsplittable picture/diagram/box behind the text that follows, never past another one of its kind;
  (2) scale the picture, or a diagram's height, slightly; (3) spread a rest up to ~6 pt per paragraph as fixed spaceBefore.
- Word side pictures with a vertical offset > 20 pt belong to the NEXT paragraph; captions in text boxes go directly below their picture.
- Loose Word shapes anchored over empty paragraphs (arrows, icons) are parts of the neighbouring drawing: merge them, do not drop them.

# InDesign scripting gotchas (all books). Add new ones here.

## Text and tables
- `cell.contents` is `''` for overset cells: use `cell.texts[0].contents`, or text checks pass without checking anything.
- `story.contents` does not include table-cell text: verify cells separately.
- Cell paragraphs' character indexes are relative to the cell, not the story.
- `textStyleRanges` of a paragraph extend past it: clip to the paragraph; snapshot runs before changing them.
- Never set `headerRowCount` (inserts rows or crashes). Use `rows[0].rowType = RowTypes.HEADER_ROW`.
- `keepWithNext` is a line count 0-5, not a boolean. `Row.startRow` does not exist (InDesign 2026).
- Forced line break is `SpecialCharacters.FORCED_LINE_BREAK` on a character ("\n" only in paragraph contents).
- A Word page break can be the paragraph terminator itself: replace it with '\r', deleting it merges paragraphs.
- Set `measurementUnit = POINTS` in every script; ES3 only; ternary chains misbehave (use if/else).

## Inline figures
- One distorted image taller than the frame stops the whole flow: everything after it is overset. Process in reading order.
- `geometricBounds` throws for overset objects. Never scale past the page, even briefly ("leave the pasteboard"):
  set frame and image bounds directly, crop at a safe size, then `transform` up.
- Auto leading makes an inline figure line 120 % of the figure height; set leading = height + 2 to 4.
- Extract an embedded image: `link.unembed(folder)`, then `itemLink.unlink()` to embed it again.
- `Rectangle.exportFile` exports the whole page. Check links: missing links still have a preview but cannot be unembedded.

## Pages and threading
- Add pages with new frames (`textFrames.add`) and thread them; duplicating a frame duplicates the story.
- Do not read `story.overflows` in a loop. Turn `smartTextReflow` off.
- A mis-sized frame inside the flow pushes objects off the page: compare frames with the standard bounds per page side.
- Paragraph shading/border blocks render poorly for unit pages; `Text.convertToTable` into one cell works.
- Splitting a chapter into its own file: save a copy, delete other text, delete pages outside the chapter's own page range,
  set the section start number. Trimming by where text lands re-flows into other chapters' hand-sized frames.

## Files and safety
- Pick documents by exact path, never `documents[0]`; the user may have the same book open. Never close all documents.
- Never `doc.revert()` on a large book; close without saving and reopen. Converted old files open unsaved: save once.
- The editor's file tool or a heredoc can turn `\uXXXX` in a .jsx into raw characters (syntax error):
  check with `grep -P '[^\x00-\x7F]'` and escape again.
- Long operations exceed 10 minutes: run in the background, never start a second copy.

## New documents built from Word (Principles of Plant Physiology, 2026-11-28)
- ExtendScript returns the value of the LAST statement: put `try{RESULT=main()}...; RESULT;` at the END of the file, after the
  function declarations, or the script prints nothing. Capture `arguments` at top level (`var ARGS = arguments`); inside `main()` it is main's own.
- PNGs from Word often have no pHYs chunk -> placed at 72 ppi (1950 px = 1950 pt) -> "would leave the pasteboard". Write link copies
  with a 300 ppi pHYs chunk (pixels unchanged), then place at the insertion point, scale from px/actualPpi, `fit(FRAME_TO_CONTENT)`.
- Inline rectangles: set `strokeWeight = 0` FIRST, then `strokeColor = None` (tested 2026-12-03: colour None then weight 0
  leaves a 1 pt black stroke after save); `strokeWeight = 0` alone still showed a hairline frame in the export.
- Bullet glyph: `style.bulletChar.characterType` / `.characterValue` (not bulletCharacterType).
- A divider page frame holding two 1-cell tables can overset silently (box disappears): check `story.overflows` of every
  non-main story and run preflight (`app.preflightProfiles[0]`) before delivering.
- Page-fill measured by last baseline ignores tables that run to the frame foot: a page "34 % full" was actually ~90 %.
- Close documents your script created when it fails (keep a DOC handle, close in catch) - failed runs left 3 Untitled docs.
- Reusing another book's house style: `doc.importStyles(TEXT_STYLES_FORMAT / TABLE_AND_CELL_STYLES_FORMAT, file, LOAD_ALL_WITH_OVERWRITE)` +
  `doc.loadMasters(file, ...)` (source only read). The `Running Header` variable comes across reading [Basic Paragraph]: set
  `variableOptions.appliedParagraphStyle` again. `changeText()` does not reach master-page text by default: edit master text directly.
- Times New Roman has no glyphs for Unicode sub/superscript digits and signs (₂ ⁺ ⁻): Word text in Calibri shows them, TNR shows boxes.
  changeGrep each to the plain character + Position.SUBSCRIPT/SUPERSCRIPT (incl. ¹²³ so all match); preflight does NOT report these.
- Auto bullets take the formatting of the paragraph's first character: a bold run-in term makes a bold, larger bullet. Give bullets a
  `bulletsCharacterStyle` (Regular).
- Figure fitter: when a keep-with-next heading moved with the figure, measure the gap from the paragraph before the heading.
- The `Running Header` text variable drops forced line breaks: a title balanced by REPLACING a space with a break reads
  "Absorptionand" in the head. Insert the break after the space instead.
- ExtendScript function declarations are hoisted and a later `var` with the same name (e.g. `var isHead = row.header`) overwrites
  them ("isHead is not a function"): give helper functions unique prefixes.
- Moving a figure + caption: `story.characters.itemByRange(a, b).move(LocationOptions.BEFORE, paragraph.insertionPoints[0])` works on
  whole paragraphs; recompose and measure, move back with the mirrored index to try alternatives.
- Paragraphs inherit justification from Body Text: set headings LEFT_ALIGN or 2-line headings get stretched.
- Table anchor paragraphs must not carry keep-lines options, or InDesign moves the whole table instead of splitting it.
- Table cells with text wider than the column (no hyphenation) are OVERSET and show nothing - they look like empty cells and the
  [Basic] preflight does not report them. Check `cell.overflows` for every cell; widen the column.
- Page fill on table pages: a frame's `lines[-1]` can be the empty line after a table with a baseline near the frame TOP.
  Measure the lowest text baseline plus the bottom of the table rows whose text sits in that frame.
- Glyph coverage: check every character against the body font file's cmap with fontTools (`TTFont(path)['cmap'].getBestCmap()`)
  before building; give missing characters a fallback font by GREP style.
- Paragraph indents cannot be negative ("Data is out of range"): a figure wider than the column cannot be centred with indents.
- Landscape table page: add a page after the text page, frame [cy-col/2, cx-h/2, cy+col/2, cx+h/2], then
  `frame.transform(PASTEBOARD_COORDINATES, CENTER_ANCHOR, transformationMatrices.add({counterclockwiseRotationAngle: 90}))`,
  move caption + table into it (`characters.itemByRange(a,b).move(AT_BEGINNING, frame.parentStory)`), scale columns to the height.
- A read-only probe using `doc.stories.everyItem().tables.everyItem().getElements()` + `table.storyOffset` crashed InDesign 2026:
  loop story by story instead.
- Combining finished chapter files into one document: `src.spreads.itemByRange(0,-1).duplicate(AT_END, tgt.spreads[-1])` copies the
  layout but BREAKS text threads (only 1 of 12 main stories survived). Fix (indesign-word-book/scripts/combine_units.jsx): after the
  page copy, find the copied main-text frames by page + bounds, empty them, re-thread in order, then
  `srcStory.texts[0].duplicate(AT_BEGINNING, firstFrame.parentStory)` (keeps styles, tables, inline images). Remove the extra sections.
  Verified page by page (first line of every frame + master): 204/204 identical.

## Learned on "Textbook on Aquaculture" (Word -> new book in an editor's sample style, 2026-11-28)
- Word character styles carry formatting: runs with `<w:rStyle w:val="Strong"/>` / `"Emphasis"` have no `<w:b/>` / `<w:i/>`.
  parse_docx.py now resolves character styles (styles.xml, basedOn chain; direct formatting wins). Before the fix a whole book
  lost its bold run-in terms, bold labels and italic species names (452 bold + 366 italic runs).
- A style source whose font is missing here (e.g. "Cambria (TT)", "Bodoni MT") keeps that font's record after importStyles;
  assigning the installed font with the same PostScript name is silently mapped BACK to the missing record. Fix: make a
  font-clean copy of the source: `indesign-word-book/scripts/clean_fonts_idml.py in.idml out.idml "Old=New"`, open + save as .indd.
- Fonts bundled inside Microsoft Office (…/Microsoft Outlook.app/Contents/Resources/DFonts) can be installed and used for
  display, but InDesign's PDF export FAILS on any page that uses them ("Failed to Export the PDF file", even with fsType 8).
  Diagnose a PDF failure page by page (pageRange per page), then bisect styles on a copy.
- A source list style can carry tab stops every 18 pt: a typed tab then lands on the next 18 pt stop. Clear
  `paragraph.tabStops` before adding your own (two-column lists).
- Copying a page element from another document: `srcDoc.spreads[i].duplicate(LocationOptions.AT_END, doc.spreads[-1])`, then
  `frame.move(doc.pages[0])`, set page-relative bounds (the sample's ruler zero point may be shifted: subtract page.bounds),
  remove the duplicated pages. Open the sample invisibly and close it only if your script opened it.
- Word text boxes / chart labels: parse_docx reads `w:txbxContent` text into the paragraph ("20002005…% Share…" headings).
  Check `txbxContent` paragraphs before the first build; exclude chart-label junk per unit (`exclude`), keep real text boxes.
- Never run a second InDesign script while a batch build runs: the build fails with "Connection is invalid" and leaves its
  document open, so the next build of that file fails with "already open". Close only documents under output/<job>/.
- A text page that is exactly full can overflow after save + reopen (preflight "overset text"); the build now recomposes and
  adds a threaded page before saving if the story still overflows.
- A style source's TABLE paragraph style can carry white text (made for black header rows): imported cell styles based on it
  print empty-looking tables while verify (cell text) passes. Set the cell paragraph styles' fillColor explicitly and LOOK at a
  table page before a batch.
- Word line breaks (`w:br`) become forced line breaks; in a justified style with letter spacing allowed (source: max 25 %),
  the lines before them stretch letter by letter. Left-align paragraphs that contain forced breaks.
- Replacing a paragraph's text through `characters.itemByRange(...).contents` leaves your Paragraph reference covering only
  the old length: formatting it afterwards changes half the text. Re-read `story.paragraphs[i]` after a text change.
- Whole-book lossless PDF (~700 pages) takes 30+ minutes; combine with `--no-pdf` and export the PDF as a separate step.
- Missing-space repair ("word.Capital"): guard URLs with lower-case TLDs only - a case-insensitive ".in" guard skipped every
  "sediments.In" sentence. Allow 1-2 letter next words ("In", "A"). Test the regex on real misses from a reviewer before a batch.

## Pictures of tables -> real tables (Textbook on Aquaculture, 2026-11-29)
- Find them by LOOKING (contact sheets of all figures -> agents); surrounding text rarely says "table". Screenshots of PDF pages
  and tables split into several pictures (one per group, or a table continued in a second picture) are common.
- Check whether split pictures are ONE table or separate tables in Word (own heading + own Source line = separate).
- A header row may be missing from a picture but present as Word text-box text next to it ("20002005…% Share"): drop that text.
- Typed data is added text: verify it word for word against the typed JSON at the picture's place, like Word table cells.
- A table moved to a rotated page leaves following body paragraphs behind: put a table's notes/SOURCE in its last row.
- The landscape pass rotates captioned tables with >= landscapeMinCols columns unless the table has a `label` - label tables
  that fit the column ('upright'). Thousands with a normal space wrap in narrow cells: use U+00A0.
- A read-only probe that opens a document invisibly must close it in a finally/catch path: an error left Ch 3 open and the next
  build failed with "already open".
- Figure shrink-to-fit must keep the figure's "Source:" line on the same page, not only a caption-styled paragraph.
- A "Source:" line under a figure is part of the figure block for EVERY page-fill move (move later, shrink): moving only the
  figure left its Source line above it or stranded at a page foot. Verify compares Source lines as a set (they move).
- A later page-fill pass can empty the page AFTER the one it fills (Ch 7 p6 98 % -> 61 %); a 3rd pass (`pageFill.passes`) fixed it.
- A full-width group row inside a table ("Utilization", "Crustaceans") was left alone at a page foot: `row.keepWithNextRow = true`
  on every single-cell full-span body row (build_chapter.jsx does this for all tables).
- A short body line right above a figure (no closing stop) is often the figure's TITLE (FAO screenshots without captions).
  Page-fill moves separated them by two pages. `figures.titleKeep`: keep it with the figure, never move such a figure, only shrink.

## Titles printed inside pictures -> crop + caption below (word-book, 2026-11-29)
- Survey every picture with agents (pixel row/column profiles for the box, look at a preview of each crop); never guess boxes.
- `figures.crops[file]`: `parts` (fraction boxes), `title` (caption text WITHOUT label: numbered "Fig. N." per unit from its
  position among the unit's captions), `source` (printed source line kept as text), `erase` (white boxes painted on the copy
  when the title shares rows with drawing labels), `split` + `titles` (one picture = several figures). Widths default to the
  author's width scaled by the kept part (floor 60 % of the column); give `widths` for screenshots.
- Unit `figTitles` {block: 'next'|'prev'|{mode, captions:[{text, italic}], note}}: an author title line becomes the caption
  below the picture (verify expects it as a caption, numbered the same way). Prefer the author's typed line over the printed
  title when both exist (no author text lost).
- A caption followed by a Source line keeps with it; the page-fill block is figure + caption + Source line.
- `titleKeep` must not take Source lines or "Term - text" list items as titles.
- Every picture should carry a caption (the model chapter had none without): unit `figCaptions` {'block:file': {text, italic,
  editor}} per placed picture (same file placed twice = two keys); `gluedLabels` {block: [label text]} cuts picture labels the
  author's Word text boxes glued onto a paragraph; `figTitles` mode 'moved' drops a label line whose words became a caption.
  Agents match labels to pictures by LOOKING at them (labels often sit one picture off). Editor-written captions are queries.
- Reviewers can misread styles on page images (a caption reported "left aligned, larger" was the correct style): probe the
  .indd paragraph styles before changing anything.
- Full-book page review (2026-11-29, 726 pages, 8+6 reviewer agents): split <= ~90 pages per agent and tell them to read each
  page ONCE (image request limits silently cut coverage - re-run what they could not see). Generic fixes that came out of it
  (wordbook.py / build_chapter.jsx): pictures inside table cells placed in the cell (an empty cell gets a U+200B first, else
  InDesign makes a graphic cell); empty table rows / empty tables left out; first row of short column titles = bold repeated
  header; "Table 4a." captions; a sentence starting "Table 2 brings ..." is body text; "3.3 Tilapia" in a body style = heading;
  typed "1.  Step" runs = numbered list; Wingdings private-use glyphs -> Unicode (U+F0D8 -> U+25BA, TNR has it; U+27A2 not);
  U+201F used as apostrophe -> U+2019; missing sentence spaces also after 2-letter words, "%", years, before ALL-CAPS and
  lower case (not in URLs, file names, [tags]); Source lines one style (plain, no indent, centred under a caption); short item
  headings keep with next. Never fix author text glitches (cut sentences, duplicates, LaTeX, markdown) - queries.

## Learned on "Handbook of Agricultural Engineering" (editor's Ch 1 sample, strict style sheet, 2026-12-03)
- A big sample (505 pages) crashed InDesign under dump_book.jsx (reads every paragraph's lines). Study samples with
  `indesign-word-book/scripts/sample_export.jsx` (IDML + page JPEGs, < 1 min) and parse the IDML in Python.
- IDML story parsing: a paragraph's style is the ParagraphStyleRange that holds its `<Br/>` - assign the style when
  you see content, not when the paragraph starts (off-by-one otherwise).
- Word floating text boxes (VML `v:textbox` / `wps:txbx`) are read INTO the anchoring paragraph's text: figure captions
  end up glued to body text ("...ploughTurning the furrow"). parse_docx now records them as `txbx`; read only `w:r`
  text/tabs/breaks inside them (a `w:tabs` tab-stop definition is not a tab character).
- Word anchors floating pictures in an order unrelated to the page: use `wp:positionH` offsets (parse_docx `h`/`hRel`)
  for left-to-right order and to spot pictures floated at the right with text wrap.
- Word equations (OMML) were silently DROPPED by parse_docx (only `w:t` read). Now recorded as `math` (offset, LaTeX);
  `eqrender.py` renders them (matplotlib mathtext, Times New Roman = MathType default look). The equation editor drops
  spaces between words ("Totalgraininput"): split with the manuscript's own vocabulary, keep author typos, log it.
- `AnchoredObjectSetting` property for "keep within top/bottom column boundaries" is `pinPosition`.
- Picture frames moved by page-fill / relinked can get the source's default graphic frame style back (1 pt black
  stroke): clear strokes on all picture frames in a final pass just before saving, and CHECK the IDML (StrokeWeight).
- In strict-style mode figure and caption may share one style name: tell them apart by role (caption = no graphic),
  never by style name, or page fill moves pictures without their captions.
- Unicode math-italic letters (𝐴 𝑉 𝜌, U+1D434...) typed as text: Times New Roman has none -> plain letter + italic.
- InDesign builds here take PNG/JPEG only: convert GIF/BMP/TIFF to PNG (same pixels) when copying to Links.
- Word text glued with no-break spaces (whole sentences "A b c...") is ONE unbreakable word: wider than the column it
  never fits and the rest of the story stays overset ("story overset" even with 200 pages). `text.nbspToSpace` keeps
  U+00A0 only next to digits ("5 kg").
- Anchored objects cannot be created in text that is still overset ("Invalid object for this request"): create wrapped
  frames after the text is on pages (marker char in the build, frames in a pass before page fill), never after the
  text export. A wrap anchored at the end of a figure/caption/heading paragraph fights that paragraph's keeps.
- An overset story at the end of a build: find the first paragraph that does not fit and log it - the build then knows
  what to release instead of failing blind.
- Equation pictures: matplotlib mathtext -> vector PDF (pdf.fonttype 42, Times New Roman) places crisp at 100 %;
  verify must treat an inline picture as a word break (put a space where it sits).
- styles.strict: keeps that lived in helper style definitions (figure keep-with-next caption) are gone - set them
  LOCALLY on the paragraph, or pictures end pages without their captions.
- Turning an anchored wrap frame into an inline figure: break BEFORE and AFTER the anchor character, or the body text
  that followed the anchor gets the figure style (bold centred "caption-like" paragraphs).
- Word caption text boxes sit before OR after their picture: pair by priority - same paragraph, the 1-2 paragraphs
  just before (without their own caption box), earlier in the window, then after. A caption left without a picture is
  a query, not a reason to steal the next picture (that shifts every later caption by one).
- Inline equation pictures: anchorYoffset = -depth puts the formula baseline on the text baseline (fraction bar level
  with the label); add that depth to the paragraph's space after.

## Rotated (landscape) table frames - learned on Plantation Crops (2026-12-05)
- A table moved into a threaded, 90-degree-rotated frame can keep a stale split: its last row + Source go to the
  continuation frame although ~50 pt is free in the first. Re-setting any paragraph attribute makes it fit in a probe,
  BUT forcing that one-frame fit during the build (re-touch keeps, or deleting the empty continuation frame/page) made
  InDesign hang for good in exportFile(PDF) (100% CPU, 0-byte PDF; only Force Quit helps). Until solved: leave the
  continuation page in place. Do not delete pages/frames of a rotated threaded story inside the build.
- A hung export cannot be stopped from a script: the build now writes <out>_trace.txt (seconds + step) and throws after
  10 minutes at its own checkpoints, so a loop in our code ends with a named step instead of a frozen InDesign.
- After InDesign is force-quit it reopens recovered build documents on restart: close them (saving no) before the next
  build or the save fails with "already open". Only close documents our build made.
- UPDATE (same day): the "hang" was the lossless PDF export (Sampling NONE + ZIP) of chapters with large photos - it
  runs for an hour or more. JPEG page export of the same files takes seconds. Deliver IDML only when PDF is not wanted
  (config exportPdf:false) and export review JPEGs in a separate step; one-page rotated tables are then fine.
- Table rows with keepWithNextRow on every row make a table unbreakable: it jumps whole to the next page.

- Re-applying a paragraph style to cells (e.g. a header style after a body style) clears local justification: set the
  alignment AFTER the last style application, or header text in a justified style gets letter-spaced.
- A rotated continuation page added while the table still overflowed can end up empty after later column fitting /
  hyphenation passes: check landscape stories at the very end and remove empty continuation frames and their pages.
- A table anchor paragraph with keepWithNext keeps the table with the next paragraph (used: picture grid + its caption).

## Author-marked correction PDF -> edits in the .indd (Ichthyodiversity of Wetland, 2026-12-05)
- Marked PDF = the book's own export plus a numbered list top right (RED = correct, BLUE = verify) and small "R"/"B"
  markers drawn JUST BEFORE the target word. Extract the list + markers with PyMuPDF (Helvetica spans), map each marker
  to the first body word whose x0 > marker x on that line, align PDF words to the InDesign line dump of the same page
  (difflib on tokens), and pick the old span that best matches the author's replacement. Scripts: work/ichthy/
  (match.py, edits.py, compile.py, apply.jsx, verify.py). ~80 % auto-correct; glued "word.Word" text, edge words the
  author did not rewrite, "noop" items (the author wrote the corrected phrase, the change is a deleted neighbour) and
  instructions need review. Never let an author's instruction ("delete repeated ...") become the replacement text.
- The marking font loses glyphs: "·" stands for ′, –, →, sub/superscript digits. Superscript "0" in "250C" was a degree:
  after replacing it set position NORMAL on the new span, or ° inherits superscript.
- Apply: locate EVERY edit on the unmodified story first (story.contents indexes = character indexes; regex with
  flexible whitespace, restricted to that page's frames), then apply in descending index order; drop the shorter of two
  overlapping edits; minimal character diffs keep italics/superscripts of unchanged letters.
- Table cell text can contain hard returns ("Hard-\rness") and is not in frame.lines: dump cells separately; check
  cell.overflows after editing.
- A converted (older-version) document has no fullName and `doc.save()` throws "User canceled this action":
  use `doc.save(File(path))`, and wrap fullName reads in try/catch.

## LaTeX remnants -> typography from an author-marked PDF (Green Manuring Part I/II, 2026-12-12)
- Word-converted text can carry LaTeX ("\text{kg ha}^{-1}", "70^\circ\text{C}", "\frac{a}{b}", "$2n = 16$", "1,\text{m}" where
  "\," lost its backslash). Find them in a full dump (paragraphs + table cells), not only where the author marked: the author
  marked ~60 % of them. Scripts: work/gmf/ (dump.jsx, build.py = small LaTeX parser + author overrides, apply.jsx, fix.jsx).
- Dump tabs/line breaks with unique markers (⇥ ↵): writing them as "\t" "\n" makes "\text" unsearchable. ExtendScript
  File.writeln uses "\r" on macOS unless `lineFeed='Unix'`.
- Editing a paragraph through `paragraph.characters` / `paragraph.insertionPoints[0]` LOSES text when an edit touches its
  first character (the Paragraph reference shifts). Edit via the story with absolute indexes: base = paragraph.index, then
  `story.characters.itemByRange(base+a, base+b-1)`, `story.insertionPoints[base+a]`; re-fetch the paragraph to verify.
- Address paragraphs by (story id, paragraph index) + exact old-text check, apply in DESCENDING paragraph order so deleted
  paragraphs do not shift the rest; verify afterwards by rebuilding the expected paragraph list and comparing the new dump.
- Inserted text inherits the replaced character's formatting: a rewrite that starts inside a bold run-in label stays bold
  past the colon - dump fontStyle runs of every edited paragraph and fix spills.
- A forced line break (\n) in a justified paragraph stretches the line before it to full measure ("U r e a : ..."). For
  multi-line author text in a list item use separate paragraphs (firstLineIndent 0, same leftIndent, spaceBefore 0).
- Strike-outs on LaTeX fragments mean "remove the markup", not "delete the value"; only strikes over prose are deletions.
- Unicode ⁻ is not in Times New Roman (box in print when not locally set in Cambria); prefer "kg N/ha" / "per hectare".
- `doc.save(File(path))` compacts a long-edited file (89 MB -> 3.7 MB) - not data loss; compare links/graphics counts.

## IDML written by script / IDML round trip (Agriculture Frontier, 2026-12-21)
- In designmap.xml list the main story BEFORE the stories of its anchored frames; otherwise InDesign opens those frames EMPTY (no error, no
  overset). Always check that named frames have text.
- InDesign's IDML export can drop `SingleColumnWidth` of a table's first column. On reopening the column gets a default width, rows grow
  and pages shift. Put the width back in the exported file (agri-book `widths.py`) and compare page ends after reopening.
- A template can have text wrap ON by default: new frames, groups AND the placed graphics inherit it and stretch or push out nearby text.
  Write `TextWrapMode="None"` and also reset `allGraphics` after placing.
- Reset `zeroPoint` to [0,0] before using page coordinates (samples may keep a moved zero point).
- An equation picture with a negative anchor offset hangs below the baseline: add that depth to spaceAfter / the cell's bottom inset.
- `UndoModes.FAST_ENTIRE_SCRIPT` around the whole script is much faster.
- A page model from measured heights (first line on a page takes 2.8 pt less at 10/12) predicts page ends 97-100 %.
- A table row cannot break over pages: stack rows > 200 pt as several rows without a line between them.

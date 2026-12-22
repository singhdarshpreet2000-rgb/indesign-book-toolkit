# Learnings log (read before every run)

Hard-won facts from real runs. Add to this file every time something surprises us.
General lessons for all books are distilled in `../../indesign-inbook/reference/` (`indesign-gotchas.md`, `layout-quality.md`).

## Driving InDesign from scripts (macOS and Windows)
- Run ExtendScript with `python scripts/jsx.py file.jsx args...`. macOS: AppleScript `do script ... language javascript`
  wrapped in `with timeout of 3600 seconds` (the default 2-minute AppleEvent timeout is too short for a 160-page
  book). Windows: COM `DoScript(file, 1246973031, args)` from a temporary UTF-16 VBScript run by `cscript`.
- The script's **last expression** is the return value printed to the terminal. Wrap the body in
  `try{...}catch(e){'ERROR line '+e.line+': '+e.message}` — otherwise errors come back with no line number.
  `app.doScript` wrappers report the wrapper's line, not the inner script's.
- ExtendScript is ES3: no `JSON` object (use `eval('('+text+')')` to read, hand-written serializer to write),
  and reserved words such as `in` cannot be object keys.
- `File.name` is URI-encoded (`Basics%20of...`). Compare with `decodeURI(f.name)` or `fullName.fsName`.
- **Books made in an older InDesign open as an unsaved, converted copy** (`saved=false`). Matching by path fails
  and every run opens another copy. Fix: `open_working_copy.jsx` opens once and immediately saves to the path.
- **Never use `doc.revert()`** on a large modified doc — it crashed InDesign 2026 (21.5.1). To discard changes:
  `close(SaveOptions.NO)` and reopen (`revert_doc.jsx`).
- Never touch the user's own open windows. Work only on `output/<book>_v2.indd`; the original file is never written.

## Text and layout scripting
- The whole book is **one threaded story** (153 frames). Inserting text pushes every later chapter.
  Turn off `doc.textPreferences.smartTextReflow` and manage pages ourselves.
- Objects inside text that has not been composed yet (e.g. pushed into overset) return
  "Invalid object for this request" for `geometricBounds`. Do not read bounds after inserting;
  size images from pixel dimensions + `actualPpi` and use `fit(FRAME_TO_CONTENT)`.
- The object returned by `insertionPoint.place()` can be invalid; get the graphic via
  `paragraph.allGraphics[last]` instead.
- Chapter pages: chapter ends with an empty paragraph set to start on the next page (`startParagraph = NEXT_PAGE`);
  the next chapter opener page has master `[None]`; body pages have a per-chapter master (Ch 9 = I-Master,
  Ch 10 = J-Master) carrying the running head.
- **Pagination (fixed):** compare the document offset of the page holding the chapter's last character with the
  next opener page's offset; while >= add one page (chapter master) after the frame before the opener.
- **Threading a new frame into the middle of a chain:** `prevFrame.nextTextFrame = newFrame` alone INSERTS it
  (InDesign keeps newFrame -> old next). Also setting `newFrame.nextTextFrame = oldNext` fails with
  "Invalid object". Same story id, no story split.
- Whole-book check false alarms already handled: the chapter's empty page-break paragraph sits on the next
  opener page (exclude it when finding the last page); InDesign lists table text after body text and uses
  U+0016 (table) / U+FFFC (inline graphic) anchor characters.

## Word input
- Author Word styles are unreliable (headings tagged BodyText/Heading3/CaptionedFigure). Classify by text pattern
  (`Chapter N`, `N.N`, `N.N.N`, `Figure N.N`, `Table N`) and Word list numbering, not by Word style.
- Watch for paragraphs where Word merged a lead-in and list items (bullets typed inline: `...defect.• The ...`).
- Table titles may be a merged first row inside the table -> move above as caption.
- One Word paragraph can hold two images under one caption -> place both, raise a query.

## Tables
- Narrow multi-column tables (8 cols in 323 pt) break with 9.5 pt justified text. Implemented rules: cells
  left-aligned, numbers/headers centred only when >2 columns, hyphenation on, every column >= 34 pt,
  8 pt + 2.5 pt insets when any Word column < 45 pt, then shrink 0.5 pt until no `cell.overflows` (min 7 pt).
  Table 9.2 (8 cols) fits at 8 pt.
- Existing figures have a thin black frame (0.4-0.6 pt) -> house style; new figures get 0.5 pt Black.
- Whole run (prepare + build + checks + PDF) takes under a minute on this Mac for a 14-page chapter.

## Windows / InDesign CS6 (toolkit port, 2026-11-09 - NOT yet tested on a Windows machine)
- The source books (Basics of Mutation Breeding, chap-1.indd) were made in **InDesign CS6 on Windows**.
- CS6 (v8) has no PNG export -> export_pages.jsx falls back to JPEG automatically.
- Files saved by a newer InDesign cannot be opened in CS6. Rebuild from the CS6 originals; to hand a file back
  from a newer version, export IDML.
- Windows 7: Claude Code does not run there, and Python stops at 3.8 -> keep all Python 3.8-compatible.
- Windows 7 has no Nirmala UI; install the supplied TTFs. Whether CS6 honours a `Document fonts` folder is unverified.
- Python on Windows defaults to the ANSI code page: the pipeline runs every script with `-X utf8`.
- COM ProgID: `InDesign.Application` = the last InDesign registered; use env `INDESIGN_PROGID=InDesign.Application.CS6`
  if several versions are installed.
- Fixed while porting: close_doc.jsx closed ANY open document with the same file name (even the user's own,
  without saving) -> now matches the full path. MCQ scripts used a hard-coded story id 719 -> longest story.
- Unverified: jsx.py passes the .jsx **path** to COM `DoScript`. If InDesign treats that string as code (a syntax
  error at line 1 for every script, while check_setup's probe also fails), change `_win` in jsx.py to read the
  file as UTF-8, drop `#target` lines and pass the script text instead (`arguments` and the return value work the same).

## Green Manuring Technology 20x26 (2026-11-24) - in-book lesson formatting (no Word files)
- Different job from chapter replacement: all 25 lessons already sit in ONE threaded story (largest story, ~1977 paragraphs,
  157 frames); Lesson 1 was styled by hand and is the model. Lessons 2-3 are half styled, 4-25 are all `Body Text`.
- Lesson 1 house style (read from the file, not from a Word doc): `Chapter no` TNR Bold 14 / `Chapter head` Bodoni MT Bold 20 /
  `Subhead-1` TNR Bold 12 (sb12 sa6, hanging 30) / `Subhead-2` TNR Bold 11 / `Body Text` TNR 11/14 justified sa4 /
  `Indent` 11/14 hanging 18, number + tab typed in the text / `Indent-1` hanging 36, "o" bullet in Courier New /
  list lead-in term bold, rest regular, species names italic. Preamble paragraph is 10 pt, `Keywords:` line 11 pt bold lead-in.
  All text Black. Lesson ends with an empty paragraph set to start on the next page (startParagraph NEXT_PAGE).
- Lesson 1 itself has leftovers (para 20 Subhead-2 at 10pt that is really a list item, para 21 "2.3 ..." as bold Body Text,
  Indent items with 10pt numbers + 11pt terms, "o" bullets in `Indent` instead of `Indent-1`). Do not copy those.
- Raw lessons contain: forced line breaks (LF, U+000A) merging "Preamble" with its text; typed "•" bullets; typed "N.<tab>"
  numbers; inline graphics (U+FFFC) in Lessons 5,10,15,20; tables (U+0016 anchor) - 15 in total, no house table style exists in Lesson 1;
  caption lines "Table 1: ..." (no caption style exists).
- ExtendScript: `paragraph.clearOverrides(OverrideType.PARAGRAPH_ONLY)` clears paragraph-level overrides but keeps bold/italic runs.
- `classify_lessons.jsx` (read-only dry run) classifies every paragraph; output in work/gm/classification.tsv.
- Never leave the InDesign copy open between turns; the user's own file was never opened.

### Green Manuring run 2026-11-24
- Gotchas: ExtendScript ternary chains gave wrong results (use if/else). `textStyleRanges` of a paragraph extend beyond the
  paragraph - clip to paragraph start/end with absolute story character indexes. Snapshot runs before changing them; never edit by index while changing.
  Write U+2028 / U+00A0 / U+0016 / U+FFFC as `\uXXXX` escapes in .jsx. A modal dialog in InDesign blocks scripting (tell the user, no retry loop).
  An InDesign crash leaves a truncated output copy - recopy from the original. Run paginate stages (breaks, pages, masters, trim) separately; `pages` can take >10 min.
- Decisions: tables follow Lesson 2's Table 1 (9.5 pt `Table` style, bold centred header when >2 columns, 0.75 pt black strokes, inset 4;
  8 pt / inset 2.5 when any column is <45 pt wide). Captions use a new `Caption` style (bold 10 pt centred; keep-with-next for Table captions).
  Top-level "•" bullets use `Indent`. Figures centred. Forced line breaks became paragraph returns. Blank paragraphs deleted; one blank
  NEXT_ODD_PAGE paragraph kept before each 'Lesson Plan N'. Subhead styles have keep-with-next on.
- New helpers: agents `lesson-formatter` (classification review), `lesson-qa` (style dump check); skill `indesign-lessons`.

## Green Manuring run 2026-11-24 - bugs found the hard way (read before touching these scripts)
- **Duplicating a text frame duplicates the whole story** (tripled the text, hung InDesign for an hour). Add pages with `doc.pages.add()` +
  `page.textFrames.add()` + `geometricBounds` copied from the frame two back (same side), then `prev.nextTextFrame = new`.
- **Never read `story.overflows` inside a loop** - it forces a full recompose of ~150 pages. Check once at the end.
- **Units change after InDesign restarts** (scripts were suddenly in picas: caption spacing 12x too big, cell insets 48 pt). Always set
  `app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS` at the top of every script that writes sizes/spacing.
- **Table-cell paragraphs: `characters[0].index` is relative to the cell, not the story.** Using story-level `itemByRange` for cell text
  formatted the FIRST characters of the book (Lesson 1 title became 8 pt Regular) and the word-for-word check cannot see that.
  format_lessons.jsx now compares a formatting signature of Lesson 1 before/after and refuses to save on a change.
- Tables: scale columns to the host frame width (author widths were up to 480 pt in a 360 pt frame), 8 pt/2.5 pt insets when a column < 45 pt, header row repeats.
  `Row.keepWithNextRow` is listed by reflection but cannot be set in InDesign 2026 (21.5).
- Running head: the odd-page master frame (360 pt) holds the `Running Header` variable (reads style `Chapter head`); titles over ~80 characters wrap and overprint the
  page number. fix_running_head.jsx sets that master text to 8 pt / 85% width (fits ~120 chars). Lesson 21's title (141 chars) is still too long - needs a short title.
- Unit banners (stories of 3 paragraphs starting 'Unit-') used style `Chapter head`, so unit subtitles leaked into the running head. fix_tables_units.jsx gives them `Unit title` / `Unit subtitle`.
- Unit II-V banner frames sit on fixed pages of the old pagination and overlap reference text after reflow: needs a layout decision (own pages) - not automated.
- InDesign dialogs: after `kill -9` InDesign shows a recovery dialog on next launch unless `~/Library/Caches/Adobe InDesign/Version 21.0/en_US/InDesign Recovery/*` is moved away first
  (use `mv`, `rm -rf` on a variable path is blocked by Claude Code's safety check).
- Dump tool quirk: `textStyleRanges` of a paragraph extend past the paragraph (shows the next paragraph's return as '_'): do not report merged list items from it.
- Headings that share a paragraph with a table anchor (U+0016) were classed TABLE and skipped (e.g. '7. Assessment Reports', '3.4 Procedure'); fix_headings.jsx (pass 3) restyles them. Order of a full run: format_lessons.jsx 2 25 -> paginate_lessons.jsx masters -> trim -> fix_tables_units.jsx -> fix_running_head.jsx -> fix_headings.jsx -> layout-reviewer + lesson-qa.
- **Unit banners are anchored objects** (parent = Character) inside the previous lesson's text: they follow that text and `geometricBounds`/`releaseAnchoredObject()` do nothing useful.
  insert_unit_pages.jsx duplicates each banner onto its own new page (`frame.duplicate(page)` gives a free frame) and removes the anchored original (removes 4 U+FFFC anchors - the normalised text is identical).
- **Insert empty pages with `LocationOptions.AFTER` the last text page of the previous lesson**, find openers by page text (not by paragraph.parentTextFrames), verify after each lesson.
  `LocationOptions.BEFORE` an opener put a blank page INSIDE the previous lesson once. Odd insertions flip the side of every later page - process lessons in order.
- Applying a paragraph style with `clearOverrides=false` still reset the banner spacing (sa 24 pt from Chapter head): put the original look in the style itself (fix_unit_styles.jsx),
  then fit frame height (fit_unit_banners.jsx). Unit III's subtitle also carried character overrides (ALL CAPS, 90% scale) - normalised to match the other units.
- Full order now: format_lessons 2 25 -> paginate masters -> trim -> fix_tables_units -> fix_running_head -> fix_headings -> insert_unit_pages -> fix_unit_styles -> layout-reviewer.

## Green Manuring run v3 (2026-11-24, from the 22:19 original) - deeper Lesson 1 rules
- Full Lesson 1 spec now lives in `.claude/skills/indesign-lessons/reference/lesson1-house-style.md` (page pattern, styles, runs, leftovers, raw->style map).
- **Bullets have two levels, decided by context**: "o" after a numbered `N.\t` item = `Indent-1`, typed `\to\t` (leading TAB - the raw lessons
  lacked it, so the bullet sat at 0 pt); any "o" or "•" after a heading / run-in bold line / plain paragraph = first-level `Indent`, typed `o\t`.
  "•" (Symbol) is replaced by "o" Courier New 10 (25 bullets) - the only character change; `norm()` maps U+2022 -> 'o' so word-for-word still holds.
  `inList` must be reset by plain Body Text paragraphs, otherwise bullets after a body paragraph become sub-bullets.
- **Subhead-2 directly after Subhead-1 has space-before 0** (Lesson 1 paras 11, 33); 25 cases in Lessons 2-25.
- **Split headings**: Lesson 2's "4.1. Leguminous Specimen " + "1: *Crotalaria*..." were two paragraphs in the original (not a forced line break).
  `fix_split_headings.jsx` joins them (removes the return only) -> one Subhead-2, bold, species bold italic.
- **Safety**: every script used `app.documents[0]` - with the user's own copy of the same book open, that could be THEIR window. All scripts now pick
  the first open document whose path contains `/output/` and throw otherwise. Keep only one output/ book open at a time.
- **Gotcha hit again**: the Write tool turns ` `, `￼`, ` ` inside a new .jsx into raw characters -> "Syntax error (8)" from osascript
  (raw U+2028 is a line terminator inside a regex). After writing a .jsx, run `grep -nP '[^\x00-\x7F]' file.jsx` and re-escape.
- zsh does not word-split `$var` - build file lists in Python or use arrays when calling contact_sheet.py.
- Order used (all PASS): format_lessons 2 2 (test) -> format_lessons 3 25 -> paginate masters -> trim -> fix_tables_units -> fix_running_head ->
  fix_headings -> fix_split_headings -> insert_unit_pages -> fix_unit_styles -> fit_unit_banners -> export_pages + contact sheets -> layout-reviewer + lesson-qa.
  Result 176 pages; every opener on a right page (master [None]); Units II-V on their own page + blank left page.
- Lesson 2 alone took 4 min (tables are reformatted book-wide in every format_lessons call); 3-25 about 10 min.
- **Tables (all 15) had an EMPTY first row** - `headerRowCount=1` then repeated an empty row and the real header ended up alone at a page foot.
  Tables also had space-after -4 pt (touched the next text) and were anchored at the START of the next heading/body paragraph, so a table anchored
  in a Subhead (li 30) sat ~25 pt right of the frame. `fix_finish.jsx`: drop all-empty first row, header row repeats, table sb/sa 6 pt, put each
  table in its own Body Text paragraph (li 0) by inserting returns around the anchor (whitespace only).
- `fix_finish.jsx` also: Subhead-1/2 keep lines together + keep with next (fixed a heading split over two pages), Keywords label bold / list regular.
- `fix_finish2.jsx [dry|apply]` (lesson-qa round): short plain heading lines (<=12 words, no end punctuation, capitalised, not formula) -> bold
  run-in headings (33: Step/Phase/Part N:, subtitle line after '1. Introduction', Annexure headings); 8 numbered sub-items typed as Subhead-1
  (L10, L16, L24, listed in SUB) -> Subhead-2; Subhead-2 sb = 0 after Subhead-1 else 12; duplicate blanks before the page-break blank deleted;
  page-break blanks NEXT_ODD_PAGE (openers unchanged); Indent-1 lead-in to ':' italic. Always run `dry` first - the list matched lesson-qa exactly.
- After every reflowing pass re-check openers (all on odd pages, units on 1/41/71/107/139) and overset - they held at 176 pages.
- Open author/editor queries (not auto-fixed): raw LaTeX from Word equations (~78 lines, 19 lessons); missing-glyph superscripts and Arabic-Indic
  digits in L14/L24; Lesson 21 title too long for the running head (folio overprinted, needs a short title); Annexure I after L25 references
  (no own opener); author heading numbering (L7 unnumbered, L17 restarts at 1, L8/L9 'Conclusion'); most tables have no caption; typo 'Technogy'.
- Final order: format_lessons 2 2 -> 3 25 -> paginate masters -> trim -> fix_tables_units -> fix_running_head -> fix_headings -> fix_split_headings
  -> insert_unit_pages -> fix_unit_styles -> fit_unit_banners -> fix_finish -> fix_finish2 dry/apply -> openers check -> export pages/PDF -> reviewers.
- **TABLE HEADING ROWS WERE LOST (caught late, restored)**: `headerRowCount=1` (format_lessons) INSERTS an empty header row in InDesign 2026;
  fix_finish then saw "empty first row", set headerRowCount=0 (rows shift) and removed the REAL heading row of all 15 tables. The story word-for-word
  check passed because `story.contents` has no table-cell text. Restored from the original with `restore_table_headers.jsx` (cell-by-cell verified).
  A later `headerRowCount=0` call crashed InDesign 2026 outright. Rules: never set headerRowCount; use `rows[0].rowType=RowTypes.HEADER_ROW`;
  verify tables cell by cell against the original after any table change.
- `verify_against_original.jsx <original> <final>` (read-only) = the final text check: main story, each lesson, every table cell, other stories
  (banners), inline anchors. Green Manuring final: PASS except 4 fewer U+FFFC = the 4 unit banners moved to their own pages (expected).
- 2-line headings need `keepAllLinesTogether` (keepLinesTogether alone still split '4. Methodological ... Artifacts' over pp123-124).
- Deliverable: user wanted the formatted book under the ORIGINAL name in the base folder (+ PDF); original kept in output/backup/ with md5 noted.

## Biological Control of Pests and Weeds 20x26 (2026-11-25..27) - raw chapters 4-20 to the house style of hand-formatted Ch 1-3
- Scripts: `work/bc/` (format_chapter.jsx, fig_extract/crop_figs.py/plan_figs.py/fig_apply.jsx, unit_table.jsx, set_masters.jsx, split_chapters.jsx, verify_full.jsx). Spec: work/bc/house-style.md.
- **Overset tables/cells: `cell.contents` returns '' - read `cell.texts[0].contents`**. A word check using cell.contents passed vacuously on overset chapters; banner detection failed and a re-run formatted chapter banners as grid tables.
- Text stopped flowing at one distorted inline image taller than the frame (Word import): everything after it overset although 300 empty frames existed. Process figures chapter by chapter in order.
- **Baked-in figure captions** (top of each image): extract with `link.unembed(folder)` + `link.unlink()` (re-embeds, document unchanged), find the band with the tesseract CLI (FIGURE N.N line + centred description lines,
  sentence or ALL CAPS), crop by setting the frame bounds (non-destructive). OCR alone got ~60 % right - visual review agents gave corrected top fractions (figs/chN/overrides.json). A label sharing a row with content: paint it white in a copy and relink.
- `Rectangle.exportFile` exports the whole page, not the image.
- Inline graphic wider/taller than the column (even for a moment) goes overset and `geometricBounds` throws: scale to a temporary size that fits, crop, rotate, then `transform` frame+content to the final scale.
- **Inline figures with auto leading take 120 % of their height** -> figure + caption did not fit and captions jumped to the next page. Set the figure paragraph leading = frame height + 4.
  A heading kept with a full-page figure + caption breaks the keep chain too: rotated figures <= 440 pt, upright <= 360-420 pt.
- A chapter-end blank paragraph with NEXT_PAGE plus keep-with-next chains stranded on its own page (empty page with running head). Use NEXT_PAGE on the banner instead.
- Word's page break was the LAST character of the banner paragraph: removing it merged banner and title - replace it with '\r'.
- `character.contents` of a forced line break is `SpecialCharacters.FORCED_LINE_BREAK`, not "\n" (paragraph.contents shows "\n"). Forced breaks in justified text letter-space the line.
- `keepWithNext` is a line count (0-5), not boolean. `Row.startRow` / `ParagraphBorderWidthEnum` do not exist in InDesign 2026; set paragraph shading/border props one by one in try/catch.
- Paragraph shading/borders looked broken for a unit page (separate bars, space-before ignored at frame top): `Text.convertToTable('\u0007','\u0008',1)` puts the block in ONE cell -> grey box with border; a blank NEXT_ODD_PAGE lead paragraph with space-after centres it.
- `frame.tables` lists the whole story's tables (not usable to test "frame holds a table"); a frame holding only table rows reports 0 characters.
- Splitting a one-story book into chapter files: saveACopy -> delete text outside the chapter -> delete pages outside the chapter's OWN book page range (text flows back into its own frames, masters kept) -> section start = book page number -> save + IDML. Deleting text first and trimming by where text lands re-flowed chapters into Ch1's hand-sized frames.
- Mis-sized text frames inside the flow (one 633x639 pt) push figures off the page: compare every frame with the standard bounds of its page side.

## Biological Control - author's own Ch 1-14 compared with our v1 (2026-11-27)
- The user rejected v1 layout: half-empty pages, 84 rotated figures with horizontal captions, no blank "new line" at chapter starts.
  Full comparison and the author's rules: `.claude/skills/indesign-inbook/reference/books/biological-control.md`. When an author-finished sample exists, dump both
  (work/author/dump.jsx) and diff paragraphs/figures/tables/page fill BEFORE formatting more chapters.
- Page fill is the quality measure the author optimises: 231/267 pages >= 80 % full. Figures are sized to the remaining space on the page, not to a fixed maximum.
- Author-mode run Ch 15-20 (2026-11-27): `format_chapter.jsx N apply <file> author` (keeps/creates the blank opener line, balances long titles with LF,
  bullets sa 2, LO table sa -4, no forced header rows) + `work/author/fig_fit.jsx` (upright figures; landscape full width 370 pt, portrait <= 500 pt;
  binary-search the largest size >= 68 % (landscape) / 60 % (portrait) that keeps figure AND caption on the current page, else next page at natural size).
  Result: 105 pages for Ch 15-20 (~17/chapter, like the author), 0 rotated figures, all captions under their figures; reviewer verdict "ship".
- A Word page break can BE the paragraph terminator of a blank line ("blank" paragraph = PAGE_BREAK). With startParagraph NEXT_PAGE it produced an
  empty page before each chapter. Replace such breaks with '\r' (work/author/fix_breaks.jsx) before paginating.
- Header rows: the author uses none, but a Box bar / table header alone at a page foot looks wrong; setting rows[0].rowType = HEADER_ROW (never
  headerRowCount) stops InDesign from stranding it.
- Scaling an embedded image placed at 100 % (1000+ pt) inside a tiny inline frame fails with "objects would leave the pasteboard": set frame and
  image geometricBounds to the target box instead, crop at a safe small size, then transform frame+content up.
- The author file had Figure 15.1's image missing (empty paragraph before the caption) - restored from the original embedded image and logged.
- Author keeps "16.10Review Questions"-style headings and key-term numbers as supplied - do not "fix" author text in author-mode work.

## Principles of Plant Physiology, Unit 1 (2026-11-28) - new book from Word, no InDesign original
- Built a NEW document (work/ppp/build_unit.jsx) instead of replacing a chapter: 28 pages, text PASS 7394/7394 words, preflight clean,
  3 layout-reviewer passes (verdict ship). Run time ~20 s per build. Docs in indesign-inbook/reference/books/principles-plant-physiology.md.
- The docx in the toolkit root was a 0-byte placeholder; the real file was in ~/Downloads (read in place, never copied over).

## Textbook on Aquaculture - table pictures replaced by tables (2026-11-29)
- 10 table pictures in 4 chapters typed out by agents into JSON, proofread (0 differences), built through the Word-table path
  (same styles). Details: indesign-inbook/reference/indesign-gotchas.md "Pictures of tables", aqua-book/memory.md.

## 2026-11-29 aqua: figure titles in pictures -> captions below (word-book)
- Survey pictures with agents that measure crop boxes on pixels and look at previews; split work by chapter, 25-40 pictures each.
- New config keys (wordbook.py): crops title/source/erase/split+titles, unit figTitles/figCaptions/gluedLabels; auto "Fig. N."
  numbering by position; verify expects every added/moved caption. Source lines in heading styles are text.

## 2026-12-05 Ichthyodiversity of Wetland - author's marked PDF corrections
- 1,192 marked items -> 1,175 edits applied in one InDesign pass, 58 queries. 6 parallel reviewer agents decided the
  flagged/manual items (they first hit a usage limit and were resumed with SendMessage). Details: indesign-gotchas.md.

## 2026-12-12 Green Manuring Technology Part I + II - LaTeX formula clean-up from author-marked PDF
- 218 paragraph/cell edits (4 paragraph deletions) on output copies; word-for-word verified, page counts and lesson starts
  unchanged; layout-reviewer agent found a bold spill, forced-break stretching, 4 stranded headings -> second pass fix.jsx.
  Queries and decisions: output/gm_formulas/queries.md. Details: indesign-inbook/reference/indesign-gotchas.md.

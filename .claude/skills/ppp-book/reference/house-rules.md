# Principles of Plant Physiology - house rules (user + editor decisions)

Base: Biological Control Chapter 15 style (TNR 11 auto leading, Calibri subheads, Indent lists, Table 9.5 captions).
Status: [x] = implemented in the scripts, [ ] = planned (see plan in editor-ch1-gaps.md / conversation 2026-11-28).

## Pages and structure
- [x] 504 x 720 pt, margins t96 b72 in72 out72; Chapter 15 A-Master (header: running head + folio box, rule); no foot folio.
- [x] Verso head "Principles of Plant Physiology", recto head = unit title only (no "Unit N").
- [x] p1 unit page (recto, master [None]): black banner (white TNR), "In this unit" box directly under it: 15 % black fill, black 5 pt left bar.
- [x] p2 always blank. p3 opener on a recto: blank line, "UNIT | N" banner, Chapter head title.
- [x] Every unit file ends on a verso (even page count): add a blank verso when the text ends on a recto, so the next unit page is a recto.
- [x] Recto folio box inside the trim (editor: right edge 431.75, the text edge); remove empty master frames.

## Tables (user feedback 1)
- [x] Real InDesign table style "PPP Table" + cell styles: header row Bold (TNR 9.5), body rows alternating Paper / **15 % Black**
      (as the Word tables' zebra), 0.75 pt black rules, insets 6/4/6/4, header row repeats on a page break. Caption above, bold label.

## Figures and page fill (user feedback 2, 3 + editor Figs 2, 5)
- [x] Never shrink a figure for page fill below **85 % of column width** (306 pt) - text in these figures is small already
      (full width = 76-77 % of the author's size). Fig 5 at 228 pt was unreadable.
- [x] When a figure (with caption) does not fit in the space left on its page, try in order and keep the option with the best
      fill of the two pages involved:
      a) **figure later**: keep the text that follows (heading + at least 2 lines, a paragraph or a list) on this page and place the
         figure after it, at the top of the next page (editor's Fig 5);
      b) **figure earlier**: place the figure before the preceding paragraph(s) of the same section, if it then fits (editor's Fig 2);
      c) small shrink (>= 85 % width);
      d) tighten space-after (to 0) on up to ~5 paragraphs of that page to pull 1-2 lines back (editor p10, p11, p18).
      Never move a figure out of its N.N section (Subhead-1) or more than one page away from its first mention.
- [x] Target: every page >= 90 % full except the unit end; no page < 80 %.

## Text
- [x] Review Questions: letter groups ("A. Short Answer Type") = `Indent` Bold, "A.<TAB>", sb 0 sa 3 (even when Word says Heading2).
- [x] References / Suggested Reading: remove the numbers, sort A-Z by first author (case-insensitive, ignoring leading "The"),
      `Indent` (hanging 18). Logged as an author-approved change.
- [x] Heading space may be reduced (user feedback 5): Subhead-1 sb 12 -> 10, Subhead-2 sb 12 -> 8 when it fills pages; never below 6.
- [x] Run-in terms bold, Ψ subscripts, Unicode sub/superscripts as formatted characters, captions Table 9.5 with bold label.

## Added from the Unit 2 build/review (2026-11-28)
- [x] Bulleted "Suggested Further Reading" lists are references too: bullet removed, sorted A-Z.
- [x] Long titles balanced onto 2 lines: the forced break goes AFTER the space (the Running Header variable drops line breaks:
      "Water Absorptionand Translocation" bug).
- [x] Subhead-1/2 left aligned (they inherited justification -> stretched 2-line heading) and "N.N<TAB>" so wrapped lines hang.
- [x] Plain-typed formulas (CO2, O2, H2O, NO3, NH4 ...; ions Ca2+, H+, K+, NO3-) get real sub/superscript formatting (text unchanged).
- [x] "Figure earlier" may jump over a whole bullet list (never land mid-list or right after a ":" lead-in).
- [x] Last-page rescue (sa 0) only when it saves a page (text would end on a verso).
- Author queries seen: Table 1 of Unit 2 has an empty header cell; most figures carry a border drawn inside the artwork.
- [x] Ion charges followed by a hyphen ("Ca2+-dependent") stay superscript; run-in terms before " — " may be up to 12 words (":" 8).
- [x] A table that jumped whole to the next page (Unit 2 p15, after Fig 5): 1) squeeze - table caption sb 10 -> 2, table sb 4 -> 0,
      header + first-row cell insets 6 -> 3, so caption + header + first row fit and the table splits (header repeats);
      2) if that is not enough, put the figure standing before the table AFTER the table; 3) else leave it (logged).
- [x] Questions numbered "Q1." / "Q 1." (Units 3, 4) are questions too: Indent, "Q1.<TAB>" hanging indent under the bold group label.
- [x] Unit page with many "In this unit" items (Unit 3: 17): the unit-page frame grows to 54-666 pt (no running head there), then the
      box/banner text steps down 0.5 pt at a time until nothing is overset (never silently overset).

## Added from Units 2-4 (2026-11-28, round 2)
- [x] "Figure later" may bring the next section's Subhead-1 + text up before the figure (user: "heading + 2 lines") and may float the
      figure to the TOP of the next page even inside a list - only if the figure is then the first item on that page (Unit 3 Fig 5:
      p15 28 % -> 98 %; Unit 2 Fig 2: p5 82 % -> 99 %). Crossing a Subhead-1 needs a clear gain (+10 % over other options).
- [x] Overset table cells hide text silently (Unit 2 Table 1 header "Proponent(s) / Period", Unit 3 Table 2 "Environmental factor"):
      the build widens that column from the widest one; preflight reports overset cells.
- [x] Characters missing in Times New Roman (checked with fontTools, e.g. ∝ in Unit 4) get the fallback font Cambria Math + a query.
- [x] Mass numbers in Δ13C, 13CO2, 15N superscript; "Q10." questions use `Indent question` (hanging 28) so Q1 and Q10 text align.
- [x] Sub/superscript conversion runs on the whole document (unit page banner "K+" was a box).
- Page-fill measure: lowest text baseline + bottom of table rows in the frame (InDesign puts the empty line after a table near the top).
- [x] A moved figure must stay within ONE page of its first mention ("Fig. N" / "Figure N" in the text), and a move must not lower
      the previous page by more than 3 % (Unit 2: Fig 2 had floated 2 pages into 2.3 - now rejected).
- [x] Headings kept with a figure that jumped are looked through (heading + figure on the next page = a jump); the optimiser runs
      2 passes so gaps created by a first move are seen; a gain of 5 % (about a heading + 2 lines) is enough.
- [x] Fallback font list for missing glyphs: Cambria Math is NOT available in InDesign here (only Cambria); STIX Two Math used.
      Set the character style font with a font OBJECT (a name in a properties object was silently ignored).
- Accepted short pages (no rule fixes them without breaking another): U2 p5 ~82 % (Fig 1 alone), U2 p20 ~82 % (a 5-line bullet
  would split around Fig 7), U2 p4 / p10 ~89 %.

## From the editor's Unit 2 (`2.indd`, see editor-ch2-gaps.md) + user feedback (2026-11-28, round 4)
- [x] Tables: header row **Black** with white (Paper) bold text; body rows alternate 15 % black / white; named tint swatch "Black 15%".
- [x] Subhead-1/2 hanging indent **18 pt** (24 pt when a unit has 4-character numbers like "10.2").
- [x] Figure home position = right after the paragraph that FIRST mentions it (same Subhead-1 section); a mention inside a list ->
      after that list, unless the mention is a lead-in ending ":" (then figure between lead-in and list, lead-in keep-with-next off).
- [x] "Figure earlier" (above its introducing paragraph) is OFF for this book - the editor undid it in Unit 2.
- [x] Figure quality: white margins trimmed (copy, 1 % pad), landscape figures up to 380 pt wide (centred, 10 pt into each margin),
      PDF without downsampling and with lossless ZIP compression. Source images are 324-390 ppi - fine; the problem was scaling,
      JPEG compression in the PDF, and wasted white margins.
- [ ] Wide tables (5+ columns, e.g. Unit 2 Table 1): the editor moved it to its own frame/page (probably landscape) - confirm in
      InDesign, then implement "landscape table page".
- Editor display tip: View > Display Performance > High Quality - Typical display shows low-resolution image proxies.

## Round 5 (Units 5-17 build, 2026-11-28)
- [x] Wide tables (5+ columns WITH a caption) go on their own page, frame rotated 90 deg (landscape), table across the full
      type-area height (551 pt), header black, inserted right after the page with the preceding text; overflow threads another
      landscape page. Confirmed from the editor's Unit 2 Table 1 (rot 90, 551 pt, header Black + Paper text).
- [x] Zebra starts with a WHITE first body row, then 15 % black (editor's Unit 2).
- [x] Figure captions all "Fig. N." (Unit 2 / editor style; "Figure N." relabelled and logged). "Chart N." captions kept.
- [x] "Figure later" may move past a following table (caption + table come up, figure after it) - Unit 5 p7 40 % -> 98 %.
- [x] Overset cells after all steps: final column-fit pass; if a narrow column still cannot hold a word, that cell is
      hyphenated, then 8.5 pt (Unit 15 "Brassinosteroid").
- [x] Text after a run of >= 4 empty paragraphs at a unit's end (leftover cover of the next unit, Unit 8 -> 9) is not typeset; query.
- [x] Reference groups ("Textbooks", "Key Articles and Reviews") are sorted A-Z within each group.
- Wider-than-column figures are NOT possible with negative indents (InDesign: "Data is out of range") - figures stay 360 pt.
- Author issues: Unit 13 text in Word is an exact copy of Unit 12 (only the banner differs) - NOT built, author must supply Unit 13.

## Round 6 (review of Units 5-17, 2026-11-28)
- [x] Table captions roman (Word italics dropped), label bold, single space after "Table N."; space after tables 4 pt.
- [x] A table caption placed AFTER its table in Word (Unit 15 Table 1) is moved above it (logged); it then follows the landscape rule.
- [x] Review section: Word Heading 2 labels ("Short Answer Questions") = bold group labels; bulleted "Q1." = questions (bullet dropped);
      MCQ options "(a)-(d)" and "Ans:" lines indented 28 pt under the question text. A Word Heading 1 always ends the section.
- [x] References: only lines that look like references (year / Press / edition) are sorted; lead-in sentences stay in place and split
      the groups; sort key ignores punctuation and extra spaces ("Donald 1962" before "Donald & Hamblin 1976").
- [x] Formulas extended: organic CnHm.. (C7H6O3), coefficients before formulas (2H2O, 4H+), e-, NADP+, PQH2, FADH2, Mn4CaO5,
      H2PO4, HPO4 2-, H3BO3, B(OH)4-, MoO4; also on the unit page (banner + "In this unit").
- [x] Run-in bold term ends at ": " (colon + space), not inside "root:shoot".
- [x] Table squeeze looks through headings kept with the table; tighten pass (sa 0 on up to 6 paragraphs, or heading sb 4) when the
      next page starts with a heading/figure/table (Unit 6 p4 89->100 %, Unit 11 p5 83->100 %).

## Round 7 (re-check of Units 5-17, 2026-11-28)
- [x] References: in a references section EVERY paragraph is a reference except a lead-in ("The following ...", ends with ":").
      Requiring a year/publisher missed many entries (Units 6, 7, 10, 16, 17 stayed unsorted, kept numbers/bullets).
- [x] No run-in bold in Summary sections (summary bullets are sentences; Unit 6 bullet went bold throughout).
- [x] Landscape tables are decided and placed BEFORE the page-fill passes (placing them after broke the fill: Unit 15 p7 25 %),
      and only for tall tables (portrait height >= 250 pt); short wide tables stay upright in the text.
- [x] Unit-page formulas: the banner's last paragraph has no return - compare its text without the trailing return.
- [x] P680+ / P700+ superscript charge.
- Accepted short pages (tall figures / tall table rows, no rule fixes them): U5 p10 ~80 %, p12 ~84 %; U6 p5 ~81 %, p18 ~86 %;
  U7 p12 ~88 %, p17 ~85 %; U8 p5 ~72 %; U12 p4 ~84 %; U16 p12 ~83 %.

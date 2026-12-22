# Agriculture Frontier - house rules (measured from the publisher's files 1, 2 = theory, 5 = MCQ)

Data folder: `new_mcq_normal_book_data/` (read only). One folder per subject; file "N. ..." = chapter N of that subject
(numbering RESTARTS per subject, the number is written in the Word file); the MCQ file is the subject's last chapter.

## Page
- 540 x 738 pt, facing; margins top 96, bottom 72, sides 72; one column 396 pt. First page right-hand, master None, others A-Master.
- Running heads (master stories): book title left, chapter title right.

## Theory chapter (template: file 2)
- Opener: "CHAPTER" cell (grey K15, 76 pt) + number in black cell (27 pt), no strokes; title `Chapter head` (Bodoni MT Bold 22, all
  caps, rule below, black dot at both rule ends).
- Word paragraph shaded BFBFBF -> `Subhead-2` (text starts with a space, grey bar over the full width). Word run shaded BFBFBF ->
  `subhead-3` (grey bar as wide as the text: ends with ".." coloured Grey 15%).
- Body: `body left`; lists `Indent` (18/-18), `Indent-1` (36/-36), `Indent-2` (54/-54): bullet or number + TAB typed as text.
  Bullets below a number go one level in. "o" bullets go one level below the bullet above, and stay on that level. A Word list that
  starts at level 2 is still level 1 here. No local overrides on list paragraphs.
- Tables: `Cell Style 1` (0.75 pt, insets 4/3), style `Table` 9 pt; header cells grey 15% bold; cell bullets BulletList 18/-18.
- Boxes ("Do you know?", "Expand Your Knowledge!", "Note"): one anchored frame, grey 15%, 0.75 pt, corners 7 pt, text 9 pt, styles Body Text / Indent.
- Formula lines: one-cell grey table, centred. Word drawings (groups, or loose shapes over empty paragraphs) -> native InDesign groups.
- Chapter end: two short rules with round ends (162 pt each). This is the publisher's ornament, not a defect.

## MCQ chapter (template: file 5)
- "CHAPTER - N", title "PREVIOUS YEARS / MULTIPLE CHOICE QUESTIONS".
- Everything `Indent`, SpaceAfter 2, tabs 18/36/198/216. Question bold with the exam tag. Options in two lines: A | C, then B | D.
  Long options: one per line in the order A, C, B, D (same as file 5), 36/-36.
- Answer key: 16-column table (8 answers per row), 10 pt, letters bold, grey "Answer Key" row. End ornament with three writing hands.

## Decisions
- Author text is never changed; spelling and facts go to the query list. Rupee sign = "`" in Rupee Foradian, as in the publisher's files.
- Fonts not on this Mac: Bodoni MT, Calibri, Segoe UI Emoji, Rupee Foradian. The names are kept in the file; previews show substitutes.
- Page fill: only pictures, diagrams and boxes move (behind the text that follows), text order never changes; rests up to ~4 pt per
  paragraph are spread by vertical justification.

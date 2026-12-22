# Principles of Plant Physiology (Dr Shailesh Kumar) - new book built from one Word file (all 17 units)

- Word: A4, Calibri 11 body; Heading1 17 pt bold + grey bottom rule (#989898); Heading2 13.5 bold; bullets numId 3 "●";
  captions italic 10 pt ("Figure N." per unit), table captions bold 10.5 ("Table N."); tables header #434343 white, zebra #F0F0F0,
  borders #999999 / #CCCCCC. Each unit starts with a 1-cell banner table (#575757: BLOCK line, UNIT n, TITLE, syllabus) and an
  "In this unit" table (#F5F5F5, 4.5 pt left bar). Running heads: "Principles of Plant Physiology" | "Unit n: Title".
- Unit 1 = parse blocks 277-503 (`parse_docx.py` raw.json). Units start after each banner table pair.
- Our layout: 504x720 pt, 360 pt column; p1 divider (recto), p2 blank, p3 opener (recto), body masters A-Body, opener B-Opener.
- Scripts: work/ppp/prep_unit.py (classify), work/ppp/build_unit.jsx (build + export), work/ppp/verify_unit.py (word check).
- User decisions: unit page has a blank page behind it; chapter always starts on a right page; tables and look as in Word.
- 2026-11-28 user decision (v2): use the Biological Control Chapter 15 house style for text, tables and masters (TNR body with AUTO leading,
  Calibri subheads, 0.75 pt black-rule tables, header folio box, no foot folio, recto head = chapter title only, no "Unit N").
  Unit page: black banner, "In this unit" box right under it (15 % black fill, black left bar). Script: work/ppp/build_unit_ch15.jsx
  (args: content.json Links outBase N title book <Ch15 indd> UNIT). Word-style v1 kept in output/ppp/v1_word_style.

# Principles of Plant Physiology - book memory

All memory for this book is kept in this folder (`.claude/skills/ppp-book/`): this file (decisions + run history),
`reference/house-rules.md` (rules), `reference/editor-ch1-gaps.md` (editor's Unit 1 corrections).

## Decisions and why
"Principles of Plant Physiology" (17 units, one Word file in ~/Downloads) is built unit by unit with skill `ppp-book`
(on top of generic `indesign-word-book`), job config `work/ppp/config.json`, reviewer agent `ppp-reviewer`.
Full rules: `.claude/skills/ppp-book/reference/house-rules.md`; editor diff of Unit 1: `reference/editor-ch1-gaps.md`.

Key rules (2026-11-28, user + editor's corrected `1.indd`):
- Chapter 15 (Biological Control) style; TNR auto leading; no "Unit N" in running head; no foot folio; folio box inside trim.
- Unit page recto (black banner, box 15 % black + black left bar right under it) -> blank verso -> opener recto; unit files end on a verso.
- Tables: real table style, header bold, body rows alternate 15 % black (Word-like).
- Page fill: never shrink figures to unreadable (editor restored Fig 5 from 228 to 356 pt); instead move the figure AFTER the
  following heading/paragraph/list (text fills the page) or BEFORE its introducing paragraph (editor Fig 2); small sa cuts OK.
- References: numbers removed, sorted A-Z. Review groups "A. ..." = Indent Bold with tab, not Subhead-2.

**Why:** the editor corrected our Unit 1 exactly this way and the user listed these as feedback.
**How to apply:** every unit of this book; when the editor returns a unit, diff with `work/ppp/editor/dump_book.jsx`
and add new rules to the skill. Related: [[deliver-under-original-name]], [[generic-learnings]].

## Run history
- 2026-11-28 Unit 1 v1 (Word look) rejected -> v2 (Chapter 15 style) -> editor corrected it (`1.indd`) -> rules captured.
- 2026-11-28 Rules from the editor + user feedback implemented in indesign-word-book (page-fill optimiser A/B/C/D, zebra table
  style, refs A-Z, review groups, master clip, even pages). Unit 2 built: 24 pages, verify PASS 5759 words + 7 captions;
  ppp-reviewer round 1 found the running-head space bug and a stretched 2-line heading - fixed, see house-rules.md.
- Unit 1 has NOT been rebuilt with the new rules yet (editor's corrected 1.indd is the reference for Unit 1).
- 2026-11-28 Unit 2 delivered: 24 pages, PASS, 3 ppp-reviewer rounds. Accepted short pages: p4 89 %, p5 82 % (Fig 1 alone - tall figure),
  p15 ~75 % (Fig 5 + Table 1 jumped). Queries: Table 1 empty header cell, lowercase ψ in Table 1, borders inside artwork, small Fig 4-6 lettering.
- 2026-11-28 User approved the table-squeeze fix for Unit 2 p15 and asked for Units 3 and 4. Unit 3 (22 pp) and Unit 4 (14 pp, blank
  verso added) built, verify PASS. New patterns: "Q1." questions, long "In this unit" lists, figures moved up over 5-6 paragraphs.
- 2026-11-28 Units 2-4 rebuilt with round-2 rules: all verify PASS. Unit 2 query "empty header cell" was WRONG - it was overset text
  (fixed). Unit 3 now 22 pp (text p3-21 + blank), Unit 4 14 pp (text p3-13 + blank).
- 2026-11-28 Round 3: Units 2-4 final. U3 verdict ship (all pages >= 90 %), U4 all pages >= 92 % after heading-crossing floats,
  U2 two accepted 82 % pages. Optimiser constraints added: mention distance <= 1 page, previous page not worse, 2 passes, gain 5 %.
- 2026-11-28 Editor returned Unit 2 (`2.indd`): diff in reference/editor-ch2-gaps.md. User: black table headers, figure quality,
  continue from Unit 5 to the end. Rules implemented (round 4). InDesign crashed during a read-only probe of 2.indd
  (`doc.stories.everyItem().tables.everyItem()` + `storyOffset`) - avoid that probe; use per-story loops.
- 2026-11-28 Round 5: Units 5-12, 14-17 built, all verify PASS + preflight clean. Unit 13 skipped (Word copy of Unit 12).
  Lesson: test a new script feature on ONE unit before a batch (all 12 failed on the negative-indent figure code).
- 2026-11-28 Round 6: reviewer findings for Units 5-17 fixed by rules; all 12 units verify PASS. Bug lesson: a new review-section
  rule ran before the Heading-1 check and swallowed "9. References" - Word Heading 1 must always be tested first.
- 2026-11-28 Round 7: references/summary/landscape fixes; all 12 units (5-12, 14-17) verify PASS. Unit 13 waits for the author.
- 2026-11-28 Combined file "Principles of Plant Physiology - Units 05-17" (.indd/.idml/.pdf, 204 pages, pages numbered 1-204,
  Unit 13 missing between 12 and 14) made with combine_units.jsx; all 204 pages identical to the unit files.
- 2026-11-28 Generic parts saved for other books (skill indesign-word-book, agent word-book-reviewer). This book's Word patterns,
  formulas and PSI styles now live in work/ppp/config.json (backup: reference/config.backup.json); resolved settings unchanged.

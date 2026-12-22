# Biological Control of Pests and Weeds 20x26 - the AUTHOR's way (Ch 1-14 hand-finished) vs our automated Ch 4-20

Source: `BIOLOGICAL CONTROL OF PESTS AND WEEDS 20x26 (2) by author.indd` (2026-11-27, md5 788d4d4f...), compared paragraph-by-paragraph,
figure-by-figure, table-by-table and page-by-page with our delivered book (`output/final/...20x26.indd`). Dumps: `work/author/AUTH_*.tsv`, `OURS_*.tsv`
(made by `work/author/dump.jsx`). **For this book (and books like it) the author's version is the target, not our first automated pass.**

## Headline numbers (Ch 1-14)
| | Author | Ours (v1) |
|---|---|---|
| pages for Ch 1-14 | 267 (p3-269) | 341 (p3-343) |
| pages filled < 50 % | 22 | 54 |
| pages filled >= 80 % | 231 | 223 |
| rotated figures in Ch 4-14 | **0** | 84 |
| figure frame height (median) | 234 pt | 440 pt |
| frame stroke on figures | **none** (0 pt) | 0.75 pt black |

## 1. Chapter opener ("each chapter starts with an enter / new line")
- Every chapter starts with an **empty Body Text paragraph** at the top of the opener page (startParagraph NEXT_PAGE, sb0 sa4), then the
  `Chapter no` paragraph with the CHAPTER|N banner table, then `Chapter head` (title only, no "Chapter N:" prefix), then `N.1 Learning Objectives`.
  Do NOT delete this blank; it is the chapter's page break and the top space of the opener.
- Long titles are balanced with a forced line break (LF) at a phrase boundary: "Natural Control Factors / and Pest Status",
  "Insect Predators: / Biology and Impact", "Insect Pathogens / in Biological Control", "Establishment and / Evaluation of Natural Enemies".
  Rule: if the title is longer than one line (~32 chars at Bodoni 20), break before "and"/"in"/after ":" nearest the middle.
- `N.1 Learning Objectives` directly under the title: space before 0 (Ch 6+); objectives box = grey 1x1 table, table sb 4 sa -4.
- Chapter openers fall on whatever page comes next (odd or even) - no forced odd page; only unit pages are on odd pages.

## 2. Unit pages
- Unit II-IV are **separate text frames** (grey fill, 0.75 pt black stroke, 360 pt wide, ~150-185 pt tall, vertically mid-page) on their own
  odd page that has **no main-story frame**; the next page is empty, then the chapter opener. Same look as Unit I (p1).
  Content: "Unit-N<LF>Title" (Chapter head), "In this unit" (TNR Bold 12 centred), "  •<TAB>Chapter n<TAB>Title" lines (Indent, TNR Bold 11).
  (An in-flow 1-cell grey table looks identical and is robust; either is acceptable.)

## 3. Figures (the big difference)
- **No rotation in Ch 4-14.** Landscape images stay upright at full width (333-389 pt; may exceed the 360 pt column by up to ~30 pt, centred),
  ~200-290 pt tall. Rotation is used only in the model Ch 1-3; there the **caption is rotated with the figure** (Fig 3.15: one rotated frame holding
  image + caption; Fig 3.22: rotated caption frame beside the rotated image) - never a rotated image with a horizontal caption under it.
- **Portrait figures are sized to the space left on their page** (fig 4.1 238x379 fills p72 under the text; full-page figures up to ~510 pt tall
  with caption) - this is how the author gets ~95-100 % full pages. Only when the remaining space is too small does a figure go to the next page.
- Baked-in caption band at the image top removed by cropping the frame (top 13-47 pt, small side crops) - same idea as ours.
- No frame stroke. Figure paragraph `Table` style, centred, auto leading, sa 4. Caption directly below: `Table` 9.5, "Figure N.N:" bold + title regular,
  left justified (a few author captions are Body Text 11 - inconsistency, use Table 9.5).
- Two figures side by side were set in a 2-column table cell (p102, p129) when two small related figures follow each other.

## 4. Text
- Styles are the same as ours (Subhead-1 Calibri Bold 12 sb12 sa6, Subhead-2 Calibri Bold 11, Body Text TNR 11/14 sa4, Indent 11/14 sa3,
  Table 9.5, Chapter head Bodoni MT Bold 20 sa24).
- **Bulleted lists are tighter: Indent sa 2** (sa 0 inside dense lists); numbered questions/refs sa 3.
- Short bullet lists can be **set in two columns on one line with tabs** ("• Temperature<TAB>...• Humidity") to save space.
- Subhead-2 directly after Subhead-1, or at the top of a page: sb 0 (also sb 6 occasionally).
- **Author text is kept as supplied**: Key Terms keep their "21.<TAB>" numbers, headings keep author numbering. (Our v1 removed key-term numbers - wrong for this author.)
- Equations on their own line centred. "Strengths:"/"Weaknesses:" lead-ins `Indent` bold.
- keepWithNext is 0 everywhere in the author's file - the author fixes stranded headings by figure sizing/manual adjustments, not keeps.
  (Automated work may keep headings with next, but must not create keep chains heading -> figure -> caption that cannot fit a page.)

## 5. Tables - same as ours
359 pt wide, 0.75 pt black rules, insets 6/4/6/4 (objectives box 4 all round), header row bold 9.5 (no repeat - rows stay BODY_ROW),
Box N.N tables black header bar with Paper text, body no fill; table sb 4 sa -4.

## 6. What the author would NOT accept (from the user's review of our v1)
- pages half empty because the next figure/heading jumped to the next page;
- rotated figures with the caption left horizontal;
- many full-page rotated figures;
- missing blank "new line" at the start of each chapter.

## Procedure for the remaining chapters (15-20) - see work/author/ scripts
1. Work on a copy of the author's file; format text with format_chapter.jsx in "author mode" (keep opener blank, keep key-term numbers,
   bullets sa2, title balancing, no figure stroke/rotation, no forced header rows, LO table sa -4).
2. Figures upright; landscape full width; portrait sized to fill the remaining page space (min ~60 % of max size, else next page at max size).
3. Iterate: check page fill; any page < ~60 % filled that is not a chapter/unit end gets its following figure resized.
4. Unit V page like Unit IV. Then save Ch 15-20 as one .indd + .idml (+ PDF), page numbers continuing from the author's Ch 14.

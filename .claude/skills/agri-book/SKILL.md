---
name: agri-book
description: Book-specific rules for "Agriculture Frontier - A New Age Guide" (exam guide; one folder per subject with theory .docx chapters + one MCQ .docx) - builds IDML/INDD in the exact style of the publisher's files 1/2 (theory) and 5 (MCQ), fills the pages, verifies every word/option/answer and joins the chapters into one theory book and one MCQ book. Use for any further chapter or folder of this book.
---
# Agriculture Frontier - book skill
Rules: `reference/house-rules.md`. Data: `new_mcq_normal_book_data/` (read only). Work folder: `work/agrimcq/`
(scripts kept there and copied to `scripts/` here; templates `x2` = theory, `x5` = MCQ are the unzipped publisher IDMLs, in `templates/`).

Run from `work/agrimcq` (InDesign open, one script at a time):
1. `scripts/build.sh t5_1 ...`  Word -> IDML (tFOLDER_FILE), parallel, no InDesign. MCQ: `scripts/mcq.py in.docx gen/mcqNN.idml chapterNo`.
2. `scripts/fin.sh t5_1 ...`    InDesign: pictures embedded, fit, measured heights; unchanged chapters are skipped. `-j` adds page JPEGs.
3. `scripts/fill.py t5_1`       page-fill plan (moves only pictures/diagrams/boxes) -> build + fin again; two rounds are enough.
4. `scripts/final.sh [keys]`    finish, word check, restore table widths, join, reopen both books and compare every page end.
5. Checks that must pass: `ver.sh` (0 paragraphs missing; only the chapter-number box "N." may be listed), `vermcq.py` PASS,
   `rules.py book.idml theory|mcq sample.idml` "RULE BREAKS: none", `out/*.chk` overset 0 and no PAGE-END MOVED.
New folder/chapter: add its key to the lists in `pass.sh`, `round.sh`, `final.sh`.
Deliver `gen/*_book.idml` (with restored widths), not InDesign's own re-export.
The user wants few agents: check by script, look at one sheet of repaired pages.

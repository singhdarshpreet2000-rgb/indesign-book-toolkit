#!/bin/zsh
# all.sh : build -> measure -> plan (2 rounds) -> final with page images, MCQs, checks. Prints only problems.
cd "$(dirname $0)/.."; ALL=(t4_1 t5_1 t5_2 t5_3 t5_4 t6_1 t7_1 t7_2 t7_3 t7_4 t8_1 t9_1 t10_1 t11_1); set -- $ALL
scripts/build.sh $ALL; scripts/pass.sh > out/a1.log 2>&1; scripts/round.sh > out/a2.log 2>&1; JP=-j scripts/round.sh > out/a3.log 2>&1
for p in 4:2 5:5 6:2 7:5 8:2 9:2 10:2 11:2; do ( s=${p%:*}; python3 scripts/mcq.py "$(ls ../../new_mcq_normal_book_data/$s.*/*MCQ*.docx)" gen/mcq$(printf %02d $s).idml ${p#*:} >/dev/null 2>&1 || echo "MCQ $s FAIL" ) & done; wait
scripts/fin.sh -j mcq04 mcq05 mcq06 mcq07 mcq08 mcq09 mcq10 mcq11 > out/mcq.log 2>&1
for s in 4 5 6 7 8 9 10 11; do echo "mcq$s $(python3 scripts/vermcq.py "$(ls ../../new_mcq_normal_book_data/$s.*/*MCQ*.docx)" out/mcq$(printf %02d $s).idml)"; done > out/mcqver.log
echo DONE > out/all.done

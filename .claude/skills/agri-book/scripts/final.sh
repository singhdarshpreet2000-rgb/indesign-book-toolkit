#!/bin/zsh
# final.sh : finish all chapters, verify, combine, check the two books
cd "$(dirname $0)/.."; T=(t4_1 t5_1 t5_2 t5_3 t5_4 t6_1 t7_1 t7_2 t7_3 t7_4 t8_1 t9_1 t10_1 t11_1); M=(mcq04 mcq05 mcq06 mcq07 mcq08 mcq09 mcq10 mcq11); J=../../.claude/skills/indesign-chapter/scripts/jsx.py
F=($T $M); (( $# )) && F=($@); [ "$1" = none ] && F=()
(( $#F )) && scripts/fin.sh -j $F > out/pass2.log 2>&1; scripts/ver.sh $T > out/ver.log
for b in theory mcq; do [ $b = mcq ] && L=($M) || L=($T); mkdir -p fixed; for k in $L; do python3 scripts/widths.py out/$k.idml gen/$k.idml fixed/$k.idml; done > out/$b.w; python3 scripts/combine.py gen/${b}_book.idml fixed/${^L}.idml > out/$b.comb
 st=$(python3 -c "import json;print(','.join(str(x['first']) for x in json.load(open('gen/${b}_book.pages.json'))))")
 python3 $J $PWD/scripts/check.jsx $PWD/gen/${b}_book.idml $PWD/out/${b}_book $PWD/out ${(j:,:)L} $st > out/$b.chk 2>&1; done
echo x > out/final.done

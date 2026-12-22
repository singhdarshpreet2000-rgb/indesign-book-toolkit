#!/bin/zsh
# round.sh : plan from the last measurement -> build -> measure -> word check
cd "$(dirname $0)/.."; ALL=(t4_1 t5_1 t5_2 t5_3 t5_4 t6_1 t7_1 t7_2 t7_3 t7_4 t8_1 t9_1 t10_1 t11_1); (( $# )) && ALL=($@)
for k in $ALL; do python3 scripts/fill.py $k > out/$k.plan 2>&1 & done; wait; cat out/*.plan | grep -v '^t.*before \[\] -> after \[\]' ; scripts/build.sh $ALL; scripts/pass.sh $ALL

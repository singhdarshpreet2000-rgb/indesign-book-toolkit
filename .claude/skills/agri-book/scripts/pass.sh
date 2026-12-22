#!/bin/zsh
# pass.sh : one measuring pass over all theory chapters, then the word check
cd "$(dirname $0)/.."; ALL=(t4_1 t5_1 t5_2 t5_3 t5_4 t6_1 t7_1 t7_2 t7_3 t7_4 t8_1 t9_1 t10_1 t11_1); (( $# )) && ALL=($@)
scripts/fin.sh $JP $ALL > out/pass.log 2>&1; grep -v TIME out/pass.log; scripts/ver.sh $ALL | grep -v ' found in IDML 0,' 

#!/bin/zsh
# build.sh key...  : Word -> IDML for all keys in parallel (no InDesign)
cd "$(dirname $0)/.."
for k in $@; do ( s=${k#t}; f=$(ls ../../new_mcq_normal_book_data/${s%_*}.*/${s#*_}.*.docx); pl=(); [ -f plan/$k.json ] && pl=(plan/$k.json)
 python3 scripts/theory.py "$f" gen/$k.idml $pl > gen/$k.log 2>&1 || echo "BUILD FAIL $k: $(tail -1 gen/$k.log)" ) & done; wait

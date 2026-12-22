#!/bin/zsh
# ver.sh key... : word check, all in parallel
cd "$(dirname $0)/.."
for k in $@; do ( s=${k#t}; f=$(ls ../../new_mcq_normal_book_data/${s%_*}.*/${s#*_}.*.docx); python3 scripts/verify.py "$f" out/$k.idml > out/$k.ver 2>&1 ) & done; wait
for k in $@; do echo "== $k"; head -${VN:-14} out/$k.ver | cut -c1-260; done

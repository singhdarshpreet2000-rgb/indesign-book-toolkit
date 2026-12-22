#!/bin/zsh
# fin.sh [-j] key... : InDesign step, one chapter at a time; a chapter whose IDML and finish.jsx did not change is skipped. -j = page JPEGs
cd "$(dirname $0)/.."; J=0; [ "$1" = -j ] && { J=1; shift }; mkdir -p out/.h
for k in $@; do a=($PWD/gen/$k.idml $PWD/out/$k $PWD/gen/${k}_img); [ $J = 1 ] && a+=($PWD/out/${k}_p)
 h=$( (unzip -p gen/$k.idml 'Stories/*' 'Spreads/*'; cat scripts/finish.jsx) | md5 ); [ "$(cat out/.h/$k.$J 2>/dev/null)" = "$h" ] && { grep "^$k OK\|^PAGE" out/.h/$k.r; continue }
 r="$k $(python3 ../../.claude/skills/indesign-chapter/scripts/jsx.py $PWD/scripts/finish.jsx $a)"; echo "$r"; echo "$r" > out/.h/$k.r
 [[ "$r" == *" OK pages"* ]] && { echo $h > out/.h/$k.0; [ $J = 1 ] && echo $h > out/.h/$k.1 }; done

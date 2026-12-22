#!/bin/zsh
# run1.sh <key> [plan.json]: build, finish in InDesign, verify

python3 scripts/theory.py "$f" gen/$k.idml $2 2>&1 | grep -v findfont > gen/$k.log
python3 ../../.claude/skills/indesign-chapter/scripts/jsx.py $PWD/scripts/finish.jsx $PWD/gen/$k.idml $PWD/out/$k $PWD/gen/${k}_img $PWD/out/${k}_p
python3 scripts/verify.py "$f" out/$k.idml

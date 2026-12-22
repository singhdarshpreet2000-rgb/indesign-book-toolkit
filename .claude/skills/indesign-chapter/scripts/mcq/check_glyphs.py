#!/usr/bin/env python3
"""check_glyphs.py <book_dump.txt> <Nirmala Regular.ttf> <Nirmala Bold.ttf>

Every character in the book must be drawable: either present in the supplied Nirmala UI files, or one of
the characters routed by the GREP styles to Times New Roman / Segoe UI Symbol (fallbacks added by
setup_base.jsx). Exit 1 if any character would show as a missing glyph.
"""
import sys
from fontTools.ttLib import TTFont

FALLBACK = set('→⁺★') | {chr(c) for c in range(0x391, 0x3aa)} | {chr(c) for c in range(0x3b1, 0x3ca)}
text = open(sys.argv[1], encoding='utf8').read().replace('\\n', '\n')
reg = TTFont(sys.argv[2]).getBestCmap()
bold = TTFont(sys.argv[3]).getBestCmap()
chars = {c for c in text if ord(c) > 32 and c not in '\t\n\r'}
missing = sorted(c for c in chars if ord(c) not in reg and c not in FALLBACK)
bold_gap = sorted(c for c in chars if ord(c) in reg and ord(c) not in bold and c not in FALLBACK)
print(f'distinct characters: {len(chars)}; routed to fallback fonts: {"".join(sorted(chars & FALLBACK))}')
if bold_gap:
    print('note: in Regular but not Bold (only matters if used in bold text):', ' '.join(f'U+{ord(c):04X}' for c in bold_gap))
if missing:
    print('FAIL characters not in Nirmala and not routed to a fallback:', ' '.join(f'{c!r} U+{ord(c):04X}' for c in missing))
    sys.exit(1)
print('PASS every character has a glyph')

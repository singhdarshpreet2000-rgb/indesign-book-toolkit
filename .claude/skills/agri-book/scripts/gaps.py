#!/usr/bin/env python3
"""gaps.py key... - unused height at the bottom of each page (frame 96-666) and what starts the next page"""
import sys, json
for k in sys.argv[1:]:
    J = json.load(open('gen/%s.json' % k)); R = [l.rstrip('\n').split('\t') for l in open('out/%s_layout.tsv' % k)]
    base = 96; out = []; bot = {}
    first = {}
    for n, r in enumerate(R):
        a, b = int(r[1]), int(r[2])
        if a < 0: continue
        first.setdefault(a, n) if a == b or a not in first else None
        e = float(r[4] or 0)
        if r[8] and b == a: e = max(e, float(r[3] or 0))
        bot[b] = e
        if a != b and a not in bot: bot[a] = 666
        if a != b: bot[a] = 666
    z = 0 if max(bot.values()) > 640 else 72
    for p in sorted(bot):
        gap = 666 - bot[p] - z
        nx = [i for i, r in enumerate(R) if int(r[1]) == p + 1]
        if gap > 14 and p + 1 in bot: out.append('p%d:%d>%s' % (p + 1, gap, J['kinds'][nx[0]] if nx else '-'))
    print(k, 'pages', max(bot) + 1, 'last %d' % bot[max(bot)], ' '.join(out))

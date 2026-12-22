"""close.py KEY PAGE : try moving the 1-2 unsplittable blocks that open page PAGE+1 behind 1..12 following blocks; keep the best for the whole chapter"""
import sys, json; sys.path.insert(0, 'scripts'); k, P = sys.argv[1], int(sys.argv[2]); sys.argv = sys.argv[:1]; import fill
J, B, top, act, R = fill.load(k); pl = json.load(open('plan/%s.json' % k)); o = list(J['order']); sc = dict(pl['scale'], **pl['dy'])
fill.SP = 0; bad = lambda g: sum(max(0, x - 70) for x in g[:-1]); g0 = fill.simulate(o, B, top, sc)[0]
i = next(n for n, b in enumerate(o) if act[b] >= P); best = (bad(g0), o, None)
if B[o[i]]['k'] not in fill.ATOM: sys.exit('%s p%d opens with %s: heading + table/figure stays together' % (k, P, B[o[i]]['k']))
for m in (1, 2):
    if m == 2 and B[o[i + 1]]['k'] not in fill.ATOM: continue
    for z in range(1, 13):
        seg = o[i + m:i + m + z]
        if any(B[b]['k'] in ('dia', 'pics') for b in seg): break
        if sum(B[b]['k'] == 'h2' for b in seg) > 1 or B[seg[-1]]['kwn']: continue
        n = o[:i] + seg + o[i:i + m] + o[i + m + z:]; v = bad(fill.simulate(n, B, top, sc)[0]) + 2 * z
        if v < best[0]: best = (v, n, (m, z, [B[b]['k'] for b in seg]))
print(k, 'p%d' % P, 'chapter gap score %.0f -> %.0f' % (bad(g0), best[0]), best[2])
if best[2]: json.dump(dict(pl, order=best[1]), open('plan/%s.json' % k, 'w'))

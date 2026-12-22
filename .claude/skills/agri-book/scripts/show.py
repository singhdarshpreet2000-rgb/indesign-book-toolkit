"""show.py key : planned gaps >24 with the blocks around each break"""
import sys, json; sys.path.insert(0, 'scripts'); sys.argv, k = [sys.argv[0]], sys.argv[1]
import fill
J, B, top, act, R = fill.load(k); P = json.load(open('plan/%s.json' % k)); o = P['order']
g, brk, st, y = fill.simulate(o, B, top, P['scale'])
for p, x in enumerate(g):
    if x > 10:
        i = int(brk[p]); print(k, 'page', p + 1, 'gap', round(x), ' || '.join('%s(%d)%s' % (B[b]['k'], B[b]['h'], B[b]['tx'][:22].replace('\n', '/')) for b in o[i:i + 6]))

#!/usr/bin/env python3
"""fill.py key... - page-fill planner. Reads InDesign's measured heights (out/KEY_layout.tsv) and gen/KEY.json, simulates the pages and
writes plan/KEY.json: a picture/diagram/box that does not fit is moved behind the text that follows it (never past a main heading, and a
diagram/picture only past text of its own part), or a picture is scaled 0.75-1.3. Text order itself never changes."""
import sys, json, os, re
SP = 5.5; H = 570.0; ATOM = ('pics', 'dia', 'box', 'eq')
def load(k):
    J = json.load(open('gen/%s.json' % k)); R = [l.rstrip('\n').split('\t') for l in open('out/%s_layout.tsv' % k)]
    assert len(R) == len(J['kinds']), (len(R), len(J['kinds']))
    old = json.load(open('plan/%s.json' % k)) if os.path.exists('plan/%s.json' % k) else {}
    B = {}
    for n, b in enumerate(J['order']):
        r = R[n + 2]; kd = J['kinds'][n + 2]; sb, sa = float(r[6]), float(r[7]); L = int(r[5]); ld = float(r[11])
        rows = [float(x) for x in r[8].split(',')] if r[8] else None
        B[b] = dict(k=kd, sb=sb, sa=sa, tx=J['texts'][n], kwn=J['kwn'][n], rows=rows if kd == 'table' else None, hdr=J['hdr'][n], L=L, ld=ld, h=sum(rows) + 1 if rows else L * ld)
    for b, (nm, h) in J['scalable'].items():
        s = old.get('scale', {}).get(nm, 1); B[int(b)].update(name=nm, h0=B[int(b)]['h'] / s, h=B[int(b)]['h'])
    for b, nm in J['dias'].items(): B[int(b)].update(name=nm, h0=B[int(b)]['h'] / old.get('dy', {}).get(nm, 1))
    top = float(R[2][3]) - float(R[2][6]) - 96 - 2.8   # height of the opener
    sc = {B[b]['name']: B[b]['h'] / B[b]['h0'] for b in B if 'name' in B[b]}
    for n, b in enumerate(J['order']):   # calibrate tables that run over a page to their measured end
        r = R[n + 2]
        if B[b]['rows'] and r[1] != r[2]:
            simulate(J['order'], B, top, sc); pg, y = YE[b]
            if pg == int(r[2]): B[b]['fix'] = float(r[4]) - 100 - y
    act = {b: int(R[n + 2][1]) for n, b in enumerate(J['order'])}
    return J, B, top, act, R
YE = {}
def simulate(order, B, top, scale):
    """-> pages: list of (gap, first position on the page); start page of each block"""
    y = top; pg = 0; gaps = []; start = {}; i = 0; n = len(order); first = True
    def ht(b): return B[b]['h0'] * scale.get(B[b]['name'], 1) if 'name' in B[b] else B[b]['h']
    def mn(b, two=False):  # smallest part that can stand at the foot
        x = B[b]
        if x['rows']: return sum(x['rows'][:x['hdr'] + (2 if len(x['rows']) - x['hdr'] >= 3 and sum(x['rows'][x['hdr']:x['hdr'] + 2]) < 90 else 1)])
        if x['k'] in ATOM: return ht(b)
        return x['ld'] * (min(2, x['L']) if two else 1)
    brk = []; atop = False
    while i < n:
        # keep chain
        j = i; need = 0; yy = y
        chain = [i]
        while B[order[chain[-1]]]['kwn'] and chain[-1] + 1 < n: chain.append(chain[-1] + 1)
        for q in chain:
            b = order[q]; sb = 0 if (atop and q == i) else B[b]['sb']
            yy += sb + (mn(b, len(chain) > 1 and B[order[chain[-2]]]['kwn'] == 2) if q == chain[-1] else ht(b) + B[b]['sa'])
        if yy > H + 1.0 and not (atop and y <= 0):
            gaps.append(max(0, H - y - SP * max(0, i - (brk[-1] if brk else 0) - 1))); pg += 1; y = 0 if B[order[i]]['k'] in ATOM or B[order[i]]['rows'] else -2.8; atop = True; brk.append(i); continue
        b = order[i]; x = B[b]; start[b] = pg; y += 0 if atop else x['sb']; atop = False; h = ht(b)
        if y + h <= H + 1.0 or x['k'] in ATOM: y += h + x['sa']
        else:
            parts = list(x['rows']) if x['rows'] else [x['ld']] * x['L']; hd = sum(parts[:x['hdr']]) if x['rows'] else 0
            for p in parts:
                if y + p > H + 1.0: gaps.append(max(0, H - y - SP * max(0, i - (brk[-1] if brk else 0) - 1)) if x['rows'] else 0); pg += 1; brk.append(i + 0.5); y = hd if x['rows'] else -2.8
                y += p
            y += x['sa'] + x.get('fix', 0)
        YE[b] = (pg, y - x['sa'])
        i += 1
    return gaps, brk, start, y
def plan(k):
    J, B, top, act, R = load(k); order = sorted(B); scale = {}
    g0, _, st, _ = simulate(J['order'], B, top, {B[b]['name']: B[b]['h'] / B[b]['h0'] for b in B if 'name' in B[b]})
    ok = sum(st[b] == act[b] for b in B) / len(B)
    bad = lambda g: sum(max(0, x - 12) ** 1.5 for x in g)
    p = 0; tried = 0
    while True:
        g, brk, start, y = simulate(order, B, top, scale)
        while p < len(g) and g[p] <= 10: p += 1
        if p >= len(g): break
        i = brk[p]
        if i != int(i): p += 1; continue
        best = (g[p], None)
        # the unsplittable thing in the chain that did not fit
        q = i
        while B[order[q]]['kwn'] and q + 1 < len(order): q += 1
        cands = []
        def cand(o, s, cost):
            gg = simulate(o, B, top, s)[0]; cands.append(((gg[p] if p < len(gg) else 0) + 0.6 * max(0, (gg[p + 1] if p + 1 < len(gg) else 0) - (g[p + 1] if p + 1 < len(g) else 0)) + cost, o, s))
        a = B[order[q]]
        if a['k'] in ('pics', 'dia', 'box'):
            lead = q
            while lead > i and re.search(r'^(Fig|Flow)|showing|given below|:$', B[order[lead - 1]]['tx']) and B[order[lead - 1]]['k'] in ('p', 'lab'): lead -= 1
            e = q + 1
            while e < len(order) and B[order[e]]['k'] == 'label': e += 1
            ends = [e]
            while ends[-1] < len(order) and B[order[ends[-1]]]['k'] in ATOM and len(ends) < 3: ends.append(ends[-1] + 1)
            for e, z in [(e, z) for e in ends for z in range(e, min(len(order), e + 26))]:
                if z == e: hs = 0; stop = False; blk = order[lead:e]
                if stop: continue
                if B[order[z]]['k'] == a['k']: stop = True; continue
                kz = B[order[z]]['k']
                if kz == 'h2' and a['k'] != 'box' and g[p] < 45: stop = True; continue
                if kz == 'h2': hs += 1
                if kz == 'h3': hs += 1
                if hs > (3 if a['k'] == 'box' else 2): stop = True; continue
                if lead == q and lead > i and kz in ('h2', 'h3') and z == e: stop = True; continue   # heading would lose its only content
                if B[order[z]]['kwn'] or (z + 1 < len(order) and B[order[z + 1]]['k'] == 'label'): continue
                cand(order[:lead] + order[e:z + 1] + blk + order[z + 1:], scale, 5 * hs + 0.3 * (z - e))
        if a['k'] == 'dia':
            for s in (0.94, 0.9, 0.86, 0.82, 0.78, 0.72): cand(order, dict(scale, **{a['name']: s}), 70 * (1 - s))
        elif 'name' in a:
            for s in (0.95, 0.9, 0.85, 0.8, 0.75): cand(order, dict(scale, **{a['name']: s}), 60 * (1 - s))
        lo = brk[p - 1] if p else 0
        for w in range(int(lo + 0.5), int(i)):   # enlarge a picture already on the page
            c = B[order[w]]
            if 'name' in c and c['k'] == 'pics':
                for s in (1.05, 1.1, 1.15, 1.2, 1.25, 1.3):
                    if c['h0'] * (s - 1) <= g[p]: cand(order, dict(scale, **{c['name']: s}), 40 * (s - 1))
        cands = [c for c in cands if c[0] < g[p] - 6]
        if cands and tried < 400:
            tried += 1; c = min(cands, key=lambda c: c[0]); order, scale = c[1], c[2]
            if simulate(order, B, top, scale)[0][p:p + 1] and simulate(order, B, top, scale)[0][p] > 10: p += 1
        else: p += 1
    g = simulate(order, B, top, scale)[0]
    json.dump(dict(order=order, scale={n: s for n, s in scale.items() if not n.startswith('DIA')}, dy={n: s for n, s in scale.items() if n.startswith('DIA')}), open('plan/%s.json' % k, 'w'))
    mv = sum(1 for i, b in enumerate(order) if i and b < order[i - 1])
    print('%s model agrees with InDesign %.0f%% | unspread gaps>10 before %s -> after %s | moved %d scaled %d' % (k, 100 * ok, [round(x) for x in g0 if x > 10], [round(x) for x in g if x > 10], mv, len(scale)))
if __name__ == '__main__':
    for k in sys.argv[1:]: plan(k)

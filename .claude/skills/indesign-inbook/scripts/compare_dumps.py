#!/usr/bin/env python3
"""compare_dumps.py <prefixSample> <prefixOurs>  - what differs between two dump.jsx outputs (Python 3.8+)."""
import collections, csv, re, sys


def rd(p):
    return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


def key(t):
    return re.sub(r'[^A-Za-z0-9]', '', t or '')[:45]


for tag, pre in (('SAMPLE', sys.argv[1]), ('OURS', sys.argv[2])):
    G, F = rd(pre + '_pages.tsv'), rd(pre + '_figs.tsv')
    fill = [int(g['fill%']) for g in G if g['fill%']]
    print('== %s: pages %d | <50%% full %d, 50-80 %d, >=80 %d' % (tag, len(G), sum(x < 50 for x in fill),
          sum(50 <= x < 80 for x in fill), sum(x >= 80 for x in fill)))
    h = sorted(float(f['frameH']) for f in F) or [0]
    w = sorted(float(f['frameW']) for f in F) or [0]
    print('   figures %d | rotated %d | median %.0f x %.0f | strokes %s' % (len(F), sum(f['rot'] not in ('0', '0.0') for f in F),
          w[len(w) // 2], h[len(h) // 2], collections.Counter(f['stroke'] for f in F).most_common(3)))
    print('   styles %s' % collections.Counter(p['style'] for p in rd(pre + '_paras.tsv')).most_common(10))
A, B = rd(sys.argv[1] + '_paras.tsv'), rd(sys.argv[2] + '_paras.tsv')
idx = {}
for p in B:
    idx.setdefault(key(p['text']), p)
diff, ex, miss = collections.Counter(), collections.defaultdict(list), []
for a in A:
    k = key(a['text'])
    if len(k) <= 8:
        continue
    if k not in idx:
        miss.append(a['text'][:60])
        continue
    for f in ('style', 'font', 'size', 'sb', 'sa', 'just', 'li', 'fi'):
        if a[f] != idx[k][f]:
            d = (a['style'], f, a[f], idx[k][f])
            diff[d] += 1
            ex[d].append(a['text'][:50])
print('== same text, different attributes (style, field, sample, ours) - matched only if both dumps hold the same chapters')
for d, c in diff.most_common(30):
    print(c, d, ex[d][:2])
print('sample paragraphs without a match: %d %s' % (len(miss), miss[:5]))

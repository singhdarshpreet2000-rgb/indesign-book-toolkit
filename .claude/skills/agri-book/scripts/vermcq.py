#!/usr/bin/env python3
"""vermcq.py in.docx final.idml - every question, option A-D and answer letter: Word against the exported IDML (own readers)"""
import sys, re, zipfile
from lxml import etree as ET
sys.path.insert(0, 'scripts'); from verify import norm, idml, W
c = lambda s: re.sub(r'\s+', '', norm(s))
def word(path):
    b = ET.fromstring(zipfile.ZipFile(path).read('word/document.xml')); Q = []; K = []; notes = []; inkey = False
    for tr in b.iter(W + 'tr'):
        t = [''.join(x.text or '' for x in tc.iter(W + 't')).strip() for tc in tr.findall(W + 'tc')]
        if t == ['Answer Key']: inkey = True; continue
        if inkey: K += [x for x in t if x]; continue
        if len(t) == 1:
            if tr.find('.//' + W + 'numPr') is not None: Q.append([t[0], {}])
            elif Q or not re.search('PREVIOUS', t[0]): notes.append(t[0])
        elif len(t) == 4:
            for a in (0, 2): Q[-1][1][t[a][0]] = t[a + 1]
    return Q, {int(re.sub(r'\D', '', K[i])): K[i + 1] for i in range(0, len(K), 2)}, notes
def doc(path):
    L = idml(path); Q = []; K = []; inkey = False; notes = []
    for l in L:
        if l.strip() == 'Answer Key': inkey = True; continue
        if inkey:
            if re.match(r'^(\d+\.|[A-D])$', l.strip()): K.append(l.strip())
            continue
        m = re.match(r'^(\d+)\.\t(.*)$', l, re.S)
        if m: Q.append([int(m.group(1)), m.group(2), {}]); continue
        if re.match(r'^\t[A-D]\.\t', l):
            p = re.split(r'\t([A-D])\.\t', l)
            for i in range(1, len(p), 2): Q[-1][2][p[i]] = p[i + 1]
        else: notes.append(l)
    return Q, {int(K[i][:-1]): K[i + 1] for i in range(0, len(K), 2)}, notes
Q, K, n1 = word(sys.argv[1]); q, k, n2 = doc(sys.argv[2]); bad = []
if len(Q) != len(q): bad.append('questions %d / %d' % (len(Q), len(q)))
for i, (a, b) in enumerate(zip(Q, q), 1):
    if b[0] != i: bad.append('number %d' % i)
    if c(a[0]) != c(b[1]): bad.append('Q%d text: %s | %s' % (i, a[0][:60], b[1][:60]))
    if sorted(a[1]) != list('ABCD') or sorted(b[2]) != list('ABCD'): bad.append('Q%d options %s %s' % (i, sorted(a[1]), sorted(b[2])))
    for x in a[1]:
        if c(a[1][x]) != c(b[2].get(x, '?')): bad.append('Q%d %s: %s | %s' % (i, x, a[1][x][:40], b[2].get(x, '?')[:40]))
if K != k: bad.append('key differs')
if sorted(K) != list(range(1, len(Q) + 1)): bad.append('key incomplete')
n2 = c(' '.join(n2))
for x in n1:
    if c(x) not in n2: bad.append('NOTE missing: ' + x[:60])
print('PASS' if not bad else 'FAIL', 'questions', len(Q), 'options', sum(len(a[1]) for a in Q), 'answers', len(K), 'notes', len(n1)); print('\n'.join(bad[:15]))

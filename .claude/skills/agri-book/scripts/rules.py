#!/usr/bin/env python3
"""rules.py book.idml theory|mcq sample.idml - every paragraph, cell, page of a finished book against the publisher's measured rules"""
import sys, re, zipfile
from collections import Counter
from lxml import etree as ET
B, kind, S = sys.argv[1:4]; z = zipfile.ZipFile(B); zs = zipfile.ZipFile(S); bad = Counter(); ex = {}
def flag(k, t=''): bad[k] += 1; ex.setdefault(k, t[:50])
def styles(z):
    r = ET.fromstring(z.read('Resources/Styles.xml')); o = {}
    for t in ('ParagraphStyle', 'CellStyle'):
        for s in r.iter(t): o[s.get('Self')] = (sorted((k, v) for k, v in s.attrib.items() if k not in ('Imported', 'NextStyle', 'KeyboardShortcut', 'StyleUniqueId', 'SplitDocument', 'EmitCss', 'IncludeClass', 'ExtendedKeyboardShortcut')))
    return o
a, b = styles(z), styles(zs)
use = Counter(); IND = {'Indent': 1, 'Indent-1': 2, 'Indent-2': 3}; T = Counter(); n = 0
for f in z.namelist():
    if f.startswith('Stories/'):
        for p in ET.fromstring(z.read(f)).iter('ParagraphStyleRange'):
            n += 1; st = p.get('AppliedParagraphStyle'); nm = st.split('/')[-1]; use[st] += 1
            tx = ''.join(x.text or '' for c in p.findall('CharacterStyleRange') for x in c.findall('Content'))
            ov = {k: p.get(k) for k in ('LeftIndent', 'FirstLineIndent', 'Justification', 'RightIndent') if p.get(k)}
            cell = any(q.tag == 'Cell' for q in p.iterancestors())
            if st not in b: flag('style not in publisher file: ' + nm, tx)
            if nm in IND and not cell and tx.strip():
                if kind == 'theory' and ('LeftIndent' in ov or 'FirstLineIndent' in ov): flag('list indent changed locally', tx)
                m = re.match(r'^(\t*)(•|\(?[0-9a-zA-Z]{1,4}[.)]+)\t', tx)
                if kind == 'theory' and not m: flag(nm + ' without marker + tab', tx)
                elif kind == 'theory' and len(m.group(1)) != IND[nm] - 1: flag(nm + ' wrong marker level', tx)
            if nm in ('Subhead-2', 'subhead-3') and not tx.startswith(' '): flag(nm + ' bar without leading space', tx)
            if nm == 'subhead-3' and not tx.rstrip().endswith('..'): flag('subhead-3 without bar padding', tx)
            for c in p.findall('CharacterStyleRange'):
                q = c.get('PointSize')
                if q and nm in ('Indent', 'Indent-1', 'Indent-2', 'body left') and float(q) not in (9, 10, 24): flag('odd text size %s in %s' % (q, nm), tx)
        for c in ET.fromstring(z.read(f)).iter('Cell'):
            T[(c.get('AppliedCellStyle').split('/')[-1], c.get('TextTopInset'), c.get('TextLeftInset'), c.get('FillColor'))] += 1
    if f.startswith('Spreads/'):
        for g in ET.fromstring(z.read(f)).iter('Page'):
            m = g.find('MarginPreference')
            if g.get('GeometricBounds') != '0 0 738 540' or [m.get(k) for k in ('Top', 'Bottom', 'Left', 'Right')] != ['96', '72', '72', '72']: flag('page size/margins differ')
diff = [k for k in use if k in b and dict(a[k]) != dict(b[k])]
print(kind, 'paragraph runs', n, '| style definitions identical to publisher:', not diff, diff[:3]); print('  styles used:', ', '.join('%s %d' % (k.split('/')[-1], v) for k, v in use.most_common()))
print('  cells:', T.most_common(5)); print('  RULE BREAKS:', dict(bad) or 'none'); [print('    e.g.', k, '|', v) for k, v in ex.items()]

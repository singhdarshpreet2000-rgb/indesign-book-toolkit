#!/usr/bin/env python3
"""widths.py exported.idml generated.idml out.idml - InDesign's IDML export drops SingleColumnWidth of a table's first column; put it back"""
import sys, zipfile, re
from lxml import etree as ET
key = lambda t: (len(t.findall('Column')), re.sub(r'\s+', '', ''.join(''.join(x.itertext()) for x in t.iter('Content'))))
def fix(exp, gen, out):
    g = {}; zg = zipfile.ZipFile(gen); z = zipfile.ZipFile(exp); n = miss = 0
    for f in zg.namelist():
        if f.startswith('Stories/'):
            for t in ET.fromstring(zg.read(f)).iter('Table'):
                g.setdefault(key(t), [float(c.get('SingleColumnWidth')) for c in t.findall('Column')])
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as o:
        for i in z.infolist():
            b = z.read(i.filename)
            if i.filename.startswith('Stories/') and b'<Table ' in b:
                r = ET.fromstring(b)
                for t in r.iter('Table'):
                    cs = t.findall('Column'); w = [c.get('SingleColumnWidth') for c in cs]
                    if None not in w: continue
                    k = g.get(key(t))
                    if not k or any(x is not None and abs(float(x) - y) > 0.5 for x, y in zip(w, k)): miss += 1; print('  unresolved', w, k); continue
                    for c, y in zip(cs, k):
                        if c.get('SingleColumnWidth') is None: c.set('SingleColumnWidth', '%g' % y)
                    n += 1
                b = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + ET.tostring(r, encoding='utf-8')
            o.writestr(i, b, zipfile.ZIP_STORED if i.filename == 'mimetype' else zipfile.ZIP_DEFLATED)
    return n, miss
if __name__ == '__main__': print(sys.argv[1].split('/')[-1], 'widths restored %d, unresolved %d' % fix(*sys.argv[1:4]))

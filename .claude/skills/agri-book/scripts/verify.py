#!/usr/bin/env python3
"""verify.py in.docx final.idml - independent word check: every word of the Word file (body, tables, boxes, shapes) against the IDML
that InDesign exported. Reads the .docx with plain XML iteration, not with the builder's code."""
import sys, re, zipfile, difflib, unicodedata
from collections import Counter
from lxml import etree as ET
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'; M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'; MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'
def norm(s):
    s = s.replace('₹', '`').replace('℃', '°C').replace('∣', '|').replace('∘', '°').replace('⋅', '·').replace('\xad', '').replace('−', '-').replace('⁻', '-')
    s = re.sub('[\u200b\ufeff\ufffc\u0016]', '', s); return unicodedata.normalize('NFKC', s)
def chars(s): return re.sub(r'\s+', '', norm(s))
def docx(path):
    b = ET.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    for x in list(b.iter(MC + 'Fallback')): x.getparent().remove(x)
    o = []; eq = []
    for p in b.iter(W + 'p'):
        t = ''
        for x in p.iter(W + 't', M + 't', W + 'tab', W + 'br', W + 'noBreakHyphen'):
            q = x.getparent()
            while q.tag != W + 'p': q = q.getparent()
            if q is not p: continue
            if x.tag == M + 't':
                e = next(a for a in x.iterancestors(M + 'oMath'))
                if any(c.tag in (M + 'f', M + 'rad', M + 'm', M + 'nary') for c in e.iter()): 
                    if e not in eq: eq.append(e)
                    continue
            if x.tag == W + 'tab' and x.getparent().tag != W + 'r': continue
            t += (x.text or '') if x.tag in (W + 't', M + 't') else '-' if x.tag == W + 'noBreakHyphen' else ' '
        if t.strip(): o.append(t.strip())
    return o, eq
def idml(path):
    z = zipfile.ZipFile(path); o = []
    for n in z.namelist():
        if not n.startswith('Stories/'): continue
        r = ET.fromstring(z.read(n)); st = r.find('Story')
        if st.get('Self') in ('u390a', 'u3921', 'u3938'): continue
        cur = {}
        def walk(e, key):
            for c in e:
                if c.tag == 'Content': cur.setdefault(key, []).append(''.join(c.itertext()))
                elif c.tag == 'Br': cur.setdefault(key, []).append('\n')
                elif c.tag == 'Cell': walk(c, c.get('Self'))
                elif c.tag in ('ParagraphStyleRange', 'CharacterStyleRange', 'Table', 'Story', 'Note', 'HyperlinkTextSource'): walk(c, key)
        walk(st, 'S')
        for v in cur.values(): o += [x for x in ''.join(v).split('\n') if x.strip()]
    return o
def check(a, b):
    src, eq = docx(a); out = idml(b)
    clean = lambda s: re.sub(r'^\s*(•|\(?[0-9]{1,3}[.)]|\(?[a-zA-Z][.)]+|\(?[ivx]+[.)])\s+', '', re.sub(r'\.\.\s*$', '', s))
    so = Counter(); 
    outc = '\x01'.join(chars(x) for x in out)
    miss = []
    for p in src:
        c = chars(p)
        if c in outc: continue
        miss.append(p)
    cs, co = Counter(''.join(chars(x) for x in src)), Counter(''.join(chars(x) for x in out))
    lost = {k: v - co.get(k, 0) for k, v in cs.items() if v > co.get(k, 0)}
    return src, eq, miss, lost, out
if __name__ == '__main__':
    src, eq, miss, lost, out = check(sys.argv[1], sys.argv[2])
    print('paragraphs in Word %d, not found in IDML %d, equations set as pictures %d' % (len(src), len(miss), len(eq)))
    for m in miss: print('   MISSING:', m[:150])
    if lost: print('   characters fewer than in Word:', lost)

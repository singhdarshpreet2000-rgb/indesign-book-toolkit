#!/usr/bin/env python3
"""parse_docx.py  <input.docx> <out_dir>
Reads a Word chapter and writes <out_dir>/raw.json: an ordered list of blocks
(paragraphs with runs + formatting hints, tables with cells/merges, images extracted to <out_dir>/images).
No style decisions are made here except obvious facts; classification happens in classify.py.
"""
import json, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # omml.py next to this file
import xml.etree.ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
PR = '{http://schemas.openxmlformats.org/package/2006/relationships}'


def val(el, tag, attr='val'):
    if el is None:
        return None
    x = el.find(W + tag)
    return None if x is None else x.get(W + attr, True)


def is_on(rpr, tag):
    v = val(rpr, tag)
    return v is not None and v not in ('0', 'false', 'none')


def tri(rpr, tag):
    """True / False when set directly on the run, None when not set (then the character style decides)."""
    v = val(rpr, tag)
    return None if v is None else v not in ('0', 'false', 'none')


CHAR_STYLES = {}  # character style id -> {'b','i','va'} resolved through basedOn (e.g. "Strong" = bold, "Emphasis" = italic)


def load_char_styles(z):
    try:
        root = ET.fromstring(z.read('word/styles.xml'))
    except KeyError:
        return {}
    raw = {}
    for st in root.findall(W + 'style'):
        if st.get(W + 'type') != 'character':
            continue
        rpr = st.find(W + 'rPr')
        raw[st.get(W + 'styleId')] = {'b': tri(rpr, 'b'), 'i': tri(rpr, 'i'), 'va': val(rpr, 'vertAlign'), 'base': val(st, 'basedOn')}
    out = {}
    for sid in raw:
        r, seen, res = raw[sid], set(), {'b': None, 'i': None, 'va': None}
        while r and id(r) not in seen:
            seen.add(id(r))
            for k in ('b', 'i', 'va'):
                if res[k] is None and r[k] is not None:
                    res[k] = r[k]
            r = raw.get(r['base'])
        out[sid] = res
    return out


MATH = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'


def para_runs(p, rels, z, img_dir, imgs, maths=None):
    runs, images = [], []
    def add(text, b, i, sup, sub):
        if not text:
            return
        if runs and runs[-1][1:] == [b, i, sup, sub]:
            runs[-1][0] += text
        else:
            runs.append([text, b, i, sup, sub])
    for r in p.iter():
        if r.tag == MATH + 'oMath' and maths is not None:
            # Word equation: NOT added to the text (unchanged behaviour); recorded with its character offset in the text
            try:
                import omml
                maths.append({'at': sum(len(x[0]) for x in runs), 'tex': omml.to_tex(r), 'linear': omml.to_linear(r), 'runs': omml.to_runs(r), 'sruns': omml.to_runs(r, stacked=True)})
            except Exception as e:
                maths.append({'at': sum(len(x[0]) for x in runs), 'tex': '', 'linear': '', 'error': str(e)})
            continue
        if r.tag != W + 'r':
            continue
        rpr = r.find(W + 'rPr')
        cs = CHAR_STYLES.get(val(rpr, 'rStyle'), {})  # Word character styles ("Strong", "Emphasis") were ignored before
        b, i = tri(rpr, 'b'), tri(rpr, 'i')
        b = bool(cs.get('b')) if b is None else b
        i = bool(cs.get('i')) if i is None else i
        va = val(rpr, 'vertAlign') or cs.get('va')
        sup, sub = va == 'superscript', va == 'subscript'
        for c in r:
            if c.tag == W + 't':
                add(c.text or '', b, i, sup, sub)
            elif c.tag == W + 'tab':
                add('\t', b, i, sup, sub)
            elif c.tag == W + 'br':
                add('\n', b, i, sup, sub)  # soft break; classifier may split
            elif c.tag == W + 'noBreakHyphen':
                add('‑', b, i, sup, sub)
            elif c.tag == W + 'sym':
                add(chr(int(c.get(W + 'char'), 16)) if c.get(W + 'char') else '', b, i, sup, sub)
        for blip in r.iter(A + 'blip'):
            rid = blip.get(R + 'embed')
            target = rels.get(rid)
            if target:
                src = 'word/' + target
                name = os.path.basename(target)
                if name not in imgs:
                    with open(os.path.join(img_dir, name), 'wb') as f:
                        f.write(z.read(src))
                    imgs.add(name)
                sr = None
                for srr in r.iter(A + 'srcRect'):
                    sr = srr
                    break
                if sr is not None and any(sr.get(k) for k in ('l', 't', 'r', 'b')):
                    name = crop_copy(img_dir, name, [max(0, int(sr.get(k) or 0)) / 100000.0 for k in ('l', 't', 'r', 'b')])
                ext = r.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
                cx = int(ext.get('cx')) / 12700 if ext is not None else None  # EMU -> pt
                cy = int(ext.get('cy')) / 12700 if ext is not None else None
                img = {'file': name, 'w_pt': cx, 'h_pt': cy, 'at': sum(len(x[0]) for x in runs)}  # character position in the text
                anc = r.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}anchor')
                if anc is not None:
                    img['anchored'] = True  # floating picture (position set in Word), not inline in the text line
                    for ax in ('positionH', 'positionV'):  # Word position (pt) + what it is relative to: shows side-by-side layout
                        pe = anc.find(WP + ax)
                        if pe is not None:
                            off = pe.find(WP + 'posOffset')
                            al = pe.find(WP + 'align')
                            img[ax[-1].lower() + 'Rel'] = pe.get('relativeFrom')
                            if off is not None and off.text:
                                img[ax[-1].lower()] = round(int(off.text) / 12700.0, 1)
                            elif al is not None:
                                img[ax[-1].lower() + 'Align'] = al.text
                images.append(img)
    return runs, images


WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'


def crop_copy(img_dir, name, lt_rb):
    """Word crops a picture on the page (a:srcRect, fractions l t r b): write the cropped copy that Word shows
    (<name>_crop<l>_<t>_<r>_<b>.<ext>, pixels otherwise unchanged) and return its name; the uncropped file is kept.
    Without Pillow the uncropped picture is used."""
    stem, ext = os.path.splitext(name)
    out = '%s_crop%s%s' % (stem, '_'.join(str(int(v * 1000)) for v in lt_rb), ext)
    dst = os.path.join(img_dir, out)
    if os.path.exists(dst):
        return out
    try:
        from PIL import Image
    except ImportError:
        return name
    try:
        im = Image.open(os.path.join(img_dir, name))
        w, h = im.size
        l, t, r, b = lt_rb
        box = (int(round(w * l)), int(round(h * t)), int(round(w * (1 - r))), int(round(h * (1 - b))))
        if box[2] - box[0] < 8 or box[3] - box[1] < 8:
            return name
        c = im.crop(box)
        kw = {'dpi': im.info.get('dpi', (300, 300))}
        if ext.lower() in ('.jpg', '.jpeg'):
            kw['quality'] = 95
            if c.mode not in ('RGB', 'L', 'CMYK'):
                c = c.convert('RGB')
        c.save(dst, **kw)
        return out
    except Exception:
        return name


def text_boxes(p):
    """Text of each Word text box in the paragraph (VML v:textbox or DrawingML wps:txbx), in document order.
    The same text is ALSO inside the paragraph's `text` (unchanged behaviour); this list lets a book's rules cut it out
    (e.g. figure captions typed in floating text boxes). Nested text boxes are reported once, by the outermost box."""
    out = []
    def walk(el):
        for c in el:
            if c.tag == W + 'txbxContent':
                paras = []
                for q in c.iter(W + 'p'):
                    t = ''  # same characters para_runs reads: run text, run tabs (not tab-stop definitions), breaks
                    for r in q.iter(W + 'r'):
                        for x in r:
                            if x.tag == W + 't':
                                t += x.text or ''
                            elif x.tag == W + 'tab':
                                t += '\t'
                            elif x.tag == W + 'br':
                                t += '\n'
                            elif x.tag == W + 'noBreakHyphen':
                                t += '\u2011'
                    paras.append(t)
                out.append({'text': '\n'.join(paras), 'paras': paras})
            else:
                walk(c)
    walk(p)
    return out


def para_info(p, rels, z, img_dir, imgs):
    ppr = p.find(W + 'pPr')
    style = val(ppr, 'pStyle')
    num = None
    if ppr is not None and ppr.find(W + 'numPr') is not None:
        np_ = ppr.find(W + 'numPr')
        num = {'numId': val(np_, 'numId'), 'ilvl': val(np_, 'ilvl')}
    jc = val(ppr, 'jc')
    maths = []
    runs, images = para_runs(p, rels, z, img_dir, imgs, maths)
    text = ''.join(r[0] for r in runs)
    d = {'kind': 'p', 'wstyle': style, 'num': num, 'jc': jc, 'text': text,
         'runs': runs, 'images': images}
    if maths:
        d['math'] = maths  # Word equations (not in `text`): [{at, tex, linear}]
    tb = text_boxes(p)
    if tb:
        d['txbx'] = tb
    return d


def table_info(t, rels, z, img_dir, imgs):
    rows = []
    for tr in t.findall(W + 'tr'):
        trpr = tr.find(W + 'trPr')
        hdr = trpr is not None and trpr.find(W + 'tblHeader') is not None
        cells = []
        for tc in tr.findall(W + 'tc'):
            tcpr = tc.find(W + 'tcPr')
            span = int(val(tcpr, 'gridSpan') or 1)
            vm = None
            if tcpr is not None and tcpr.find(W + 'vMerge') is not None:
                vm = tcpr.find(W + 'vMerge').get(W + 'val', 'continue')
            paras = [para_info(p, rels, z, img_dir, imgs) for p in tc.findall(W + 'p')]
            cells.append({'span': span, 'vmerge': vm, 'paras': paras})
        rows.append({'header': hdr, 'cells': cells})
    grid = [int(g.get(W + 'w')) / 20 for g in t.findall(f'{W}tblGrid/{W}gridCol')]
    return {'kind': 'table', 'grid_pt': grid, 'rows': rows}


def main(src, out):
    img_dir = os.path.join(out, 'images')
    os.makedirs(img_dir, exist_ok=True)
    z = zipfile.ZipFile(src)
    CHAR_STYLES.clear(); CHAR_STYLES.update(load_char_styles(z))
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('word/_rels/document.xml.rels')).iter(PR + 'Relationship')}
    body = ET.fromstring(z.read('word/document.xml')).find(W + 'body')
    blocks, imgs = [], set()
    for el in body:
        if el.tag == W + 'p':
            blocks.append(para_info(el, rels, z, img_dir, imgs))
        elif el.tag == W + 'tbl':
            blocks.append(table_info(el, rels, z, img_dir, imgs))
    for i, b in enumerate(blocks):
        b['id'] = i
    with open(os.path.join(out, 'raw.json'), 'w', encoding='utf8') as f:
        json.dump(blocks, f, ensure_ascii=False, indent=1)
    print(f'{len(blocks)} blocks, {len(imgs)} images -> {out}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

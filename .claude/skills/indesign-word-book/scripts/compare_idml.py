#!/usr/bin/env python3
"""compare_idml.py <editor.idml> <ours.idml> <out.md> [editorLastPara]
Read-only gap analysis between an editor's hand-typeset sample and our build: the main story of each IDML is read
(paragraph style, local overrides, bold/italic runs, inline pictures with their frame size), paragraphs are matched by
their text (moves allowed), and every difference is listed: style, alignment/indents set locally, bold/italic of the
first words (resolved through the paragraph style: a Subhead set bold by its style counts as bold), list marker,
leading tabs (nesting level), figure size, paragraphs only on one side. Paragraphs with no text are never paired by text
(they would match any other empty paragraph). Python 3.8, standard library only.
editorLastPara: last paragraph index of the editor's finished part (the rest of a sample may be raw import)."""
import difflib, re, sys, zipfile
import xml.etree.ElementTree as ET
from collections import Counter


def main_story(idml):
    z = zipfile.ZipFile(idml)
    best, size = None, 0
    for n in z.namelist():
        if n.startswith('Stories/') and z.getinfo(n).file_size > size:
            best, size = n, z.getinfo(n).file_size
    return ET.fromstring(z.read(best))


def para_style_fonts(idml):
    """{paragraph style name: FontStyle} with BasedOn resolved (Resources/Styles.xml)."""
    try:
        x = zipfile.ZipFile(idml).read('Resources/Styles.xml')
    except KeyError:
        return {}
    root = ET.fromstring(x)
    own, base = {}, {}
    for ps in root.iter('ParagraphStyle'):
        n = (ps.get('Self') or '').replace('ParagraphStyle/', '')
        own[n] = ps.get('FontStyle')
        b = ps.find('Properties/BasedOn')
        base[n] = (b.text or '').replace('ParagraphStyle/', '') if b is not None else ''
    out = {}
    for n in own:
        k, seen = n, set()
        while k and own.get(k) is None and k not in seen:
            seen.add(k)
            k = base.get(k)
        out[n] = own.get(k) or ''
    return out


def paras(root, sfont=None):
    st = root.find('Story')
    out, cur = [], None

    def new():
        return {'style': '', 'pov': {}, 'runs': [], 'objs': []}
    for psr in st.findall('ParagraphStyleRange'):
        ps = psr.get('AppliedParagraphStyle', '').replace('ParagraphStyle/', '')
        pov = dict((k, v) for k, v in psr.attrib.items() if k not in ('AppliedParagraphStyle',))
        if cur is None:
            cur = new()
        for csr in psr:
            if csr.tag != 'CharacterStyleRange':
                continue
            fs = csr.get('FontStyle') or (sfont or {}).get(ps, '')
            for el in csr:
                cur['style'], cur['pov'] = ps, pov
                if el.tag == 'Content':
                    cur['runs'].append((el.text or '', fs))
                elif el.tag == 'Br':
                    out.append(cur)
                    cur = new()
                elif el.tag in ('Rectangle', 'Group', 'TextFrame', 'Table'):
                    w = h = None
                    pts = [tuple(map(float, p.get('Anchor').split())) for p in el.iter('PathPointType') if p.get('Anchor')][:4]
                    if pts and el.tag != 'Table':
                        tf = [float(v) for v in (el.get('ItemTransform') or '1 0 0 1 0 0').split()]
                        w = round((max(p[0] for p in pts) - min(p[0] for p in pts)) * abs(tf[0]))
                        h = round((max(p[1] for p in pts) - min(p[1] for p in pts)) * abs(tf[3]))
                    lk = el.find('.//Link')
                    out_name = lk.get('LinkResourceURI', '').split('/')[-1] if lk is not None else el.tag
                    cur['objs'].append((re.sub(r'^u\d\d_', '', out_name), w, h))
                    cur['runs'].append(('￼', fs))
    if cur and (cur['runs'] or cur['objs']):
        out.append(cur)
    return out


def key(p, i=0):
    t = ''.join(r[0] for r in p['runs'])
    t = re.sub(r'[\s\ufffc\u2028\u2022\u25ba\u25aa\uf0b7\xa0]+', ' ', t).strip().lower()
    return t[:80] if t else '\x00empty%d' % i  # empty paragraphs (picture / table anchors) are never paired by text


def marks(p):
    """Bold/italic of the first visible words (e.g. 'B' bold run-in, 'BI' bold italic, 'r' regular)."""
    out = []
    for t, fs in p['runs']:
        if not t.strip() or t == '￼':
            continue
        m = ('B' if 'Bold' in fs else '') + ('I' if 'Italic' in fs else '') or 'r'
        if not out or out[-1] != m:
            out.append(m)
        if len(out) >= 3:
            break
    return '/'.join(out)


def marker(p):
    t = ''.join(r[0] for r in p['runs']).lstrip('\t ')
    m = re.match(r'^(\(?[0-9ivxa-z]{1,4}[.)]|[•►▪➢o])\s', t)
    return m.group(1) if m else ''


def lead_tabs(p):
    t = ''.join(r[0] for r in p['runs'])
    return len(t) - len(t.lstrip('\t'))


def main(a, b, outp, last=None):
    A, B = paras(main_story(a), para_style_fonts(a)), paras(main_story(b), para_style_fonts(b))
    if last:
        A = A[:int(last) + 1]
    ka, kb = [key(p, i) for i, p in enumerate(A)], [key(p, -1 - j) for j, p in enumerate(B)]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    rows, style_diff, mark_diff, mk_diff, fig_rows, tab_diff = [], Counter(), 0, 0, [], 0
    only_a, only_b = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            pairs = list(zip(range(i1, i2), range(j1, j2)))
        else:
            pairs = []
            for i in range(i1, i2):
                if not ka[i].startswith('\x00'):
                    only_a.append(i)
            for j in range(j1, j2):
                if not kb[j].startswith('\x00'):
                    only_b.append(j)
        for i, j in pairs:
            pa, pb = A[i], B[j]
            d = []
            if pa['style'] != pb['style']:
                d.append('style %s -> ours %s' % (pa['style'], pb['style']))
                style_diff[(pa['style'], pb['style'])] += 1
            if marks(pa) != marks(pb) and not ka[i].startswith('\x00'):
                d.append('bold/italic %s -> ours %s' % (marks(pa), marks(pb)))
                mark_diff += 1
            if lead_tabs(pa) != lead_tabs(pb):
                d.append('leading tabs %d -> ours %d' % (lead_tabs(pa), lead_tabs(pb)))
                tab_diff += 1
            if marker(pa) != marker(pb):
                d.append('marker "%s" -> ours "%s"' % (marker(pa), marker(pb)))
                mk_diff += 1
            ja, jb = pa['pov'].get('Justification'), pb['pov'].get('Justification')
            if ja != jb and (ja or jb):
                d.append('local alignment %s -> ours %s' % (ja, jb))
            if d:
                rows.append('| %d | %d | %s | %s |' % (i, j, ka[i][:60].replace('|', '/'), '; '.join(d)))
    # figures: by file name
    fa = dict((o[0], (o[1], o[2])) for p in A for o in p['objs'] if o[1])
    fb = dict((o[0], (o[1], o[2])) for p in B for o in p['objs'] if o[1])
    for n in sorted(set(fa) | set(fb), key=lambda s: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', s)]):
        wa, wb = fa.get(n), fb.get(n)
        if wa and wb:
            fig_rows.append('| %s | %dx%d | %dx%d | %+d%% |' % (n, wa[0], wa[1], wb[0], wb[1], round(100.0 * (wb[0] - wa[0]) / max(1, wa[0]))))
        else:
            fig_rows.append('| %s | %s | %s | only one side |' % (n, '%dx%d' % wa if wa else '-', '%dx%d' % wb if wb else '-'))
    with open(outp, 'w', encoding='utf8') as f:
        f.write('# Editor sample vs our build\n\nEditor paragraphs %d, ours %d; matched by text %d.\n\n' % (len(A), len(B), sum(1 for op in sm.get_opcodes() if op[0] == 'equal' for _ in range(op[2] - op[1]))))
        f.write('## Style differences (editor -> ours, count)\n\n')
        for (x, y), c in style_diff.most_common():
            f.write('- %s -> %s: %d\n' % (x, y, c))
        f.write('\nBold/italic differences: %d; list marker differences: %d; leading-tab (nesting) differences: %d\n\n' % (mark_diff, mk_diff, tab_diff))
        f.write('## Paragraph differences\n\n| ed# | our# | text | difference |\n|---|---|---|---|\n' + '\n'.join(rows) + '\n\n')
        f.write('## Only in the editor\'s file (%d)\n\n' % len(only_a) + '\n'.join('- %d %s: %s' % (i, A[i]['style'], ka[i][:90]) for i in only_a) + '\n\n')
        f.write('## Only in ours (%d)\n\n' % len(only_b) + '\n'.join('- %d %s: %s' % (j, B[j]['style'], kb[j][:90]) for j in only_b) + '\n\n')
        f.write('## Figures (frame w x h, pt)\n\n| file | editor | ours | width |\n|---|---|---|---|\n' + '\n'.join(fig_rows) + '\n')
    print('compare: editor %d paras, ours %d; style diffs %d, bold/italic %d, markers %d, only-editor %d, only-ours %d -> %s' % (
        len(A), len(B), sum(style_diff.values()), mark_diff, mk_diff, len(only_a), len(only_b), outp))


if __name__ == '__main__':
    main(*sys.argv[1:])

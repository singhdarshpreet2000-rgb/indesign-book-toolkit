#!/usr/bin/env python3
"""wordbook.py - Word (.docx) -> NEW InDesign chapter in the house style of a finished InDesign file.

  python3 wordbook.py init  <job> <book.docx> <styleSource.indd>   # work/<job>/config.json + parse + unit list
  python3 wordbook.py units <config.json>                           # list units/chapters found in the Word file
  python3 wordbook.py prep  <config.json> <N>                       # classify unit N -> work/<job>/uNN_content.json (dry run)
  python3 wordbook.py build <config.json> <N>                       # prep + InDesign build + verify + preflight
  python3 wordbook.py verify <config.json> <N>                      # word-for-word check of the last build
Prints RESULT: PASS (exit 0) or RESULT: FAIL (exit 1). Python 3.8 compatible. The .docx and the style source are only read.
"""
import difflib, json, os, re, shutil, struct, subprocess, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(HERE))
PARSE = os.path.join(SKILLS, 'indesign-chapter', 'scripts', 'parse_docx.py')
JSX = os.path.join(SKILLS, 'indesign-chapter', 'scripts', 'jsx.py')
ROOT = os.getcwd()


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def save(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=True, indent=1)


def deep_merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def config(path):
    base = load(os.path.join(HERE, 'config.example.json'))
    cfg = deep_merge(base, load(path))
    cfg['_path'] = os.path.abspath(path)
    return cfg


PUA_GLYPHS = {'\uf0d8': '\u25ba', '\uf0b7': '\u2022', '\uf0a7': '\u25aa', '\uf0fc': '\u2713', '\uf0e0': '\u2192'}  # Wingdings/Symbol private-use -> Unicode


def _map_pua(o):
    if isinstance(o, str):
        for a, b in PUA_GLYPHS.items():
            if a in o:
                o = o.replace(a, b)
        return o
    if isinstance(o, list):
        return [_map_pua(v) for v in o]
    if isinstance(o, dict):
        return dict((k, _map_pua(v)) for k, v in o.items())
    return o


# ---------------------------------------------------------------- book options added for "Handbook of Agricultural Engineering"
EQ_MARK = '\ue000'  # placeholder for a Word equation picture (build_chapter.jsx places the picture there; a leftover mark fails verify)


def with_eq_marks(x):
    """Block with a U+FFFC placeholder (runs too) at each Word equation's position (parse_docx 'math' offsets)."""
    ms = x.get('math') or []
    if not ms:
        return x
    runs, out, pos, k = x.get('runs') or [], [], 0, 0
    order = sorted(range(len(ms)), key=lambda i: ms[i]['at'])
    for r in runs:
        t, r0 = r[0], pos
        cut = 0
        while k < len(order) and ms[order[k]]['at'] <= r0 + len(t) and (ms[order[k]]['at'] < r0 + len(t) or r is runs[-1]):
            a = ms[order[k]]['at'] - r0
            if a > cut:
                out.append([t[cut:a]] + list(r[1:]))
            out.append([EQ_MARK, False, False, False, False])
            cut = a
            k += 1
        if cut < len(t):
            out.append([t[cut:]] + list(r[1:]))
        pos += len(t)
    while k < len(order):
        out.append([EQ_MARK, False, False, False, False])
        k += 1
    return dict(x, runs=out, text=''.join(r[0] for r in out), eqs=[ms[i] for i in order])


def typed_fractions(cfg, B, u):
    """equations.typedFractions: the author built a fraction from three paragraphs - numerator line, 'label = -------'
    line, denominator line. Returns {bi: replacement block or None (dropped)}: the label line gets one stacked fraction
    picture after its '=', the numerator / denominator paragraphs are dropped (their words are in the picture)."""
    if not (cfg.get('equations') or {}).get('typedFractions'):
        return {}
    out = {}
    def short(i):
        if i < u['start'] or i > u['end'] or B[i]['kind'] != 'p' or B[i].get('images') or B[i].get('math'):
            return None
        t = B[i]['text'].strip(' \t\u00a0')
        return t if 0 < len(t) <= 40 and '-----' not in t else None
    def tx(s0):
        s0 = re.sub(r'\s+', ' ', s0.replace('\u2212', '-').replace('\u00a0', ' ')).strip()
        parts = re.split(r'([A-Za-z]{2,})', s0)  # words first, symbols after (else "\\times" became a word)
        t0 = ''.join('\\mathrm{' + p0 + '}' if re.match(r'^[A-Za-z]{2,}$', p0) else p0.replace(' ', '') for p0 in parts)
        return t0.replace('\u00d7', '\\times ')
    for i in range(u['start'] + 1, u['end']):
        x = B[i]
        if x['kind'] != 'p' or x.get('images'):
            continue
        m = re.match(r'^(.*=)[ \t\u00a0]*-{6,}[ \t\u00a0]*$', x['text'])
        if not m:
            continue
        num, den = short(i - 1), short(i + 1)
        if not (num and den):
            continue
        lab = m.group(1)
        runs = replace_span(x['runs'], len(lab), len(x['text']), ' ' + EQ_MARK)
        out[i] = dict(x, text=lab + ' ' + EQ_MARK, runs=runs, eqs=[{'tex': '\\dfrac{' + tx(num) + '}{' + tx(den) + '}', 'linear': num + '/' + den, 'file': None}],
                      typedFrac=(num, den))
        out[i - 1] = None
        out[i + 1] = None
    return out


verify_mode = [False]  # set while cmd_verify runs: picture equations carry no words


def pic_text(cfg, p):
    """equations.pictureText {image file: runs}: an equation the author pasted as a PICTURE, typed out as live text (added
    text, logged; verify expects it). The picture is dropped, the text goes where the picture sat."""
    PT = (cfg.get('equations') or {}).get('pictureText') or {}
    ims = p.get('images') or []
    hit = [im for im in ims if (im['file'] if isinstance(im, dict) else im) in PT]
    if not hit:
        return p
    runs = [list(r) for r in (p.get('runs') or [])]
    PX = (cfg.get('equations') or {}).get('pictureTex') if (cfg.get('equations') or {}).get('fractionPictures') else None
    pics = []
    for im in sorted(hit, key=lambda i: -(i.get('at', 0) if isinstance(i, dict) else 0)):  # from the back: offsets stay valid
        fn = im['file'] if isinstance(im, dict) else im
        if PX and fn in PX:  # fraction / root / sum: re-rendered from markup as a crisp picture (no words for verify)
            eq = []
            lines = PX[fn] if isinstance(PX[fn], list) else [PX[fn]]
            for li, tx in enumerate(lines):
                if li:
                    eq.append(['\n', False, False, False, False])
                eq.append([EQ_MARK if not verify_mode[0] else ' ', False, False, False, False])
                pics.insert(li, {'tex': tx, 'linear': '', 'file': None})
        else:
            eq = [list(r) for r in PT[fn]]
        at = im.get('at', 0) if isinstance(im, dict) else 0
        t = ''.join(r[0] for r in runs)
        pre = ' ' if at > 0 and t[at - 1:at] not in ('', ' ', '\t', '\n', '(') else ''
        post = ' ' if t[at:at + 1] not in ('', ' ', '\t', '.', ',', ';', ')') else ''
        if pre:
            eq = [[pre, False, False, False, False]] + eq
        if post:
            eq = eq + [[post, False, False, False, False]]
        runs = replace_span(runs, at, at, '\ue001')  # marker, then the marker run is swapped for the equation runs
        out = []
        for r in runs:
            if '\ue001' in r[0]:
                a0, b0 = r[0].split('\ue001', 1)
                if a0:
                    out.append([a0] + r[1:])
                out += eq
                if b0:
                    out.append([b0] + r[1:])
            else:
                out.append(r)
        runs = out
    d = dict(p, runs=runs, text=''.join(r[0] for r in runs), images=[im for im in ims if im not in hit], eqText=True, picText=True)
    if pics and not verify_mode[0]:
        d['eqs'] = (p.get('eqs') or []) + pics
    return d


_EQR = [None]


def eq_text_runs(B, m, stacked=False):
    """equations.mode 'text': a Word equation as live formatted text runs (omml.to_runs) - words the equation editor ran
    together are split with the manuscript's vocabulary (logged). Returns (runs, [(old, new)])."""
    if _EQR[0] is None:
        sys.path.insert(0, HERE)
        import eqrender
        eqrender.set_vocab([b.get('text', '') for b in B if b.get('kind') == 'p'])
        _EQR[0] = eqrender
    out, ch = [], []
    def sp(mm):
        w = mm.group(0)
        w2 = _EQR[0].split_word(w)
        if w2 != w:
            ch.append((w, w2))
        return w2
    def fix(rs):
        o = []
        for r in rs:
            t = r[0] if r[2] else re.sub(r'[A-Za-z]{7,}', sp, r[0])
            o.append([t] + [bool(v) for v in r[1:5]])
        return o
    src = (m.get('sruns') if stacked and m.get('sruns') else m.get('runs')) or [[m.get('linear', ''), False, False, False, False]]
    for r in src:
        if len(r) > 5 and isinstance(r[5], dict):  # stacked fraction: marker + its parts
            fr = r[5]
            out.append(['\ue003', False, False, False, False, {'num': fix(fr['num']), 'den': fix(fr['den']),
                                                                  'lin': re.sub(r'[A-Za-z]{7,}', lambda mm: _EQR[0].split_word(mm.group(0)), fr['lin'])}])
        else:
            out += fix([r])
    return out, ch


def has_fraction(m):
    return '\\dfrac' in (m.get('tex') or '') or '\\frac' in (m.get('tex') or '') or '\\sqrt' in (m.get('tex') or '')


def with_eq_text(B, x, stacked=False, fracpics=False, verify=False):
    """Block with each Word equation inserted as text at its position (runs too). Returns (block, word splits)."""
    ms = x.get('math') or []
    if not ms:
        return x, []
    order = sorted(ms, key=lambda m: m['at'])
    runs, out, pos, k, changes = x.get('runs') or [], [], 0, 0, []
    pics = []
    def put(m):
        if fracpics and has_fraction(m):  # equations.fractionPictures: stacked fractions as crisp vector pictures
            if not verify:
                out.append([EQ_MARK, False, False, False, False])
                pics.append(m)
            else:
                out.append([' ', False, False, False, False])  # an inline picture separates words in the output text too
            return
        r2, ch = eq_text_runs(B, m, stacked)
        changes.extend(ch)
        prev = ''.join(r[0] for r in out).replace(EQ_MARK, '')[-1:]  # an equation picture before it is not a word: same spacing in build and verify
        if r2 and prev and not prev.isspace() and prev not in '(=' and r2[0][0][:1].isalnum():
            r2 = [[' ' + r2[0][0]] + list(r2[0][1:])] + r2[1:]  # equation right after a word: one space (layout only)
        # a binary minus split across Word runs: ")-T" -> ") - T"
        t2 = ''.join(r[0] for r in r2)
        if re.search(r'[\w)]-[A-Za-z(]', t2):
            r2 = [[re.sub(r'(?<=[\w)])-(?=[A-Za-z(])', ' - ', r[0])] + list(r[1:]) if not (r[3] or r[4]) else r for r in r2]
            for k0 in range(1, len(r2)):
                if r2[k0][0].startswith('-') and r2[k0 - 1][0][-1:] in ')abcdefghijklmnopqrstuvwxyz0123456789' and not (r2[k0][3] or r2[k0][4]):
                    r2[k0][0] = ' - ' + r2[k0][0][1:].lstrip()
        out.extend(r2)
    for r in runs:
        t, r0, cut = r[0], pos, 0
        while k < len(order) and order[k]['at'] < r0 + len(t):
            a = order[k]['at'] - r0
            if a > cut:
                out.append([t[cut:a]] + list(r[1:]))
            put(order[k]); cut = a; k += 1
        if cut < len(t):
            out.append([t[cut:]] + list(r[1:]))
        pos += len(t)
    while k < len(order):
        put(order[k]); k += 1
    y = dict(x, runs=out, text=''.join(r[0] for r in out), eqText=True)
    if pics:
        y['eqs'] = (x.get('eqs') or []) + pics
    return y, changes


def txbx_cuts(cfg, x):
    """figures.txbxCaptions: Word text boxes glued into a paragraph. Caption boxes ("Fig. 1.1.1 Parts of MB plough",
    one box may hold two captions) are cut out and returned as captions; other short boxes (picture labels) are cut
    out when figures.txbxDropLabels. Same answer for classify and verify. Returns (block, captions, dropped)."""
    F = cfg['figures']
    if not F.get('txbxCaptions') or x['kind'] != 'p':
        return x, [], []
    cap_re = re.compile(F.get('txbxCaptionPattern') or r'^\s*(Fig(ure)?\.?\s*)?\d+(\.\d+)+')
    # two captions typed side by side in one box are separated by a wide gap (3+ spaces / tab); "A & Fig. B" = one caption
    split_re = re.compile(F.get('txbxCaptionSplit') or r'(?:\s{3,}|\t+)(?=Fig(?:ure)?\.?\s*\d)')
    caps, dropped = [], []
    for tb in x.get('txbx') or []:
        whole = ''.join(tb['paras'])
        if not whole.strip():
            continue
        y = None
        for cand in [whole] + [p0 for p0 in tb['paras'] if p0.strip()]:
            if cand in x['text']:
                y = cut_label(x, cand) if cand == whole else None
                break
        if y is None and whole not in x['text']:  # box text not found as one piece: cut paragraph by paragraph
            y = x
            for p0 in tb['paras']:
                if p0.strip() and p0 in y['text']:
                    y = cut_label(y, p0)
        elif y is None:
            y = cut_label(x, whole)
        flat = re.sub(r'\s+', ' ', whole.replace('\t', ' ')).strip()
        if cap_re.match(flat):
            x = y
            for p0 in tb['paras']:
                if not p0.strip():
                    continue
                for c in split_re.split(p0):
                    c = re.sub(r'\s+', ' ', c).strip()
                    if c and cap_re.match(c):
                        caps.append(c)
                    elif c and caps:
                        caps[-1] += ' ' + c  # second line of a caption typed as its own box paragraph
                    elif c:
                        caps.append(c)
        elif F.get('txbxDropLabels') and len(flat) <= int(F.get('txbxLabelMaxChars', 60)) and not re.match(cfg['patterns']['tableCaption'], flat) \
                and not re.match(r'^\s*Table\s*\d', flat):  # a table caption typed in a text box stays in the text
            x = y
            dropped.append(flat)
    # a caption typed at the END of a body paragraph after a wide run of spaces (the picture floats beside it)
    m = re.search(r'[ \t\u00a0]{8,}((?:Fig(?:ure)?\.?\s*)\d+(?:\.\d+)+\s*[:.]?\s*\S.{0,150})$', x['text'])
    if m and cap_re.match(m.group(1)):
        tail = x['text'][m.start():]
        x = cut_label(x, tail)
        caps.append(re.sub(r'\s+', ' ', m.group(1)).strip())
    return x, caps, dropped


def text_rule(cfg, x, t):
    """textRules (book config): [{re, s, allBold?, notAllBold?, maxLen?, bold?, joinNext?, tabMarker?}] - the first rule
    whose pattern matches the paragraph text sets its class (H1, H2, BODY, NUMLIST, NUMLIST2 ...)."""
    rs = [r for r in x.get('runs') or [] if r[0].strip()]
    all_bold = bool(rs) and all(r[1] for r in rs)
    for rule in cfg.get('textRules') or []:
        if not re.match(rule['re'], t):
            continue
        if rule.get('allBold') and not all_bold:
            continue
        if rule.get('notAllBold') and all_bold:
            continue
        if rule.get('maxLen') and len(t.strip()) > rule['maxLen']:
            continue
        return rule
    return None


def strip_runs(runs):
    """Leading/trailing white space of a paragraph removed (Word layout tabs/spaces), runs follow."""
    out = [list(r) for r in runs]
    while out and not out[0][0].strip():
        out.pop(0)
    if out:
        out[0][0] = out[0][0].lstrip()
    while out and not out[-1][0].strip():
        out.pop()
    if out:
        out[-1][0] = out[-1][0].rstrip()
    return out


def replace_span(runs, a, b, new):
    """Characters a..b-1 of the paragraph replaced by `new` (a == b: insertion), formatted like the character at a
    (or the one before it). Character-level, so run boundaries never lose an insertion."""
    chars = [(c, list(r[1:])) for r in runs for c in r[0]]
    if chars:
        fmt = chars[a][1] if a < len(chars) else chars[-1][1]
    else:
        fmt = [False, False, False, False]
    chars = chars[:a] + [(c, fmt) for c in new] + chars[b:]
    out = []
    for c, f in chars:
        if out and out[-1][1:] == f:
            out[-1][0] += c
        else:
            out.append([c] + list(f))
    return out


def tab_marker(runs, pattern):
    """'1) M B plough' -> '1)<TAB>M B plough': the white space after a typed list marker (group 1) becomes one tab."""
    t = ''.join(r[0] for r in runs)
    m = re.match(pattern, t)
    if not m:
        return runs
    a = m.end(1)
    b = a + len(re.match(r'[ \t ]*', t[a:]).group(0))
    if b == a:  # "(iv)Fuel:" typed without a space: no tab invented (author text kept)
        return runs
    return replace_span(runs, a, b, '\t')


def write_eq_list(cfg, n, res, B=None):
    """<outDir>/Equations/Chapter NN equations.md: every Word equation of the chapter, as set (live text, or linked
    picture), with its plain text and LaTeX - for the publisher to find it and, if wanted, set it in MathType."""
    rows = []
    u = unit_of(cfg, n)
    B = B or blocks(cfg)
    for bi in range(u['start'], u['end'] + 1):
        x = B[bi]
        paras = [x] if x['kind'] == 'p' else [p for r in x['rows'] for c in r['cells'] for p in c['paras']]
        for p in paras:
            for m in p.get('math') or []:
                r2, _ = eq_text_runs(B, m)
                rows.append((bi, 'table cell' if x['kind'] == 'table' else 'text', ''.join(r[0] for r in r2), m.get('tex', '')))
    if not rows:
        return
    d = os.path.join(cfg['outDir'], 'Equations')
    os.makedirs(d, exist_ok=True)
    live = (cfg.get('equations') or {}).get('mode') == 'text'
    with open(os.path.join(d, '%s %02d equations.md' % (cfg['fileWord'], n)), 'w', encoding='utf-8') as f:
        f.write('# %s %d - equations (%d)\n\n' % (cfg['fileWord'], n, len(rows)))
        f.write(('All equations are LIVE TEXT in the InDesign file (italic variables, real sub/superscripts, fractions written '
                 'with "/"): edit them like any text. To set one in MathType instead, type it from the "as set" column '
                 '(newer MathType versions also accept the LaTeX), place the MathType object and delete the text.\n\n')
                if live else 'Equations are linked pictures in Links/; replace with MathType versions under the same name.\n\n')
        f.write('| Word block | where | as set in the book | LaTeX |\n|---|---|---|---|\n')
        for bi, where, txt, tx in rows:
            f.write('| %s | %s | %s | `%s` |\n' % (bi, where, txt.replace('|', '/').replace('\n', ' / '), (tx or '').replace('|', '\\|')))


def jpeg_or_png_size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def plan_fig_groups(cfg, B, u):
    """figures.txbxCaptions: pair caption text boxes with pictures. Each caption box takes the unclaimed pictures anchored
    within `groupWindow` blocks before it (none: the next picture within 3 blocks after it). A group has one caption per
    picture ('each', sorted by figure number) or one caption for all ('one'). Neighbouring single-picture groups whose
    widths fit the column are set side by side (figures.pairSideBySide). Returns {bi_after: [group]}, {bi: set(files)}."""
    F = cfg['figures']
    D = int(F.get('groupWindow', 10))
    col = F.get('maxWidth') or 360
    gap = F.get('partGap') or 14
    sc = F.get('naturalScale') or 1.0
    pics, capboxes = [], []
    for bi in range(u['start'], u['end'] + 1):
        x = B[bi]
        if skip_block(cfg, u, bi, x) or x['kind'] != 'p':
            continue
        for im in x['images']:
            pics.append({'bi': bi, 'file': im['file'], 'w': im.get('w_pt'), 'h': im.get('h_pt'), 'claimed': False,
                         'x': im.get('h') if im.get('hRel') in ('column', 'margin', 'page') else None})  # Word left offset
        y, caps, _ = txbx_cuts(cfg, x)
        if caps:
            capboxes.append((bi, caps))
    # claim pictures for each caption box, by priority (the author's text box can sit before or after its picture):
    # A same paragraph, B the 1-2 paragraphs right before it (with no caption box of their own), C earlier in the window,
    # D up to 3 paragraphs after it (skipping paragraphs that have their own caption box)
    capblocks = set(bi for bi, _ in capboxes)
    claim = [[] for _ in capboxes]
    def free(pred):
        return [p for p in pics if not p['claimed'] and pred(p)]
    for k, (bi, caps) in enumerate(capboxes):  # A
        w0 = free(lambda p: p['bi'] == bi)
        for p in w0:
            p['claimed'] = True
        claim[k] = w0
    for k, (bi, caps) in enumerate(capboxes):  # B
        if claim[k]:
            continue
        w0 = free(lambda p: p['bi'] in (bi - 1, bi - 2) and p['bi'] not in capblocks and not any(q in capblocks for q in range(p['bi'] + 1, bi)))
        for p in w0:
            p['claimed'] = True
        claim[k] = w0
    for k, (bi, caps) in enumerate(capboxes):  # C
        if claim[k]:
            continue
        prevb = capboxes[k - 1][0] if k else u['start'] - 1
        w0 = free(lambda p: max(prevb, bi - D) < p['bi'] <= bi)
        for p in w0:
            p['claimed'] = True
        claim[k] = w0
    for k, (bi, caps) in enumerate(capboxes):  # D
        if claim[k]:
            continue
        w0 = free(lambda p: bi < p['bi'] <= bi + 3 and p['bi'] not in capblocks)[:len(caps)]
        for p in w0:
            p['claimed'] = True
        claim[k] = w0
    groups = []
    def capnum(c):
        m = re.search(r'(\d+(?:\.\d+)+)', c)
        return [int(v) for v in m.group(1).split('.')] if m else [999]
    for k, (bi, caps) in enumerate(capboxes):
        win = claim[k]
        if not win:
            groups.append({'pics': [], 'caps': caps, 'at': bi, 'mode': 'one'})
            continue
        caps2 = sorted(caps, key=capnum) if len(caps) == len(win) else caps
        if len(win) > 1 and all(p.get('x') is not None for p in win):
            win = sorted(win, key=lambda p: p['x'])  # Word's left-to-right order (anchors in a paragraph can be out of order)
        at = bi
        nid = (B[bi].get('num') or {}).get('numId')
        while nid and at + 1 <= u['end'] and (B[at + 1].get('num') or {}).get('numId') == nid:  # caption inside a list: after the list
            at += 1
        mk = typed_marker_kind(txbx_cuts(cfg, B[bi])[0].get('text') or '')
        while mk and at + 1 <= u['end'] and typed_marker_kind(txbx_cuts(cfg, B[at + 1])[0].get('text') or '') == mk:  # typed a) b) c) list: after it
            at += 1
        groups.append({'pics': win, 'caps': caps2, 'at': max(at, max(p['bi'] for p in win)), 'mode': 'each' if len(caps) == len(win) else 'one'})
    # a caption box one block after a picture group whose pictures outnumber its captions: it belongs to that group
    k = 1
    while k < len(groups):
        g0, g = groups[k - 1], groups[k]
        if not g['pics'] and g0['pics'] and len(g0['pics']) == len(g0['caps']) + len(g['caps']) and g['at'] - g0['at'] <= 3:
            capsm = sorted(g0['caps'] + g['caps'], key=lambda c: [int(v) for v in (re.search(r'(\d+(?:\.\d+)+)', c) or re.search('(9)', '9')).group(1).split('.')])
            groups[k - 1] = dict(g0, caps=capsm, mode='each', at=max(g0['at'], g['at']))
            del groups[k]
            continue
        k += 1
    # neighbouring single-picture groups side by side when they fit (editor: Fig 1.1.1 + 1.1.2)
    if F.get('pairSideBySide', True):
        k = 0
        while k + 1 < len(groups):
            g1, g2 = groups[k], groups[k + 1]
            if len(g1['pics']) == 1 and len(g2['pics']) == 1 and len(g1['caps']) == 1 and len(g2['caps']) == 1 \
                    and g2['at'] - g1['at'] <= int(F.get('pairWindow', 12)) \
                    and (g1['pics'][0]['w'] or col) * sc + (g2['pics'][0]['w'] or col) * sc + gap <= col \
                    and not any(re.match(cfg['textRules'][0]['re'], B[q].get('text') or '') for q in range(g1['at'] + 1, g2['at'] + 1) if cfg.get('textRules')):
                groups[k] = {'pics': g1['pics'] + g2['pics'], 'caps': g1['caps'] + g2['caps'], 'at': g2['at'], 'mode': 'each'}
                del groups[k + 1]
            k += 1
    for g in groups:  # rows: as many pictures per row as fit the column
        rows, row, rw = [], [], 0
        tol = float(F.get('rowShrink', 0.8)) if g.get('mode') == 'one' else 1.0  # one caption for all: may shrink to stay in one row
        for p in g['pics']:
            w = (p['w'] or col) * sc * tol
            if row and (rw + gap + w > col or len(row) >= int(F.get('maxPerRow', 3))):
                rows.append(row); row, rw = [], 0
            row.append(p); rw += (gap if rw else 0) + w
        if row:
            rows.append(row)
        g['rows'] = rows
    for g in groups:  # small picture floated at the right in Word: set flush right with text wrap (editor's Ch 1)
        if F.get('wrap') and len(g['pics']) == 1 and len(g['caps']) <= 1 and wrap_ok(F, g['pics'][0]):
            g['wrap'] = True
            g['at'] = g['pics'][0]['bi'] - 1  # anchored in the text that sat beside the picture in Word
    emit, claimed = {}, {}
    for g in groups:
        emit.setdefault(g['at'], []).append(g)
        for p in g['pics']:
            claimed.setdefault(p['bi'], set()).add(p['file'])
    return emit, claimed


GREEK_LC = 'αβγδεζηθικλμνξοπρςστυφχψω'
GREEK_UC = 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡϴΣΤΥΦΧΨΩ'


def math_alpha(ch):
    """Unicode mathematical alphanumeric (italic/bold-italic Latin, italic Greek, bold) -> (plain char, bold, italic) or None."""
    o = ord(ch)
    for base, b, i in ((0x1D400, True, False), (0x1D434, False, True), (0x1D468, True, True)):
        if base <= o < base + 52:
            k = o - base
            if base == 0x1D434 and k == 33:
                return None
            return (chr(65 + k) if k < 26 else chr(97 + k - 26)), b, i
    if o == 0x210E:
        return 'h', False, True
    if 0x1D6E2 <= o < 0x1D6E2 + 25:
        return GREEK_UC[o - 0x1D6E2], False, True
    if 0x1D6FC <= o < 0x1D6FC + 25:
        return GREEK_LC[o - 0x1D6FC], False, True
    if 0x1D7CE <= o <= 0x1D7FF:
        return str((o - 0x1D7CE) % 10), False, False
    return None


def math_alpha_runs(runs):
    out, n = [], 0
    for r in runs:
        buf, cur = '', None
        for ch in r[0]:
            m = math_alpha(ch)
            fmt = (bool(r[1]) or (m[1] if m else False), bool(r[2]) or (m[2] if m else False))
            c2 = m[0] if m else ch
            if m:
                n += 1
            if cur is not None and fmt != cur:
                out.append([buf, cur[0], cur[1]] + list(r[3:]))
                buf = ''
            cur = fmt
            buf += c2
        if buf:
            out.append([buf, cur[0], cur[1]] + list(r[3:]))
    return out, n


def typed_marker_kind(t):
    """Kind of a typed list marker at the start of a paragraph: 'a)' letters, 'i)' roman, '1)' / '1.' numbers, or None."""
    m = re.match(r'^\s*(\(?)([ivx]{1,4}|[a-z]|\d{1,2})([.)])\s', t)
    if not m:
        return None
    k = 'roman' if re.match(r'^[ivx]+$', m.group(2)) and m.group(2) not in ('i', 'v', 'x') or m.group(2) in ('ii', 'iii') else ('num' if m.group(2).isdigit() else 'letter')
    return k + m.group(1) + m.group(3)


def wrap_ok(F, p):
    """figures.wrap: a picture at most wrapMaxWidth wide (at the editor's size) that Word floats at the right of the column."""
    W = F['wrap'] if isinstance(F.get('wrap'), dict) else {}
    w = (p.get('w') or 999) * (F.get('naturalScale') or 1.0)
    return w <= W.get('maxWidth', 172) and p.get('x') is not None and p['x'] >= W.get('minX', 150) and (p.get('h') or 999) <= W.get('maxHeight', 230)


def group_items(cfg, g):
    """FIGURE / FIGCAP items of one picture group (rows of parts side by side; captions under each or one under all)."""
    items, caps = [], list(g['caps'])
    capr = lambda c: [[c, False, False, False, False]]
    for ri, row in enumerate(g['rows']):
        it = {'s': 'FIGURE', 'file': row[0]['file'], 'w': row[0]['w'], 'h': row[0]['h'], 'group': True}
        if g.get('wrap'):
            it['wrap'] = True
        if len(row) > 1:
            it['parts'] = [{'file': p['file'], 'w': p['w'], 'h': p['h']} for p in row]
        items.append(it)
        if g['mode'] == 'each':
            cs = caps[:len(row)]
            del caps[:len(row)]
            if len(cs) == 1:
                items.append(dict({'s': 'FIGCAP', 'text': cs[0], 'runs': capr(cs[0])}, **({'wrapCap': True} if g.get('wrap') else {})))
            elif cs:
                items.append({'s': 'FIGCAP', 'text': '\t'.join(cs), 'runs': capr('\t'.join(cs)), 'capCols': len(cs)})
    if g['mode'] != 'each' or caps:
        for c in caps:
            items.append({'s': 'FIGCAP', 'text': c, 'runs': capr(c)})
    return items


def blocks(cfg):
    raw = os.path.join(cfg['workDir'], 'parse', 'raw.json')
    if not os.path.exists(raw):
        run_parse(cfg)
    return _map_pua(load(raw))  # symbol-font characters the body font lacks (boxes in print) -> real Unicode glyphs


def run_parse(cfg):
    out = os.path.join(cfg['workDir'], 'parse')
    r = subprocess.run([sys.executable, PARSE, cfg['docx'], out], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode:
        sys.exit('ERROR parse_docx failed')


def table_paras(t):
    return [p for r in t['rows'] for c in r['cells'] for p in c['paras']]


def image_table(cfg, fname):
    """figures.asTableDir: a picture of a table typed out as <dir>/<image file stem>.json (caption, headerRows, rows, notes).
    The picture is replaced by a real table in the book's table style. Returns the loaded spec or None."""
    d = cfg['figures'].get('asTableDir')
    if not d:
        return None
    p = os.path.join(cfg['workDir'], d, os.path.splitext(fname)[0] + '.json')
    return load(p) if os.path.exists(p) else None


def image_table_cell_text(spec, c):
    """Cell text as set: thousands groups joined by a no-break space ("80 732" never wraps), footnote mark appended."""
    c = c if isinstance(c, dict) else {'t': c}
    t = str(c.get('t', ''))
    if spec.get('noBreakNumbers', True):
        t = re.sub(r'(?<=\d) (?=\d{3}(?!\d))', '\u00a0', t)
    return t, c


def image_table_items(spec):
    """Items (TABCAP?, TABLE) for a typed-out table picture. Cells are strings or {'t','span','b','i','sup'}.
    Spec options: headerRows, caption (+captionSup), notes (set as the table's last row, spanning all columns, so they stay
    with the table on a rotated page), widths (column weights), upright (never rotate), italic {'cols': [..], 'afterComma': bool}
    (body cells of those columns italic, or only the part after the first ", " - Latin names after common names)."""
    nh = spec.get('headerRows') or 0
    itc = spec.get('italic') or {}
    rows, ncol = [], 0
    for r, row in enumerate(spec['rows']):
        cells = []
        for k, c0 in enumerate(row):
            t, c = image_table_cell_text(spec, c0)
            b, i = bool(c.get('b')), bool(c.get('i'))
            paras = []
            for q in t.split('\n'):
                if r >= nh and k in (itc.get('cols') or []) and int(c.get('span') or 1) == 1 and q.strip():
                    if itc.get('afterComma') and ', ' in q:
                        pre, post = q.split(', ', 1)
                        runs = [[pre + ', ', b, i, False, False], [post, b, True, False, False]]
                    elif itc.get('afterComma'):
                        runs = [[q, b, i, False, False]]
                    else:
                        runs = [[q, b, True, False, False]]
                else:
                    runs = [[q, b, i, False, False]]
                paras.append({'text': q, 'runs': runs})
            if c.get('sup'):
                paras[-1]['text'] += c['sup']
                paras[-1]['runs'].append([c['sup'], b, i, True, False])
            cells.append({'span': int(c.get('span') or 1), 'paras': paras})
        ncol = max(ncol, sum(c['span'] for c in cells))
        rows.append({'header': r < nh, 'cells': cells})
    for nt in spec.get('notes') or []:
        rows.append({'header': False, 'cells': [{'span': ncol, 'paras': [{'text': nt, 'runs': [[nt, False, False, False, False]]}]}]})
    width = [1.0] * ncol  # column weights from the longest word / text per column (fitColumns refines in InDesign)
    for row in [r0 for r0 in rows if not r0['header']] or rows:  # body cells set the widths; header text wraps
        ci = 0
        for c in row['cells']:
            if c['span'] == 1 and ci < ncol:
                t = ' '.join(p['text'] for p in c['paras'])
                width[ci] = max(width[ci], min(len(t), 28), max([len(w) for w in t.split()] or [0]) * 1.3)
            ci += c['span']
    if spec.get('widths') and len(spec['widths']) == ncol:
        width = [float(w) for w in spec['widths']]
    out = []
    if spec.get('caption'):
        cap, sup = spec['caption'], spec.get('captionSup') or ''
        runs = [[cap, False, False, False, False]] + ([[sup, False, False, True, False]] if sup else [])
        out.append({'s': 'TABCAP', 'text': cap + sup, 'runs': runs, 'added': True})
    out.append({'s': 'TABLE', 'grid': width, 'rows': rows, 'fromImage': True, 'upright': bool(spec.get('upright'))})
    return out


def image_table_words(spec):
    """(caption, cell words incl. the notes row) of a typed-out table picture, for verification."""
    ws = []
    for row in spec['rows']:
        for c0 in row:
            t, c = image_table_cell_text(spec, c0)
            ws.extend(words(t + (c.get('sup') or '')))
    for nt in spec.get('notes') or []:
        ws.extend(words(nt))
    cap = spec.get('caption')
    return (cap + (spec.get('captionSup') or '')) if cap else None, ws


# ---------------------------------------------------------------- Word list numbering
def roman(n):
    out = ''
    for v, r in ((1000, 'm'), (900, 'cm'), (500, 'd'), (400, 'cd'), (100, 'c'), (90, 'xc'), (50, 'l'), (40, 'xl'), (10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')):
        while n >= v:
            out += r
            n -= v
    return out


def fmt_num(n, f):
    if f == 'lowerLetter':
        return chr(96 + (n - 1) % 26 + 1)
    if f == 'upperLetter':
        return chr(64 + (n - 1) % 26 + 1)
    if f == 'lowerRoman':
        return roman(n)
    if f == 'upperRoman':
        return roman(n).upper()
    return str(n)


def list_labels(cfg, B):
    """{block_index: (kind, level, label)} for every Word list paragraph, numbered exactly as Word displays it
    (counters run over the whole document per list, as in Word). kind = 'bullet' or 'number'."""
    import zipfile
    z = zipfile.ZipFile(cfg['docx'])
    try:
        x = z.read('word/numbering.xml').decode('utf-8')
    except KeyError:
        return {}
    absn = {}
    for m in re.finditer(r'<w:abstractNum [^>]*w:abstractNumId="(\d+)".*?</w:abstractNum>', x, re.S):
        lv = {}
        for l in re.finditer(r'<w:lvl w:ilvl="(\d+)".*?</w:lvl>', m.group(0), re.S):
            f = re.search(r'<w:numFmt w:val="(\w+)"', l.group(0))
            t = re.search(r'<w:lvlText w:val="([^"]*)"', l.group(0))
            st = re.search(r'<w:start w:val="(\d+)"', l.group(0))
            lv[int(l.group(1))] = (f.group(1) if f else 'bullet', t.group(1) if t else '', int(st.group(1)) if st else 1)
        absn[m.group(1)] = lv
    nums = {m.group(1): m.group(2) for m in re.finditer(r'<w:num w:numId="(\d+)"[^>]*>.*?<w:abstractNumId w:val="(\d+)"', x, re.S)}
    counters, out = {}, {}
    for i, b in enumerate(B):
        if b['kind'] != 'p' or not b.get('num'):
            continue
        nid, lvl = b['num']['numId'], int(b['num']['ilvl'])
        lv = absn.get(nums.get(nid, ''), {})
        f, t, start = lv.get(lvl, ('bullet', '', 1))
        if f in ('bullet', 'none'):
            out[i] = ('bullet', lvl, t)  # Word's bullet character (Symbol/Wingdings private-use code), kept for typed bullets
            continue
        c = counters.setdefault(nid, {})
        c[lvl] = c.get(lvl, start - 1) + 1
        for deeper in [k for k in c if k > lvl]:
            del c[deeper]
        def sub(m):
            k = int(m.group(1)) - 1
            f2 = lv.get(k, ('decimal', '', 1))[0]
            return fmt_num(c.get(k, lv.get(k, ('', '', 1))[2]), f2)
        out[i] = ('number', lvl, re.sub(r'%(\d)', sub, t))
    return out


# ---------------------------------------------------------------- units
def find_units(cfg, B):
    """Unit/chapter starts: a 1-row banner table whose first paragraph matches patterns.unitBannerTable,
    or a paragraph matching patterns.unitHeading. Returns [{n, title, start, end, banner, contents}]
    A config `unitList` ([{n, title, start, end, part?, exclude?}], block indexes) overrides the detection: for compiled
    manuscripts whose chapters can only be found by matching the CONTENTS list (decided once, written in the config)."""
    if cfg.get('unitList'):
        return [dict(u, droppedTail=None) for u in cfg['unitList']]
    P = cfg['patterns']
    starts = []
    for i, x in enumerate(B):
        if x['kind'] == 'table' and P.get('unitBannerTable'):
            ps = table_paras(x)
            if ps and len(x['rows']) == 1 and re.search(P['unitBannerTable'], ps[0]['text']):
                m = None
                for p in ps:
                    m = re.search(P['unitNumber'], p['text'])
                    if m:
                        break
                starts.append((i, int(m.group(1)) if m else len(starts) + 1))
        elif x['kind'] == 'p' and P.get('unitHeading'):
            m = re.match(P['unitHeading'], x['text'])
            if m and not x['text'].rstrip().split('\t')[-1].isdigit():  # skip contents lines "... <TAB>12"
                starts.append((i, int(m.group(1))))
    toc = {}
    for x in B:
        if x['kind'] == 'p' and P.get('tocTitle'):
            m = re.match(P['tocTitle'], x['text'])
            if m and int(m.group(1)) not in toc:
                toc[int(m.group(1))] = m.group(2).strip()
    units = []
    for k, (i, n) in enumerate(starts):
        end = (starts[k + 1][0] - 1) if k + 1 < len(starts) else len(B) - 1
        # a unit ends before the blank paragraphs that precede the next banner
        while end > i and B[end]['kind'] == 'p' and not B[end]['text'].strip() and not B[end]['images']:
            end -= 1
        dropped = None
        gap = cfg['patterns'].get('unitTailGap', 4)
        k, run, last_text = i, 0, None
        for k in range(i, end + 1):
            x = B[k]
            if x['kind'] == 'p' and not x['text'].strip() and not x['images']:
                run += 1
                if run == gap:
                    gap_start = k - gap + 1
                    if any(B[q]['kind'] != 'p' or B[q]['text'].strip() for q in range(k + 1, end + 1)) and \
                            all(B[q]['kind'] == 'p' and not B[q]['images'] for q in range(k + 1, end + 1)) and \
                            sum(1 for q in range(k + 1, end + 1) if B[q]['text'].strip()) <= 6:
                        dropped = (gap_start, end)
            else:
                run = 0
        if dropped:
            end = dropped[0] - 1
            while end > i and B[end]['kind'] == 'p' and not B[end]['text'].strip():
                end -= 1
        title = cfg.get('titles', {}).get(str(n)) or toc.get(n) or ''
        units.append({'n': n, 'title': title, 'start': i, 'end': end, 'droppedTail': dropped})
    return units


def cmd_units(cfg):
    B = blocks(cfg)
    us = find_units(cfg, B)
    for u in us:
        print('unit %2d  blocks %4d-%4d  %s' % (u['n'], u['start'], u['end'], u['title'] or '(no title found: set titles.%d in config)' % u['n']))
    if not us:
        print('no units found - set patterns.unitBannerTable or patterns.unitHeading in the config')
    return us


# ---------------------------------------------------------------- classify
def runs_of(p):
    return [[r[0], bool(r[1]), bool(r[2]), bool(r[3]), bool(r[4])] for r in p['runs']]


def _bold_chars(runs, n):
    """Bold flag of each of the first n characters of runs."""
    out = []
    for r in runs:
        for _ in r[0]:
            if len(out) >= n:
                return out
            out.append(bool(r[1]))
    return out


def lead_bold(cfg, runs, text):
    L = cfg['text']
    if not L.get('boldRunInTerms'):
        return runs
    m = re.match(L['runInPattern'], text)
    if not m:
        return runs
    maxw = L.get('runInMaxWordsDash', 12) if '\u2014' in m.group(2) else L['runInMaxWords']
    if len(m.group(1).split()) > maxw:
        return runs
    n = len(m.group(0))
    out, pos = [], 0
    for r in runs:
        t = r[0]
        if pos >= n:
            out.append(r)
        elif pos + len(t) <= n:
            out.append([t, True] + r[2:])
        else:
            k = n - pos
            out.append([t[:k], True] + r[2:])
            out.append([t[k:]] + r[1:])
        pos += len(t)
    return out


def skip_block(cfg, u, bi, x):
    """Blocks left out of a unit (same answer for classify and verify): the unit's `exclude` list (decided, logged as
    changes) and paragraphs that hold only junk (text.skipParaPattern, e.g. Symbol-font private-use bullets or a lone '.')."""
    if bi in (u.get('exclude') or []):
        return True
    if x['kind'] == 'table' and cfg['table'].get('dropNumberBoxes') and len(x['rows']) == 1 and len(x['rows'][0]['cells']) == 1 \
            and re.match(r'^\s*\d{1,3}\s*$', ' '.join(p['text'] for p in x['rows'][0]['cells'][0]['paras'])):
        return True  # Word page-number box left in the body (a lone digit in a 1-cell table)
    r = cfg['text'].get('skipParaPattern')
    return bool(r and x['kind'] == 'p' and x['text'].strip() and not x['images'] and re.match(r, x['text']))


HEAD_STYLE = re.compile(r'^(Heading|heading )(\d)$')


def seq_heading(t, last_num, x):
    """A short "13. Title" line that is not styled as a heading but continues the chapter's numbered section headings
    (12. -> 13.): the author's heading slip (e.g. typed in a List Bullet paragraph)."""
    m = re.match(r'^(\d+)\.\s+[A-Z][^.;:]{2,90}$', t.strip())
    return bool(m and last_num is not None and int(m.group(1)) == last_num + 1 and not x.get('num'))


def head_level(cfg, x, t):
    """headings.infer: Word heading level of a heading-like paragraph (Heading1-9, or a short all-bold unstyled line = 9),
    else None. Long lines and sentences tagged as headings are body text."""
    ts = t.strip()
    if not ts or len(ts) > cfg['headings'].get('inferMaxChars', 110) or re.search(r'[.;,]$', ts) and not re.match(r'^[\d.]+$', ts):
        return None
    m = HEAD_STYLE.match(x.get('wstyle') or '')
    if m:
        return int(m.group(2))
    rs = [r for r in x['runs'] if r[0].strip()]
    if rs and all(r[1] for r in rs) and not x.get('num') and len(ts) <= 90 and not re.match(cfg['patterns']['typedBullet'], t) and '\u2192' not in ts \
            and cfg['headings'].get('inferBoldLines', True):
        return 9
    return None


GLUED = re.compile(r'(?<![/@\w.])([A-Za-z][a-z]*[a-z)\]]|\d+%|\d{4})([.?!;])(?=[A-Z][A-Za-z]|A\s|[a-z]{3,})')


def glued_text(t):
    """'carps.Indian' -> 'carps. Indian' (a space lost between two sentences in the author's file); not in URLs, e-mail,
    abbreviations (e.g., i.e. have dots inside the word) or file names."""
    out, last = [], 0
    for m in GLUED.finditer(t):
        tok_start = t.rfind(' ', 0, m.start()) + 1
        token = t[tok_start:t.find(' ', m.end()) if t.find(' ', m.end()) > 0 else len(t)]
        if re.search(r'https?:|www\.|@|_|\[|\]', token, re.I) or re.search(r'\.(com|org|net|in|gov|edu|int|html?|pdf|docx?|xlsx?|jpe?g|png)\b', token):  # TLDs lower case only ('sediments.In' is a sentence)
            continue
        nxt = t[m.end():m.end() + 1]
        if nxt.islower() and (len(m.group(1)) < 4 or m.group(2) != '.'):  # lower case after the stop: only after a real word ('molasses.dried')
            continue
        out.append(t[last:m.end()]); out.append(' '); last = m.end()
    out.append(t[last:])
    return ''.join(out)


def glued_runs(runs):
    """glued_text applied to runs: the space goes into the run that holds the full stop."""
    text = ''.join(r[0] for r in runs)
    fixed = glued_text(text)
    if fixed == text:
        return runs, 0
    ins, i, j = set(), 0, 0
    while i < len(text):  # positions in `text` after which a space was inserted
        if fixed[j] == text[i]:
            i += 1; j += 1
        else:
            ins.add(i - 1); j += 1
    out, pos = [], 0
    for r in runs:
        t2 = ''.join(ch + (' ' if (pos + k) in ins else '') for k, ch in enumerate(r[0]))
        out.append([t2] + list(r[1:])); pos += len(r[0])
    return out, len(ins)


def smart_quotes_runs(runs):
    """Straight quotes -> typographic quotes (one character for one: run lengths unchanged)."""
    text = ''.join(r[0] for r in runs)
    if '"' not in text and "'" not in text and '\u201f' not in text:
        return runs, 0
    out_t, n = [], 0
    for i, ch in enumerate(text):
        prev = text[i - 1] if i else ' '
        nxt = text[i + 1] if i + 1 < len(text) else ' '
        if ch == '\u201f' and prev.isalnum() and (nxt.isspace() or nxt.isalpha() or nxt in '.,;:)'):
            out_t.append('\u2019'); n += 1  # Word's reversed high-9 quote used as an apostrophe ("farmers\u201f", "1990\u201fs")
        elif ch == '"':
            out_t.append('“' if (prev.isspace() or prev in '([{—–-/') else '”'); n += 1
        elif ch == "'":
            out_t.append('‘' if (prev.isspace() or prev in '([{—–') else '’'); n += 1
        else:
            out_t.append(ch)
    s, out, pos = ''.join(out_t), [], 0
    for r in runs:
        out.append([s[pos:pos + len(r[0])]] + list(r[1:])); pos += len(r[0])
    return out, n


def structure_pass(cfg, res):
    """headings.infer: list-like headings ("1. Term", "A. Term") inside a section become list items; a heading line
    followed by its paragraph is merged into one item "A.<TAB>Term: text" (colon added, logged; editor's Chapter 1).
    Body text, labels ("Examples:") and lists that follow such an item are indented to its level (ctx)."""
    H = cfg['headings']
    items, out, ctx, k, merges = res['items'], [], 0, 0, 0
    res.setdefault('colonBlocks', [])
    def boldall(runs):
        return [[r[0], True] + list(r[2:]) for r in runs]
    while k < len(items):
        it = items[k]
        s = it['s']
        if s in ('H1', 'H2', 'H3'):
            ctx = 0
        elif s in ('NUMHEAD', 'LETHEAD'):
            lvl = 1 if s == 'NUMHEAD' else (2 if ctx >= 1 else 1)
            if s == 'NUMHEAD' and ctx >= 2:
                lvl = 1
            ctx = lvl
            nxt = items[k + 1] if k + 1 < len(items) else None
            it['s'], it['lvl'], it['runs'] = 'LISTHEAD', lvl, boldall(it['runs'])
            if H.get('mergeLabelHeadings') and nxt and nxt['s'] == 'BODY' and not it['text'].rstrip().endswith(':'):
                hr = [list(r) for r in it['runs']]
                while hr and not hr[-1][0].rstrip():
                    hr.pop()
                if hr:
                    hr[-1][0] = hr[-1][0].rstrip()
                br = [list(r) for r in nxt['runs']]
                while br and not br[0][0].lstrip():
                    br.pop(0)
                if br:
                    br[0][0] = br[0][0].lstrip()
                it['runs'] = hr + [[': ', True, False, False, False]] + br
                # the Word heading text may end with spaces: keep the joined text = runs
                it['text'] = ''.join(r[0] for r in it['runs'])
                res['colonBlocks'].append(it['bi'])
                merges += 1
                out.append(it); k += 2; continue
        elif s == 'LABEL':
            it['s'], it['lvl'], it['runs'] = 'CONT', ctx, boldall(it['runs'])
        elif s == 'BODY' and ctx:
            it['s'], it['lvl'] = 'CONT', ctx
        elif s in ('BULLET', 'BULLET2', 'NUMLIST', 'NUMLIST2'):
            base = it.get('wlvl', 0)
            it['lvl'] = min(3, ctx + 1 + base)
            it['s'] = 'BULLET' if s.startswith('BULLET') else 'NUMLIST'
        out.append(it); k += 1
    res['items'] = out
    if merges:
        res['log'].append('%d list heading(s) merged with their paragraph ("A. Term: text", colon added)' % merges)
    # two-column short lists (editor): >= minItems bullets in a row, same level, each short, no run-in term
    tc = cfg.get('lists', {}).get('twoColumnMaxChars')
    if tc:
        it_, out, i, pairs = res['items'], [], 0, 0
        def short(q):
            return len(it_[q]['text'].strip()) <= tc and ':' not in it_[q]['text'] and '\t' not in it_[q]['text']
        while i < len(it_):
            j = i
            while j < len(it_) and it_[j]['s'] == 'BULLET' and it_[j].get('lvl') == it_[i].get('lvl'):
                j += 1
            # the WHOLE list (all bullets of this level in a row) must be short items, as in the editor's Chapter 1
            if it_[i]['s'] == 'BULLET' and j - i >= cfg['lists'].get('twoColumnMinItems', 2) and all(short(q) for q in range(i, j)):
                for a in range(i, j, 2):
                    A = it_[a]
                    if a + 1 < j:
                        Bq = it_[a + 1]
                        ra = [[r[0]] + list(r[1:]) for r in A['runs']]
                        while ra and ra[-1][0].endswith(' '):
                            ra[-1][0] = ra[-1][0].rstrip()
                        A = dict(A, runs=ra + [['\t•\t', False, False, False, False]] + Bq['runs'], twoCol=True)
                        A['text'] = ''.join(r[0] for r in A['runs']); pairs += 1
                    out.append(A)
                i = j
            elif j > i:
                out.extend(it_[i:j]); i = j
            else:
                out.append(it_[i]); i += 1
        res['items'] = out
        if pairs:
            res['log'].append('%d bullet pair(s) set in two columns (short list items)' % pairs)


# ---------------------------------------------------------------- headings from a Word multilevel list / typed numbers
# (added for "Plantation Crops": the publisher's Ch 1-2 number headings per chapter "2.1." / "2.2.1." in Title Case)
MINOR_WORDS = set('a an the and or nor but of in on at to for by with from as into vs via per over onto upon under than'.split())


def title_case_runs(runs, skip_chars=0):
    """headings.titleCase: every word capitalised except minor words (and, of, the ...) that are not first; words that
    already hold a capital (ICAR, pH, DxT) and italic runs (species names) are kept; in hyphenated words only the first
    part ("Sun-scorch"). skip_chars: the heading number at the start is not a word. Returns (runs, changed)."""
    out, pos, first, changed = [], 0, [True], [False]

    def fix(m):
        w = m.group(0)
        if any(c.isupper() for c in w) or not w[0].isalpha():
            first[0] = False
            return w
        if not first[0] and w.lower() in MINOR_WORDS:
            return w
        first[0] = False
        changed[0] = True
        return w[0].upper() + w[1:]
    for r in runs:
        t = r[0]
        if pos + len(t) <= skip_chars:
            out.append(list(r)); pos += len(t); continue
        k = max(0, skip_chars - pos)
        if r[2]:  # italic: species / Latin names stay as written
            if t[k:].strip():
                first[0] = False
            out.append(list(r)); pos += len(t); continue
        t2 = t[:k] + re.sub(r"[A-Za-z][A-Za-z'’]*", fix, t[k:])
        out.append([t2] + list(r[1:])); pos += len(t)
    return out, changed[0]


def heading_rule(cfg, u, bi, x, t, runs, labels, hstate):
    """headings.wordList {numIds, levels{ilvl: H1/H2}, chapterPrefixFrom, typed, maxLen}: a bold paragraph of one of the
    book's heading lists -> heading numbered per chapter ("2.2.1.", counters kept in hstate); a typed "2.7. Title" /
    "2.7.1. Title" whose first number is the chapter's -> heading of that depth (counters follow it).
    Returns (s, runs, label) or None."""
    H = cfg['headings'].get('wordList')
    if not H:
        return None
    ts = t.strip()
    if not ts or len(ts) > H.get('maxLen', 160):
        return None
    rs = [r for r in x.get('runs') or [] if r[0].strip()]
    all_bold = bool(rs) and all(r[1] for r in rs)
    n = u['n']
    pre = ('%d.' % n) if n >= H.get('chapterPrefixFrom', 2) else ''
    lv = None
    num = x.get('num') or {}
    if bi in labels and labels[bi][0] == 'number' and num.get('numId') in H.get('numIds', []) and int(num.get('ilvl', 0)) >= 1 and all_bold:
        lv = int(num['ilvl'])
        c = hstate.setdefault('c', {})
        c[lv] = c.get(lv, 0) + 1
        for d in [k for k in c if k > lv]:
            del c[d]
        label = pre + '.'.join(str(c.get(k, 1)) for k in range(1, lv + 1)) + '.'
        body = strip_runs(runs)
    elif H.get('typed', True):
        m = re.match(r'^\s*(\d+(?:\s*\.\s*\d+)+)\s*\.?\s*(?=[A-Za-z(])', t)
        if not m or ts.endswith(('.', ';', ',')) and not all_bold:
            return None
        parts = [int(v) for v in re.split(r'\s*\.\s*', m.group(1))]
        c0 = hstate.get('c', {})
        if parts[0] != n and H.get('fixMissingPrefix') and c0.get(1) == parts[0] and len(parts) >= 2 and all_bold:
            hstate.setdefault('fixed', []).append('%s -> %d.%s' % (m.group(1), n, m.group(1)))
            parts = [n] + parts  # author typed "8.4." inside section 2.8: the chapter number is missing (logged)
        if parts[0] != n or len(parts) < 2 or len(parts) > 4:
            return None
        lv = len(parts) - 1
        c = hstate.setdefault('c', {})
        for k in range(1, lv + 1):
            c[k] = parts[k]
        for d in [k for k in c if k > lv]:
            del c[d]
        label = '.'.join(str(v) for v in parts) + '.'
        body = strip_runs(trim_runs(runs, m.end()))
    else:
        return None
    s = (H.get('levels') or {}).get(str(lv)) or ('H1' if lv == 1 else 'H2')
    body = [[r[0], True] + list(r[2:]) for r in body]
    return s, [[label + ' ', True, False, False, False]] + body, label


def runin_labels(cfg, res):
    """lists.runInLabels: a bold numbered label line ("i) Early Bearing and High Fruit Set", Word "i." items) followed by
    its plain paragraph becomes one item "i)<tab>Label: text" (colon added, logged; publisher's Ch 2). A label followed
    by a list or another label stays on its own."""
    LS = cfg.get('lists') or {}
    if not LS.get('runInLabels'):
        return
    it_, out, k, nm = res['items'], [], 0, 0
    pat = re.compile(LS.get('runInMarker') or r'^\s*\(?([ivxl]{1,5}|\d{1,2}|[a-z])[.)]\s*\t')
    while k < len(it_):
        a = it_[k]
        rr = [r for r in a.get('runs') or [] if r[0].strip()]
        ta = (a.get('text') or '').strip()
        m = pat.match(a.get('text') or '')
        if a['s'] in ('NUMLIST', 'NUMLIST2') and m and rr and all(r[1] for r in rr[1:] or rr) and len(ta) <= 100 \
                and not re.search(r'[.:;,]\s*$', ta) and k + 1 < len(it_):
            b = it_[k + 1]
            rb = [r for r in b.get('runs') or [] if r[0].strip()]
            if b['s'] == 'BODY' and rb and not rb[0][1] and not pat.match(b.get('text') or '') and len(b.get('text') or '') > 40:
                lab = [list(r) for r in a['runs']]
                while lab and not lab[-1][0].strip():
                    lab.pop()
                lab[-1][0] = lab[-1][0].rstrip()
                runs = lab + [[': ', True, False, False, False]] + strip_runs(b['runs'])
                na = dict(a, runs=runs, text=''.join(r[0] for r in runs))
                na.pop('subhead', None)
                out.append(na)
                if a.get('bi') is not None:
                    res.setdefault('colonBlocks', []).append(a['bi'])
                res.setdefault('changes', []).append('label line and its paragraph run in, colon added: "%s:"' % ta[:60])
                nm += 1
                k += 2
                continue
        out.append(a)
        k += 1
    res['items'] = out
    if nm:
        res['log'].append('%d numbered label line(s) run in with their paragraph (colon added)' % nm)


def word_list_indents(cfg):
    """{(numId, ilvl): left indent in twips} from Word's list definitions (numbering.xml)."""
    import zipfile
    try:
        x = zipfile.ZipFile(cfg['docx']).read('word/numbering.xml').decode('utf-8')
    except KeyError:
        return {}
    absn = {}
    for m in re.finditer(r'<w:abstractNum [^>]*w:abstractNumId="(\d+)".*?</w:abstractNum>', x, re.S):
        for l in re.finditer(r'<w:lvl w:ilvl="(\d+)".*?</w:lvl>', m.group(0), re.S):
            ind = re.search(r'<w:ind [^>]*w:(?:left|start)="(-?\d+)"', l.group(0))
            absn[(m.group(1), l.group(1))] = int(ind.group(1)) if ind else 0
    out = {}
    for m in re.finditer(r'<w:num w:numId="(\d+)"[^>]*>.*?<w:abstractNumId w:val="(\d+)"', x, re.S):
        for (an, lv), v in absn.items():
            if an == m.group(2):
                out[(m.group(1), lv)] = v
    return out


_TNR_CHARS = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~–—‘’“”×°−±é '
_TNR_R = [250, 333, 408, 500, 500, 833, 778, 180, 333, 333, 500, 564, 250, 333, 250, 278, 500, 500, 500, 500, 500, 500, 500, 500, 500, 500, 278, 278, 564, 564, 564, 444, 921, 722, 667, 667, 722, 611, 556, 722, 722, 333, 389, 722, 611, 889, 722, 722, 556, 722, 667, 556, 611, 722, 722, 944, 722, 722, 611, 333, 278, 333, 469, 500, 333, 444, 500, 444, 500, 444, 333, 500, 500, 278, 278, 500, 278, 778, 500, 500, 500, 500, 333, 389, 278, 500, 500, 722, 500, 500, 444, 480, 200, 480, 541, 500, 1000, 333, 333, 444, 444, 564, 400, 564, 549, 444, 250]
_TNR_B = [250, 333, 555, 500, 500, 1000, 833, 278, 333, 333, 500, 570, 250, 333, 250, 278, 500, 500, 500, 500, 500, 500, 500, 500, 500, 500, 333, 333, 570, 570, 570, 500, 930, 722, 667, 722, 722, 667, 611, 778, 778, 389, 500, 778, 667, 944, 722, 778, 611, 778, 722, 556, 667, 722, 722, 1000, 722, 722, 667, 333, 278, 333, 581, 500, 333, 500, 556, 444, 556, 444, 333, 500, 556, 278, 333, 556, 278, 833, 556, 500, 556, 556, 444, 389, 333, 556, 500, 722, 500, 500, 444, 394, 220, 394, 520, 500, 1000, 333, 333, 500, 500, 570, 400, 570, 549, 444, 250]
_TNR_W = (dict(zip(_TNR_CHARS, _TNR_R)), dict(zip(_TNR_CHARS, _TNR_B)))


def text_width(runs, size):
    """Estimated width (pt) of runs set in Times New Roman at `size` (Times metrics, bold runs bold; unknown glyphs 0.5 em)."""
    w = 0.0
    for r in runs:
        tab = _TNR_W[1 if r[1] else 0]
        for ch in r[0]:
            w += tab.get(ch, 500)
    return w * size / 1000.0


def _body_runs(runs):
    """Runs after the leading tabs, the marker and its tab ("\t✓\tText" -> "Text")."""
    text = ''.join(r[0] for r in runs)
    m = re.match(r'^\t*(?:[^\t]{1,6}\t)?', text)
    return trim_runs([list(r) for r in runs], m.end() if m else 0)


def _split_bold(runs, a, b, bold):
    """Set bold on characters [a, b) of runs (other formatting unchanged)."""
    out, pos = [], 0
    for r in runs:
        t = r[0]
        cuts = sorted(set([0, len(t)] + [max(0, min(len(t), v - pos)) for v in (a, b)]))
        for c0, c1 in zip(cuts, cuts[1:]):
            if c1 > c0:
                inside = a <= pos + c0 and pos + c1 <= b
                out.append([t[c0:c1], bold if inside else r[1]] + list(r[2:]))
        pos += len(t)
    return out


def sub_marker_nest(cfg, res, B=None):
    """lists.subMarkerNest (publisher's Ch 2): list level = Word's own list indent (720 twips = 1, 1440 = 2, 2160+ = 3),
    one level deeper under a numbered label item ("i)", "ii.", "1)") until a heading or a plain paragraph. Level 2/3 items
    get one/two leading tabs; short ones (<= lists.nestShortMax chars) stay in the list style, longer ones take
    list2/list3 (publisher: Indent for one-liners, Indent-1 for multi-line). A lead-in ending in ":" under a numbered
    label keeps the item indent (one leading tab).
    lists.nestUnderBulletLabels: a short bullet "label" item (<= 50 chars, no final ".") followed by a list of another
    numId and marker at about the same Word indent nests that list one level deeper - only in a heading section whose
    items with the label's marker include a sentence item (ends "." or > 100 chars); where every such bullet is a label
    (bullets used as sub-heads) the lists stay flat. Deeper children keep max(Word level, label level + 1).
    lists.nestBodyBeforeNextLabel: under a numbered label, a plain paragraph followed directly by the next label keeps the
    label's text indent (one leading tab).
    lists.nestStyleByWidth: nested items take list2/list3 only when their text wraps (Times metrics, text.bodySize pt,
    column text.columnWidth); a Word list group with 2+ wrapping items takes list2/list3 throughout."""
    LS = cfg.get('lists') or {}
    if not LS.get('subMarkerNest') or B is None:
        return
    IND = word_list_indents(cfg)
    short = int(LS.get('nestShortMax', 70))
    LK = ('BULLET', 'BULLET2', 'NUMLIST', 'NUMLIST2')
    items = res['items']
    def is_label(it):
        return it['s'] in ('NUMLIST', 'NUMLIST2') and re.match(r'^\s*\(?([ivxl]+|\d+|[a-z])[.)]\s*\t', it.get('text') or '')
    def wnum(it):
        return B[it['bi']].get('num') if it.get('bi') is not None and it['s'] in LK else None
    def wlevel(num):
        if not num:
            return 1
        left = IND.get((num['numId'], num['ilvl']), 720)
        return 1 if left <= 1000 else (2 if left <= 1800 else 3)
    # bullet labels -> minimum level of the items under them
    minlvl, nlab = {}, 0
    if LS.get('nestUnderBulletLabels'):
        hnums = set(str(v) for v in ((cfg['headings'].get('wordList') or {}).get('numIds') or []))
        def body(it):
            return re.sub(r'^\t*[^\t]{1,6}\t', '', it.get('text') or '').strip()
        def mk(it):
            m = re.match(r'^\t*([^\t]{1,6})\t', it.get('text') or '')
            return m.group(1) if m else ''
        def lab_like(it):
            t = body(it)
            return 0 < len(t) <= 50 and not t.endswith('.')
        def sentence(it):
            t = body(it)
            return t.endswith('.') or len(t) > 100
        k = 0
        while k < len(items):
            j = k
            while j < len(items) and items[j]['s'] not in ('H1', 'H2'):
                j += 1
            sec = range(k, j)  # one heading section
            for q in sec:
                a = items[q]
                na = wnum(a)
                if not na or na['numId'] in hnums or a['s'] not in ('BULLET', 'BULLET2') or not lab_like(a) or q + 1 >= j:
                    continue
                b = items[q + 1]
                nb = wnum(b)
                if not nb or nb['numId'] == na['numId'] or mk(b) == mk(a):
                    continue
                ia, ib = IND.get((na['numId'], na['ilvl']), 720), IND.get((nb['numId'], nb['ilvl']), 720)
                if abs(ib - ia) >= 200:
                    continue
                if not any(wnum(items[r]) and mk(items[r]) == mk(a) and abs(IND.get((wnum(items[r])['numId'], wnum(items[r])['ilvl']), 720) - ia) < 200
                           and sentence(items[r]) for r in sec):
                    continue
                la = minlvl.get(q, wlevel(na))
                r = q + 1
                while r < j and wnum(items[r]) and wnum(items[r])['numId'] != na['numId'] and not (
                        mk(items[r]) == mk(a) and abs(IND.get((wnum(items[r])['numId'], wnum(items[r])['ilvl']), 720) - ia) < 200):
                    minlvl[r] = max(minlvl.get(r, 0), la + 1)
                    r += 1
                nlab += 1
            k = j + 1
    in_num, nn, nbody = False, 0, 0
    for k, it in enumerate(items):
        s0 = it['s']
        if s0 in LK and not it.get('bodyStyle'):
            if is_label(it) and not (it.get('bi') is not None and (B[it['bi']].get('num') or {}).get('ilvl') not in (None, '0')):
                in_num = True
                continue
            lvl = wlevel(B[it['bi']].get('num') if it.get('bi') is not None else None)
            if in_num:
                lvl += 1
            lvl = max(lvl, minlvl.get(k, 0))
            lvl = min(lvl, 3)
            if lvl >= 2:
                it['nest'] = lvl
                it['runs'] = [['\t' * (lvl - 1), False, False, False, False]] + it['runs']
                it['text'] = '\t' * (lvl - 1) + it['text']
                if len(it['text']) <= short:
                    it['nestStyle'] = 'list'
                nn += 1
        elif s0 == 'BODY' and in_num and (it.get('text') or '').rstrip().endswith(':') and len(it.get('text') or '') <= 160:
            it['nest'] = 1
            it['runs'] = [['\t', False, False, False, False]] + it['runs']
            it['text'] = '\t' + it['text']
        elif s0 == 'BODY' and in_num and LS.get('nestBodyBeforeNextLabel') and k + 1 < len(items) and is_label(items[k + 1]) \
                and (it.get('text') or '').strip():
            it['nest'] = 1
            it['runs'] = [['\t', False, False, False, False]] + it['runs']
            it['text'] = '\t' + it['text']
            nbody += 1
        else:
            in_num = False
    if nn:
        res['log'].append('%d list item(s) set one level deeper (Word indent / under a numbered label)' % nn)
    if nlab:
        res['log'].append('lists.nestUnderBulletLabels: %d bullet label(s) with their list nested one level deeper (%d item(s))' % (nlab, len(minlvl)))
    if nbody:
        res['log'].append('lists.nestBodyBeforeNextLabel: %d paragraph(s) between numbered labels kept at the label text indent' % nbody)
    if LS.get('nestStyleByWidth'):
        T = cfg.get('text') or {}
        size, col, step = float(T.get('bodySize', 11)), float(T.get('columnWidth', 360)), float(LS.get('nestStep', 18))
        slack = float(LS.get('wrapSpaceShrink', 0.25))  # justified: word spaces may shrink to 75 %
        def wraps(it):
            br = _body_runs(it['runs'])
            avail = col - step * it['nest']
            spaces = sum(r[0].count(' ') for r in br)
            return text_width(br, size) > avail + spaces * 0.25 * size * slack
        nested = [k for k, it in enumerate(items) if it['s'] in LK and (it.get('nest') or 0) >= 2]
        groups, cur = [], []
        for k in nested:
            if cur and k == cur[-1] + 1 and items[k]['nest'] == items[cur[-1]]['nest'] and \
                    (wnum(items[k]) or {}).get('numId') == (wnum(items[cur[-1]]) or {}).get('numId'):
                cur.append(k)
            else:
                if cur:
                    groups.append(cur)
                cur = [k]
        if cur:
            groups.append(cur)
        nw = 0
        for g in groups:
            w = [wraps(items[k]) for k in g]
            allw = sum(w) >= 2
            for k, wk in zip(g, w):
                if wk or allw:
                    items[k].pop('nestStyle', None); nw += 1
                else:
                    items[k]['nestStyle'] = 'list'
        res['log'].append('lists.nestStyleByWidth: %d of %d nested item(s) take the deeper list style (text wraps, or 2+ in their group wrap)' % (nw, len(nested)))


def list_rules_after_nest(cfg, res, B):
    """Publisher's Ch 2 rules applied after nesting (each behind its own key):
    text.boldRunInTermsWhen = "nestedOrShort": a run-in "Term:" that lead_bold made bold (not bold in Word) stays bold
      only in nested items (level >= 2) or items of <= lists.runInShortMax (40) chars; Word's own bold is never removed.
    lists.numberBoldFromWord: a Word-numbered item whose Word paragraph is all bold gets a bold number.
    lists.leadInAsList: a short plain (not all-bold) paragraph directly before a list, ending in ":" (<= lists.leadInMaxChars,
      80) or title-like (words only, no final punctuation, <= lists.leadInTitleMax, 40) -> list style without marker (flush);
      the title-like ones bold."""
    LS = cfg.get('lists') or {}
    T = cfg.get('text') or {}
    items = res['items']
    LK = ('BULLET', 'BULLET2', 'NUMLIST', 'NUMLIST2')
    if T.get('boldRunInTermsWhen') == 'nestedOrShort':
        n0 = 0
        mx = int(LS.get('runInShortMax', 40))
        for it in items:
            term = it.pop('leadBoldTerm', None)
            if not term or (it.get('nest') or 0) >= 2:
                continue
            text = it.get('text') or ''
            m = re.match(r'^\t*(?:[^\t]{1,6}\t)?', text)
            off = m.end() if m else 0
            if len(text[off:].strip()) <= mx or not text[off:].startswith(term):
                continue
            it['runs'] = _split_bold(it['runs'], off, off + len(term), False)
            n0 += 1
        if n0:
            res['log'].append('text.boldRunInTermsWhen: %d run-in term(s) left regular as in Word (level-1 sentence items)' % n0)
    else:
        for it in items:
            it.pop('leadBoldTerm', None)
    if LS.get('numberBoldFromWord'):
        n1 = 0
        for it in items:
            if it['s'] not in ('NUMLIST', 'NUMLIST2') or it.get('bi') is None or not B[it['bi']].get('num'):
                continue
            rr = it.get('runs') or []
            m = re.match(r'^\t*\(?[0-9ivxlcdmIVXLCDMa-zA-Z]{1,6}[.)]\t', rr[0][0]) if rr else None
            src = [r for r in B[it['bi']].get('runs') or [] if r[0].strip()]
            if m and not rr[0][1] and src and all(r[1] for r in src):
                it['runs'] = _split_bold(rr, 0, m.end(), True)
                n1 += 1
        if n1:
            res['log'].append('lists.numberBoldFromWord: %d list number(s) bold (Word paragraph all bold)' % n1)
    if LS.get('leadInAsList'):
        n2 = 0
        mx = int(LS.get('leadInMaxChars', 80))
        for k, it in enumerate(items[:-1]):
            t = (it.get('text') or '').strip()
            if it['s'] != 'BODY' or it.get('nest') or it.get('eqs') or not t or len(t) > mx or items[k + 1]['s'] not in LK:
                continue
            nopunct = not re.search(r'[.:;,!?)\]]$', t) and bool(re.match(r"^[A-Z][A-Za-z,/&' -]*$", t)) and ' - ' not in t
            rs = [r for r in it.get('runs') or [] if r[0].strip()]
            if not (t.endswith(':') or nopunct and len(t) <= int(LS.get('leadInTitleMax', 40))) or (rs and all(r[1] for r in rs)):
                continue  # all-bold lines are the author's own sub-heads: left to the sub-head rules
            it['nest'] = 1
            it['leadIn'] = True
            if nopunct:
                it['runs'] = [[r[0], True] + list(r[2:]) for r in it['runs']]
            n2 += 1
        if n2:
            res['log'].append('lists.leadInAsList: %d lead-in line(s) before a list set flush in the list style' % n2)


def bold_line_in_numbered_list(cfg, res, B):
    """lists.boldLineInListAsH2: an all-bold unnumbered line (<= 40 chars) between two items of the same Word numbered
    list (e.g. "Local types :") -> unnumbered level-2 subhead (publisher's Ch 2)."""
    if not (cfg.get('lists') or {}).get('boldLineInListAsH2'):
        return
    items, n = res['items'], 0
    for k in range(1, len(items) - 1):
        it, a, b = items[k], items[k - 1], items[k + 1]
        t = (it.get('text') or '').strip()
        rs = [r for r in it.get('runs') or [] if r[0].strip()]
        if it['s'] != 'BODY' or it.get('bi') is None or B[it['bi']].get('num') or not t or len(t) > 40 or not rs or not all(r[1] for r in rs):
            continue
        if a['s'] not in ('NUMLIST', 'NUMLIST2') or b['s'] not in ('NUMLIST', 'NUMLIST2') or a.get('bi') is None or b.get('bi') is None:
            continue
        na, nb = B[a['bi']].get('num') or {}, B[b['bi']].get('num') or {}
        if not na or na.get('numId') != nb.get('numId'):
            continue
        it['s'] = 'H2'
        it.pop('subhead', None)
        n += 1
    if n:
        res['log'].append('lists.boldLineInListAsH2: %d bold line(s) inside a numbered list set as unnumbered subhead' % n)


def classify(cfg, B, u):
    P = cfg['patterns']
    res = {'n': u['n'], 'title': u['title'], 'banner': None, 'contents': None, 'items': [], 'log': []}
    if u.get('part'):
        res['part'] = u['part']
    section = None
    labels = list_labels(cfg, B)
    infer = cfg['headings'].get('infer')
    last_unnum, prev_h1_level, list_next, last_h1_num = None, None, None, None
    hstate = {}
    fig_titles = dict((int(k), v) for k, v in (u.get('figTitles') or {}).items())  # bi -> 'next' / 'prev': title line -> caption
    glued = dict((int(k), v) for k, v in (u.get('gluedLabels') or {}).items())  # bi -> [picture label text glued into the paragraph]
    fig_caps = u.get('figCaptions') or {}  # 'bi:file' -> {text, italic, editor}: caption of that placed picture
    pending_title = []
    emit, claimed = plan_fig_groups(cfg, B, u) if cfg['figures'].get('txbxCaptions') else ({}, {})
    emit_keys = sorted(emit)
    consumed = set()

    def emit_groups(upto):
        while emit_keys and emit_keys[0] < upto:
            for g in emit.pop(emit_keys.pop(0)):
                gi = group_items(cfg, g)
                res['items'].extend(gi)
                if not g['pics']:
                    res.setdefault('figQueries', []).append('caption without a picture: ' + ' / '.join(g['caps']))
                elif g['mode'] == 'one' and len(g['caps']) > 1:
                    res.setdefault('figQueries', []).append('%d pictures, %d captions (check pairing): %s' % (len(g['pics']), len(g['caps']), ' / '.join(g['caps'])))
    tfr = typed_fractions(cfg, B, u)
    for k0, v0 in tfr.items():
        if v0:
            res['log'].append('typed three-line fraction set as a stacked fraction: %s / %s' % v0['typedFrac'])
    for bi in range(u['start'], u['end'] + 1):
        emit_groups(bi)
        x = B[bi]
        if bi in tfr:
            if tfr[bi] is None:
                continue
            x = tfr[bi]
        if bi in consumed:
            continue
        if skip_block(cfg, u, bi, x):
            if x['kind'] == 'p' and x['text'].strip():
                res['log'].append('left out (decided / junk): ' + x['text'][:60])
            continue
        if x['kind'] == 'p':
            x = pic_text(cfg, x)
        if x['kind'] == 'p' and cfg.get('equations', {}).get('mode') == 'text' and x.get('math'):
            x, ech = with_eq_text(B, x, bool(cfg['equations'].get('stacked')), bool(cfg['equations'].get('fractionPictures')))
            for a0, b0 in ech:
                res.setdefault('changes', []).append('equation words spaced (Word equation editor ran them together): "%s" -> "%s"' % (a0, b0))
        elif x['kind'] == 'p' and cfg.get('equations', {}).get('render'):
            x = with_eq_marks(x)
        if cfg['figures'].get('txbxCaptions') and x['kind'] == 'p':
            x, tcaps, tdrop = txbx_cuts(cfg, x)
            for c in tdrop:
                res['log'].append('picture label text box left out of the text: ' + c)
                res.setdefault('changes', []).append('picture label (Word text box) left out: "%s"' % c)
            if claimed.get(bi):
                x = dict(x, images=[im for im in x['images'] if im['file'] not in claimed[bi]])
        if x['kind'] == 'p' and SRCLINE.match(x['text']) and re.match(r'(?i)heading|title', x.get('wstyle') or ''):
            x = dict(x, wstyle='BodyText')  # a "Source:" line typed in a heading style: set as a Source line
            res['log'].append('Source line in a heading style set as text: ' + x['text'][:50])
        for gl in glued.get(bi, []):
            x = cut_label(x, gl)
            res['log'].append('title line picture label "%s" moved out of the paragraph into the picture caption' % gl)
        if bi in fig_titles and x['kind'] == 'p' and x['text'].strip() and not x['images']:
            ft = fig_titles[bi] if isinstance(fig_titles[bi], dict) else {'mode': fig_titles[bi]}
            if ft['mode'] == 'moved':  # a label line whose words are the caption of a picture (figCaptions)
                res['log'].append('title line "%s" moved into a picture caption' % x['text'].strip()[:60])
                continue
            tt, tr = x['text'].strip(), runs_of(x)
            caps = [(c['text'], [[c['text'], False, bool(c.get('italic')), False, False]]) for c in ft['captions']] if ft.get('captions') else [(tt, tr)]
            if ft.get('captions'):
                res['log'].append('title line "%s" set as caption(s): %s%s' % (tt[:60], ' | '.join(c[0] for c in caps), ' - ' + ft['note'] if ft.get('note') else ''))
                res.setdefault('figQueries', []).append('title line "%s" -> caption(s) "%s"%s' % (tt, '" / "'.join(c[0] for c in caps), ' (' + ft['note'] + ')' if ft.get('note') else ''))
            if ft['mode'] == 'next':
                pending_title.extend(caps)
            else:  # title typed under the picture(s): caption of the last figure(s), one caption per picture
                fis = [q for q, it0 in enumerate(res['items']) if it0['s'] == 'FIGURE'][-len(caps):]
                if len(fis) < len(caps):
                    raise SystemExit('ERROR figTitles %d: fewer figures before this title line than captions' % bi)
                for fi, (ct, cr0) in reversed(list(zip(fis, caps))):
                    res['items'].insert(fi + 1, fig_caption_item(cfg, res['items'][:fi + 1], ct, cr0))
                    res['log'].append('title line under figure %s set as its caption: %s' % (res['items'][fi]['file'], ct[:50]))
                renumber_fig_captions(cfg, res['items'])  # captions inserted from the back: numbers follow their position
            continue
        if x['kind'] == 'table':
            ps = table_paras(x)
            t0 = ps[0]['text'] if ps else ''
            if not any(p['text'].strip() for p in ps) and not any(p.get('images') for p in ps):
                res['log'].append('left out: empty table (%d x %d, no text in any cell)' % (len(x['rows']), len(x['rows'][0]['cells']) if x['rows'] else 0))
                res.setdefault('queries', []).append('empty table in Word (%d rows, no text) left out' % len(x['rows']))
                continue
            if len(x['rows']) == 1 and P.get('unitBannerTable') and re.search(P['unitBannerTable'], t0) and res['banner'] is None:
                res['banner'] = [p['text'] for p in ps]
                continue
            if len(x['rows']) == 1 and P.get('unitContents') and re.search(P['unitContents'], t0) and res['contents'] is None:
                res['contents'] = [p['text'] for p in ps]
                continue
            def cellp(p):
                p = pic_text(cfg, p)
                if cfg.get('equations', {}).get('mode') == 'text' and p.get('math'):
                    p = with_eq_text(B, p, bool(cfg['equations'].get('stacked')), bool(cfg['equations'].get('fractionPictures')))[0]
                elif cfg.get('equations', {}).get('render') and p.get('math'):
                    p = with_eq_marks(p)
                d = {'text': p['text'], 'runs': runs_of(p)}
                if p.get('jc') in ('center', 'right'):
                    d['jc'] = p['jc']  # Word cell alignment (publisher keeps centred cells centred)
                if p.get('images'):
                    d['images'] = [i['file'] for i in p['images']]
                if p.get('eqs'):
                    d['eqs'] = p['eqs']
                if p.get('picText'):
                    d['picText'] = True
                return d
            rows = [{'header': r['header'], 'cells': [{'span': c['span'], 'paras': [cellp(p) for p in c['paras']]} for c in r['cells']]} for r in x['rows']]
            empt = [k for k, r in enumerate(rows) if k and not any(p['text'].strip() or p.get('images') for c in r['cells'] for p in c['paras'])]
            if empt:  # a row with no text and no picture (the author's spacer): left out
                rows = [r for k, r in enumerate(rows) if k not in empt]
                res['log'].append('table: %d empty row(s) left out' % len(empt))
            nci = sum(len(p.get('images') or []) for r in rows for c in r['cells'] for p in c['paras'])
            if nci:
                res['log'].append('table: %d picture(s) inside cells placed in their cells' % nci)
            if rows and not any(r['header'] for r in rows) and cfg['table'].get('firstRowHeaderIfBold'):
                first = [p for c in x['rows'][0]['cells'] for p in c['paras'] if p['text'].strip()]
                if first and all(all(r[1] for r in p['runs'] if r[0].strip()) for p in first):
                    rows[0]['header'] = True
                elif len(rows) >= 3 and len(x['rows'][0]['cells']) >= 2 and all(c['paras'] and c['paras'][0]['text'].strip() for c in x['rows'][0]['cells']) \
                        and all(len(p['text']) <= 60 and not re.search(r'\d', re.sub(r'\([^)]*\)', '', p['text'])) and p['text'][:1].isupper()
                                and not p['text'].rstrip().endswith('.') for p in first):
                    rows[0]['header'] = True  # first row = short column titles (Word left them unbold): bold, repeated header
                    res['log'].append('table: first row of column titles set as the header row: ' + ' | '.join(p['text'] for p in first)[:60])
            if rows and not any(r['header'] for r in rows) and cfg['table'].get('firstRowHeaderAlways') and len(rows) >= 2 \
                    and len(x['rows'][0]['cells']) >= 2 and not any(p.get('images') for c in x['rows'][0]['cells'] for p in c['paras']) \
                    and not any(p.get('images') for r0 in x['rows'] for c in r0['cells'] for p in c['paras']):
                rows[0]['header'] = True  # publisher: the first row of every data table is the (black) header row
            tbl = {'s': 'TABLE', 'grid': x['grid_pt'], 'rows': rows}
            cps = [p for r in rows for c in r['cells'] for p in c['paras']]
            if any(p.get('picText') for p in cps):
                res['log'].append('equation picture(s) in a table typed out as live text: ' + ' | '.join(p['text'][:40] for p in cps if p.get('picText')))
                res.setdefault('changes', []).append('equation pictures typed out as text (please proofread): ' + ' | '.join(p['text'] for p in cps if p.get('picText')))
            if any(p.get('images') for p in cps) and sum(len(p['text']) for p in cps if not re.match(P['figureCaption'], p['text'])) < 40:
                tbl['frameless'] = 'pictures'  # Word table used to lay out pictures + captions: no cell rules
            elif any(p.get('eqs') or p.get('picText') for p in cps) and len(x['grid_pt']) <= 3:
                tbl['frameless'] = 'equations'  # equation + number layout table: no cell rules
            res['items'].append(tbl)
            continue
        t = x['text']
        lead_term = None
        if bi in (u.get('dropText') or []):  # junk text (e.g. chart labels from Word text boxes) next to a picture: picture kept
            res['log'].append('text left out, picture kept: ' + t[:60])
            t = ''
        if x['images'] and cfg['text'].get('skipParaPattern') and re.match(cfg['text']['skipParaPattern'], t):
            t = ''  # a picture paragraph whose only text is junk (Symbol-font bullets): the picture alone
        crops = cfg['figures'].get('crops') or {}
        for im in x['images']:
            spec = image_table(cfg, im['file'])
            if spec is not None:  # a picture of a table: typed out and set as a real table (added text, logged)
                if spec.get('mergedInto'):
                    res['log'].append('table picture %s: rows typed into the table of %s' % (im['file'], spec['mergedInto']))
                    continue
                res['items'].extend(image_table_items(spec))
                res['log'].append('table picture %s replaced by a typed table (%d rows)%s' % (im['file'], len(spec['rows']),
                                  ', caption: ' + spec['caption'][:50] if spec.get('caption') else ''))
                for dq in spec.get('doubts') or []:
                    res.setdefault('tableQueries', []).append('%s: %s' % (im['file'], dq))
                continue
            cr = crops.get(im['file'])
            if cr and cr.get('split'):  # one picture holding several figures, each with its own printed title: one figure each
                for pi in range(len(cr['parts'])):
                    res['items'].append({'s': 'FIGURE', 'file': im['file'], 'w': im['w_pt'], 'h': im['h_pt'], 'part': pi})
                    if (cr.get('titles') or [None] * 99)[pi]:
                        res['items'].append(fig_caption_item(cfg, res['items'], cr['titles'][pi], None))
                res['log'].append('figure %s: split into %d figures, printed titles cropped off and set as captions: %s' % (
                    im['file'], len(cr['parts']), ' | '.join(cr.get('titles') or [])))
                continue
            res['items'].append({'s': 'FIGURE', 'file': im['file'], 'w': im['w_pt'], 'h': im['h_pt']})
            if cfg['figures'].get('wrap') and len(x['images']) == 1 and t.strip() and wrap_ok(cfg['figures'], {'w': im.get('w_pt'), 'h': im.get('h_pt'), 'x': im.get('h') if im.get('hRel') in ('column', 'margin', 'page') else None}):
                res['items'][-1]['wrap'] = True
            fkey = '%d:%s' % (bi, im['file'])
            if pending_title:  # the author's title line above the picture becomes its caption below (Ch 1 pattern)
                tt, tr = pending_title.pop(0)
                res['items'].append(fig_caption_item(cfg, res['items'], tt, tr))
                res['log'].append('title line above figure %s set as its caption below: %s' % (im['file'], tt[:50]))
                if cr and cr.get('title'):
                    res['log'].append('figure %s: title printed in the picture cropped off (same as the title line)' % im['file'])
            elif cr and cr.get('title'):  # title printed in the picture (cropped off), set as caption: added text, logged
                res['items'].append(fig_caption_item(cfg, res['items'], cr['title'], None))
                res['log'].append('figure %s: printed title cropped off and set as caption: %s' % (im['file'], cr['title'][:50]))
            elif fkey in fig_caps:  # caption for this placed picture (from a heading/label, or the editor's wording)
                fc = fig_caps[fkey]
                res['items'].append(fig_caption_item(cfg, res['items'], fc['text'], caption_runs(fc['text'], fc.get('italic'))))
                res['log'].append('figure %s: caption %s: %s' % (im['file'], 'written by the editor (author to approve)' if fc.get('editor') else 'from the text', fc['text'][:60]))
                if fc.get('editor'):
                    res.setdefault('figQueries', []).append('caption written by the editor for %s (please approve): "%s"' % (im['file'], fc['text']))
            elif cr and cr.get('caption'):  # caption read from a screenshot by the editor: added text, logged
                cap = cr['caption']
                res['items'].append({'s': 'FIGCAP', 'text': cap, 'runs': [[cap, False, False, False, False]], 'added': True})
                res['log'].append('figure %s: cropped into %d part(s), caption added from the image: %s' % (im['file'], len(cr['parts']), cap[:50]))
            if cr and cr.get('source'):  # printed source line cropped off the picture: kept as a Source line under the caption
                res['items'].append({'s': 'BODY', 'text': cr['source'], 'runs': [[cr['source'], False, False, False, False]], 'added': True})
                res['log'].append('figure %s: printed source line cropped off and set as text: %s' % (im['file'], cr['source'][:50]))
        if not t.strip():
            continue
        ws, runs = x.get('wstyle') or '', runs_of(x)
        if cfg['text'].get('stripEdges'):  # Word layout tabs/spaces at the start/end of a paragraph (layout only)
            lead = re.match(r'^[ \t\u00a0]*\t[ \t\u00a0]*(?==)', t)  # "<tabs>= 0.56×2 = 1.12": tabs align the = column (editor kept them)
            runs = strip_runs(runs)
            if lead:
                runs = [[lead.group(0).replace(' ', '').replace('\u00a0', ''), False, False, False, False]] + runs
            t = ''.join(r[0] for r in runs)
            if not t.strip():
                continue
        if u.get('allAs') and x['kind'] == 'p':  # unit option: every paragraph one class (e.g. a References unit -> REF)
            res['items'].append({'s': u['allAs'], 'text': t, 'runs': runs, 'bi': bi})
            continue
        hr = heading_rule(cfg, u, bi, x, t, runs, labels, hstate)
        if hr:
            s, runs, hlab = hr
            if cfg['headings'].get('titleCase'):
                runs, chg = title_case_runs(runs, len(hlab) + 1)
            t = ''.join(r[0] for r in runs)
            res['items'].append({'s': s, 'text': t, 'runs': runs, 'bi': bi, 'rule': 'heading'})
            res.setdefault('headingText', {})[str(bi)] = t
            continue
        tr = text_rule(cfg, x, t) if cfg.get('textRules') else None
        if tr:
            s = tr['s']
            if tr.get('bold'):
                runs = [[r[0], True] + list(r[2:]) for r in runs]
            if tr.get('tabMarker'):
                runs = tab_marker(runs, tr['re'])
            if tr.get('joinTitle') and re.match(tr['joinTitle'], t):  # number-only heading ("Practical: 1.6") + its title line
                for q in range(bi + 1, min(bi + 3, u['end'] + 1)):
                    nx = B[q]
                    if nx['kind'] != 'p' or nx['images']:
                        break
                    if not nx['text'].strip():
                        continue
                    runs = runs + [[' ', False, False, False, False]] + strip_runs(runs_of(nx))
                    for q2 in range(bi + 1, q + 1):
                        consumed.add(q2)
                    res['log'].append('heading number and its title line joined: ' + nx['text'].strip()[:50])
                    break
            if tr.get('joinCont'):  # title continued in the next Word paragraph ("... Determination of Fat" / "in Relation to ...")
                for q in range(bi + 1, min(bi + 3, u['end'] + 1)):
                    nx = B[q]
                    if nx['kind'] != 'p' or nx['images']:
                        break
                    if not nx['text'].strip():
                        continue
                    rs2 = [r for r in nx['runs'] if r[0].strip()]
                    nt = nx['text'].strip()
                    if rs2 and all(r[1] for r in rs2) and len(nt) <= 90 and re.match(tr['joinCont'], nt) and not text_rule(cfg, nx, nt):
                        runs = runs + [[' ', False, False, False, False]] + strip_runs(runs_of(nx))
                        for q2 in range(bi + 1, q + 1):
                            consumed.add(q2)
                        res['log'].append('heading continued on the next Word line joined: ' + nt[:50])
                    break
            if tr.get('joinNext'):  # "(Tillage, Sowing ...)" subtitle line under a heading: same paragraph, forced line break
                for q in range(bi + 1, min(bi + 3, u['end'] + 1)):
                    nx = B[q]
                    if nx['kind'] != 'p' or nx['images']:
                        break
                    if not nx['text'].strip():
                        continue
                    if re.match(tr['joinNext'], nx['text']):
                        runs = runs + [['\n', False, False, False, False]] + strip_runs(runs_of(nx))
                        consumed.add(q)
                        for q2 in range(bi + 1, q):
                            consumed.add(q2)
                        res['log'].append('subtitle line joined to its heading with a line break: ' + nx['text'].strip()[:50])
                    break
            if bi in labels and labels[bi][0] == 'number' and s in ('NUMLIST', 'NUMLIST2', 'BODY'):
                lab = labels[bi][2] + '\t'  # Word's automatic number is shown too ("2. 2) Double seam ..." as in Word)
                runs = [[lab, False, False, False, False]] + runs
            t = ''.join(r[0] for r in runs)
            item = {'s': s, 'text': t, 'runs': runs, 'bi': bi, 'rule': tr.get('name', tr['re'][:20])}
            if tr.get('lvl'):
                item['lvl'] = tr['lvl']
            if x.get('eqs'):
                item['eqs'] = x['eqs']
            if x.get('eqText'):
                item['eqText'] = True
            res['items'].append(item)
            continue
        if P.get('unitHeading') and re.match(P['unitHeading'], t):
            res['log'].append('unit heading paragraph used as title source: ' + t[:60])
            if not res['title']:
                res['title'] = re.sub(P['unitHeading'], '', t).strip(' :\t')
            continue
        # captions and review-group labels first: authors often tag them with a Word heading style
        is_h1w = bool(re.match(P['h1WordStyle'], ws))
        if is_h1w and section == 'review' and not re.match(P['figureCaption'], t) and not re.match(P['tableCaption'], t):
            pass  # a Word Heading 1 ends the review section (handled by the H1 branch below)
        if section == 'review' and not is_h1w and len(t) < 80 and (re.match(P['questionGroup'], t) or re.match(P['h2WordStyle'], ws)) \
                and not re.match(P['numbered'], t):
            s = 'H3'
        elif section == 'review' and not is_h1w and re.match(P['numbered'], re.sub(P['typedBullet'], '', t)):
            if re.match(P['typedBullet'], t):
                t2 = re.sub(P['typedBullet'], '', t); runs = trim_runs(runs, len(t) - len(t2)); t = t2
            s = 'QUESTION'
        elif section == 'review' and not is_h1w and re.match(r'^(\(?[a-e]\)|[a-e]\.|Ans(wer)?\s*[:.])\s*', t):
            s = 'QOPTION'
        elif re.match(P['figureCaption'], t):
            s = 'FIGCAP'
        elif re.match(P['tableCaption'], t) and (re.match(r'^Table\s*[\d.]+[A-Za-z]?\s*[.:\-\u2013]', t) or (len(t) <= 120 and not t.rstrip().endswith('.'))):
            s = 'TABCAP'  # (a sentence that only starts with "Table 2 brings together ..." stays body text)
        elif infer and head_level(cfg, x, t) is None and re.match(r'^\d+\.\d+(\.\d+)?\s+[A-Z][^.;:]{1,80}$', t.strip()) and not x.get('num') and section is None:
            s = 'H2'  # "3.3 Tilapia" typed in a body style among the chapter's numbered sub-headings
            res['log'].append('numbered sub-heading in a body style set as heading: ' + t[:50])
        elif infer and (head_level(cfg, x, t) is not None or seq_heading(t, last_h1_num, x)):
            hl = head_level(cfg, x, t)
            if hl is None:
                hl = prev_h1_level or 2
                res['log'].append('numbered line continues the section numbers, set as heading: ' + t[:50])
            if bi in labels and labels[bi][0] == 'number':  # Word auto-number on a heading: typed in
                lab = labels[bi][2] + ' '
                t, runs = lab + t, [[lab, False, False, False, False]] + runs
            ts = t.strip()
            if ts.endswith(':'):
                s = 'LABEL'
            elif re.match(r'^\d+\.\d+', ts):
                s = 'H2'
            elif re.match(r'^\d+[.)]\s*\S', ts):
                # "1. Term" under an unnumbered heading of a HIGHER Word level = list item (editor Ch 1); else a section heading
                num = int(re.match(r'^(\d+)', ts).group(1))
                # a list run starts at "1." under an unnumbered higher heading and continues 2., 3. ...; any other number = section heading
                if last_unnum is not None and last_unnum < hl and (num == 1 or num == list_next):
                    s, list_next = 'NUMHEAD', num + 1
                else:
                    s, list_next = 'H1', None
            elif re.match(r'^[A-Z][.)]\s+\S', ts):
                s = 'LETHEAD'
            else:
                prev = res['items'][-1]['s'] if res['items'] else None
                if prev == 'H1' and prev_h1_level is not None and hl > prev_h1_level:
                    s = 'H2'  # stacked deeper heading directly under a heading ("Ancient Origins")
                else:
                    s = 'H1'
                    last_unnum, list_next = hl, None
            if s == 'H1':
                prev_h1_level = hl
                mnum = re.match(r'^(\d+)[.)]\s', ts)
                if mnum:
                    last_h1_num = int(mnum.group(1))
                low = ts.lower()
                section = 'review' if re.search(P['reviewSection'], low) else ('refs' if re.search(P['refsSection'], low) else ('summary' if 'summary' in low else None))
        elif re.match(P['h1WordStyle'], ws):
            s = 'H1'
            low = t.lower()
            section = 'review' if re.search(P['reviewSection'], low) else ('refs' if re.search(P['refsSection'], low) else ('summary' if 'summary' in low else None))
        elif re.match(P['h2WordStyle'], ws):
            s = 'H2'
        elif bi in labels and labels[bi][0] == 'number' and section == 'refs' and cfg.get('references', {}).get('removeNumbers'):
            s = 'REF'
        elif bi in labels and labels[bi][0] == 'number':
            lab = labels[bi][2] + '\t'
            t, runs = lab + t, [[lab, False, False, False, False]] + runs
            s = 'QUESTION' if section == 'review' else ('REF' if section == 'refs' else ('NUMLIST2' if labels[bi][1] and not (cfg.get('lists') or {}).get('flattenWordLevels') else 'NUMLIST'))
        elif section == 'refs' and (x.get('num') or re.match(P['typedBullet'], t)) and looks_like_ref(t) and (cfg.get('references', {}).get('removeNumbers') or cfg.get('references', {}).get('sort')):
            s = 'REF'  # bulleted reference list -> plain reference lines (sorted with the others)
            if re.match(P['typedBullet'], t):
                t2 = re.sub(P['typedBullet'], '', t); runs = trim_runs(runs, len(t) - len(t2)); t = t2
        elif x.get('num') or re.match(P['typedBullet'], t):
            s = 'BULLET2' if (bi in labels and labels[bi][1] > 0) else 'BULLET'
            typed_ch = None
            if re.match(P['typedBullet'], t):
                t2 = re.sub(P['typedBullet'], '', t)
                cut = len(t) - len(t2)
                typed_ch = t[:cut].strip()[:1] or None
                t, runs = t2, trim_runs(runs, cut)
                res['log'].append('typed bullet removed (auto bullet instead): ' + t[:40])
            if section != 'summary':
                runs0 = runs
                runs = lead_bold(cfg, runs, t)
                lead_term = None
                if cfg['text'].get('boldRunInTermsWhen') and runs != runs0:
                    m_lb = re.match(cfg['text']['runInPattern'], t)
                    if m_lb and not any(c_b for c_b in _bold_chars(runs0, len(m_lb.group(0))) if c_b):
                        lead_term = m_lb.group(0)  # bold added by lead_bold (Word has none): list_rules_after_nest may undo it
            if cfg['styles'].get('strict') or cfg['bullets'].get('typed'):
                # no auto-bullet style may be created: the author's bullet character is typed, then a tab (editor's Ch 1)
                raw = (labels.get(bi) or ('', 0, ''))[2] or ''
                mf = (cfg['bullets'].get('markerFonts') or {}).get(raw[:1])  # e.g. Wingdings arrow kept in Wingdings (editor)
                ch = typed_ch or (raw[:1] if mf else _map_pua(raw)[:1]) or '\u2022'
                ch = (cfg['bullets'].get('typedMap') or {}).get(ch, ch) if not mf else ch
                mf = mf or (cfg['bullets'].get('markerFonts') or {}).get(ch)  # a mapped marker may need its symbol font (Word 'o' -> Wingdings arrow)
                if not ch.strip() or ord(ch) < 32:
                    ch = '\u2022'
                t, runs = ch + '\t' + t, [[ch + '\t', False, False, False, False]] + runs
                if mf:
                    res.setdefault('_markerFont', {})[len(res['items'])] = mf
        elif P.get('equation') and re.match(P['equation'], t):
            s = 'EQUATION'
        elif section == 'review' and re.match(P['questionGroup'], t):
            s = 'H3'
        elif section == 'review' and re.match(P['numbered'], t):
            s = 'QUESTION'
        elif section == 'refs' and (re.match(P['numbered'], t) or len(t) > 20) and looks_like_ref(t):
            s = 'REF'
        else:
            s = 'BODY'
        if infer and s in ('H1', 'H2', 'NUMHEAD', 'LETHEAD', 'LABEL'):  # stray spaces around Word headings (layout only)
            while runs and not runs[0][0].strip():
                runs = runs[1:]
            if runs:
                runs = [[runs[0][0].lstrip()] + list(runs[0][1:])] + runs[1:]
            t = ''.join(r[0] for r in runs)
        item = {'s': s, 'text': t, 'runs': runs, 'bi': bi}
        if s in ('BULLET', 'BULLET2') and lead_term:
            item['leadBoldTerm'] = lead_term
        if (res.get('_markerFont') or {}).get(len(res['items'])):
            item['markerFont'] = res['_markerFont'].pop(len(res['items']))
        if bi in labels:
            item['wlvl'] = min(2, labels[bi][1])
        if x.get('eqs'):
            item['eqs'] = x['eqs']
        if x.get('eqText'):
            item['eqText'] = True
        res['items'].append(item)
    emit_groups(10 ** 9)
    def take_fracs(d):
        fr = [r[5] for r in d.get('runs') or [] if len(r) > 5 and isinstance(r[5], dict)]
        if fr:
            d['fracs'] = fr
            d['runs'] = [list(r[:5]) for r in d['runs']]
    for it in res['items']:
        take_fracs(it)
        if it['s'] == 'TABLE':
            for r in it['rows']:
                for c in r['cells']:
                    for pp in c['paras']:
                        take_fracs(pp)
    if infer and not any(i['s'] == 'H1' for i in res['items']):
        # only decimal headings ("3.1. Introduction", "3.3.1 Water Supply"): the top decimal level is Subhead-1
        depth = lambda t: len(re.match(r'^(\d+(?:\.\d+)*)', t.strip()).group(1).split('.')) if re.match(r'^\d', t.strip()) else 99
        hs = [i for i in res['items'] if i['s'] == 'H2']
        if hs:
            top = min(depth(i['text']) for i in hs)
            for i in hs:
                if depth(i['text']) == top:
                    i['s'] = 'H1'
            res['log'].append('no Subhead-1 level in Word: %d top decimal headings set as Subhead-1' % sum(1 for i in hs if i['s'] == 'H1'))
    if infer:
        structure_pass(cfg, res)
    if cfg['text'].get('fixGluedSentences'):
        ng = 0
        for it in res['items']:
            if 'runs' in it:
                it['runs'], q = glued_runs(it['runs']); ng += q
                it['text'] = ''.join(r[0] for r in it['runs'])
            if it['s'] == 'TABLE':
                for row in it['rows']:
                    for c in row['cells']:
                        for pp in c['paras']:
                            pp['runs'], q = glued_runs(pp['runs']); ng += q
                            pp['text'] = ''.join(r[0] for r in pp['runs'])
        if ng:
            res['log'].append('%d missing space(s) after a full stop inserted ("carps.Indian" -> "carps. Indian")' % ng)
    if cfg['text'].get('smartQuotes'):
        nq = 0
        for it in res['items']:
            if 'runs' in it:
                it['runs'], q = smart_quotes_runs(it['runs']); nq += q
                it['text'] = ''.join(r[0] for r in it['runs'])
            if it['s'] == 'TABLE':
                for row in it['rows']:
                    for c in row['cells']:
                        for pp in c['paras']:
                            pp['runs'], q = smart_quotes_runs(pp['runs']); nq += q
                            pp['text'] = ''.join(r[0] for r in pp['runs'])
        if nq:
            res['log'].append('%d straight quote(s) set as typographic quotes' % nq)
    finish_refs(cfg, res['items'])
    for it in res['items']:
        if it['s'] in ('TABCAP', 'FIGCAP') and '  ' in it['text']:
            t2 = re.sub(r' {2,}', ' ', it['text'])
            it['runs'] = squeeze_runs(it['runs']); it['text'] = t2
    it_ = res['items']
    k = 0
    while k < len(it_):  # typed numbered lists ("1.  Prepare ...", "2.  Wash ...") in a body style: a real numbered list
        m0 = re.match(r'^1[.)]\s+\S', it_[k].get('text') or '') if it_[k]['s'] == 'BODY' else None
        j = k
        while m0 and j + 1 < len(it_) and it_[j + 1]['s'] == 'BODY' and re.match(r'^%d[.)]\s+\S' % (j - k + 2), it_[j + 1].get('text') or ''):
            j += 1
        if m0 and j > k:
            for q in range(k, j + 1):
                it_[q]['s'], it_[q]['lvl'] = 'NUMLIST', 1
                t0 = it_[q]['text']; t1 = re.sub(r'^(\d+[.)])\s+', r'\1 ', t0)  # "1.  Prepare" -> "1. Prepare" (one space -> the list tab)
                if t1 != t0 and it_[q].get('runs') and it_[q]['runs'][0][0].startswith(t0[:len(t0) - len(t1) + len(re.match(r'^\d+[.)]\s+', t0).group(0))]):
                    r0 = it_[q]['runs'][0]; r0[0] = re.sub(r'^(\d+[.)])\s+', r'\1 ', r0[0]); it_[q]['text'] = t1
            res['log'].append('typed numbered list (%d items) set as a numbered list: %s' % (j - k + 1, it_[k]['text'][:40]))
            k = j
        k += 1
    k = 0
    while k < len(it_):  # a figure's "Source:" line typed 1-2 paragraphs below it: set directly under the figure (+ caption)
        if it_[k]['s'] == 'BODY' and SRCLINE.match(it_[k].get('text') or ''):
            j = k - 1
            while j >= 0 and k - j <= 3 and it_[j]['s'] == 'BODY' and not SRCLINE.match(it_[j].get('text') or ''):
                j -= 1
            if 0 <= j < k - 1 and it_[j]['s'] in ('FIGURE', 'FIGCAP') and k - j <= 3:
                if it_[j]['s'] == 'FIGURE' and j + 1 < len(it_) and it_[j + 1]['s'] == 'FIGCAP':
                    j += 1
                if j < k - 1:
                    src_it = it_.pop(k)
                    it_.insert(j + 1, src_it)
                    res['log'].append('Source line moved up under its figure: ' + src_it['text'][:50])
        k += 1
    for k in range(len(it_)):
        if it_[k]['s'] == 'TABLE' and (k == 0 or it_[k - 1]['s'] != 'TABCAP'):
            for q in (k + 1, k + 2):
                if q < len(it_) and it_[q]['s'] == 'TABCAP' and (q + 1 >= len(it_) or it_[q + 1]['s'] != 'TABLE'):
                    cap = it_.pop(q); it_.insert(k, cap)
                    res['log'].append('table caption moved above its table: ' + cap['text'][:50])
                    break
    if cfg['figures'].get('titleKeep'):  # a short line right above a figure, no closing stop = the figure's title: kept with it
        nt = 0
        for k in range(len(it_) - 1):
            t0 = (it_[k].get('text') or '').strip()
            if it_[k]['s'] == 'BODY' and it_[k + 1]['s'] == 'FIGURE' and t0 and len(t0) <= 160 and not re.search(r'[.:;,]$', t0) \
                    and not re.match(r'^\s*Source\s*:', t0, re.I) and not re.match(r'^.{2,40}\s[\u2013-]\s', t0):  # not a Source line / 'Term \u2013 text' list item
                it_[k]['figTitle'] = True; nt += 1
        if nt:
            res['log'].append('%d figure title line(s) kept with their figure' % nt)
    lmc = cfg['table'].get('landscapeMinCols')
    for k in range(len(it_)):
        if it_[k]['s'] == 'TABLE':
            it_[k]['landscape'] = bool(lmc and len(it_[k]['grid']) >= lmc and k > 0 and it_[k - 1]['s'] == 'TABCAP' and not it_[k].get('upright'))
    if cfg['captions'].get('normalizeLabels'):
        nl = 0
        for it in res['items']:
            if it['s'] in ('FIGCAP', 'TABCAP') and it.get('runs'):
                t2, cut, nlab, q = norm_caption_label(it['text'], u['n'])
                if nlab and t2 != it['text']:
                    orig = it['text'][:cut].strip()
                    it['runs'] = replace_span(it['runs'], 0, cut, nlab)
                    it['text'] = ''.join(r[0] for r in it['runs'])
                    nl += 1
                    res.setdefault('changes', []).append('caption label "%s" -> "%s"' % (orig, nlab.strip()))
                if q:
                    res.setdefault('queries', []).append(q)
        if nl:
            res['log'].append('%d caption label(s) set as "Figure N.N." / "Table N.N." (book form)' % nl)
    lab = cfg['captions'].get('figureLabel')
    if lab:
        nl = 0
        for it in res['items']:
            if it['s'] == 'FIGCAP':
                t2 = relabel_caption(it['text'], lab)
                if t2 != it['text']:
                    cut = len(it['text']) - len(t2)
                    it['runs'] = [[t2[:len(lab)], False, False, False, False]] + trim_runs(it['runs'], len(it['text']) - len(t2) + len(lab))
                    it['text'] = t2; nl += 1
        if nl:
            res['log'].append('%d figure caption label(s) set to "%s N." (book style)' % (nl, lab))
    if cfg['text'].get('nbspToSpace'):  # Word sentences glued with no-break spaces cannot break: a line wider than the column
        nn = 0                            # never fits (story overset). Keep them only next to a digit ("5 kg", "6.45 m")
        def nb(t):
            return re.sub(r'(?<!\d)\u00a0(?!\d)', ' ', t)
        for it in res['items']:
            if 'runs' in it and '\u00a0' in it.get('text', ''):
                new = [[nb(r[0])] + list(r[1:]) for r in it['runs']]
                nn += sum(a[0] != b[0] for a, b in zip(new, it['runs']))
                it['runs'] = new; it['text'] = ''.join(r[0] for r in new)
            if it['s'] == 'TABLE':
                for row in it['rows']:
                    for c in row['cells']:
                        for pp in c['paras']:
                            if '\u00a0' in pp['text']:
                                pp['runs'] = [[nb(r[0])] + list(r[1:]) for r in pp['runs']]; pp['text'] = ''.join(r[0] for r in pp['runs'])
        if nn:
            res['log'].append('no-break spaces between words set as normal spaces in %d run(s) (layout only)' % nn)
    if cfg['text'].get('mathAlphaToItalic'):  # 𝐴 𝑉 𝜌 (Unicode math italic, typed as text): plain letter in italic
        nm = 0
        for it in res['items']:
            if 'runs' in it and any(ord(ch) >= 0x1D400 for ch in it.get('text', '')):
                it['runs'], q = math_alpha_runs(it['runs']); nm += q
                it['text'] = ''.join(r[0] for r in it['runs'])
            if it['s'] == 'TABLE':
                for row in it['rows']:
                    for c in row['cells']:
                        for pp in c['paras']:
                            if any(ord(ch) >= 0x1D400 for ch in pp['text']):
                                pp['runs'], q = math_alpha_runs(pp['runs']); nm += q
                                pp['text'] = ''.join(r[0] for r in pp['runs'])
        if nm:
            res['log'].append('%d math-italic character(s) set as plain letters in italic' % nm)
    # textRules listAfterH1: lines of this rule directly under a Subhead-1 (until another kind of line) are that
    # heading's list (body, bold - editor's "Objective 1: ..." list); the same lines later on are headings
    k = 0
    it_ = res['items']
    names = set(r.get('name') for r in (cfg.get('textRules') or []) if r.get('listAfterH1'))
    while names and k < len(it_):
        if it_[k]['s'] == 'H1':
            j = k + 1
            while j < len(it_) and it_[j].get('rule') in names and (j == k + 1 or it_[j].get('bi', 0) == it_[j - 1].get('bi', -9) + 1):  # a blank Word line ends the list
                it_[j]['s'] = 'BODY'
                it_[j]['runs'] = [[r[0], True] + list(r[2:]) for r in it_[j]['runs']]
                j += 1
            if j > k + 1:
                res['log'].append('%d line(s) under "%s" set as its list (bold body)' % (j - k - 1, it_[k]['text'][:30]))
            k = j
        else:
            k += 1
    if (cfg.get('equations') or {}).get('numberTab'):  # author's dash leader before an equation number -> one right tab
        neq = 0
        for it in res['items']:
            rr = it.get('runs') or []
            t0 = it.get('text') or ''
            m = re.search(r'[ \t\u00a0]*-{3,}[ \t\u00a0]*((?:(?:\(\s*[\dA-Za-z.]{1,5}\s*\)[ \t\u00a0]*){1,3})|(?:eq(?:n)?\.?\s*\d+[A-Za-z]?)|(?:\d{1,2}[A-Za-z]?\.?))[ \t\u00a0,.]*$', t0, re.I)
            if m and it['s'] in ('BODY', 'NUMLIST', 'NUMLIST2'):
                it['runs'] = replace_span(rr, m.start(), m.start(1), '\t')
                it['text'] = ''.join(r[0] for r in it['runs'])
                for m2 in reversed(list(re.finditer(r'[ \t\u00a0]*-{3,}[ \t\u00a0]*', it['text']))):  # any other dash leader on the line
                    it['runs'] = replace_span(it['runs'], m2.start(), m2.end(), ' ')
                it['text'] = ''.join(r[0] for r in it['runs'])
                it['eqNumTab'] = True; neq += 1
        if neq:
            res['log'].append('%d equation number(s): dash leader set as a right tab' % neq)
            res.setdefault('changes', []).append('%d dash leader(s) before equation numbers replaced by a right tab (layout)' % neq)
    for it in res['items']:  # lines laid out with tabs mid-text (diagram labels, flow lines): never stretched
        t0 = (it.get('text') or '').strip('\t ')
        if it['s'] == 'BODY' and t0.count('\t') >= 2:
            it['tabLine'] = True
    runin_labels(cfg, res)
    bold_line_in_numbered_list(cfg, res, B)
    for fx in hstate.get('fixed', []):
        res.setdefault('changes', []).append('heading number completed with the chapter number (author query): ' + fx)
        res['log'].append('heading number completed: ' + fx)
    sub_marker_nest(cfg, res, B)
    list_rules_after_nest(cfg, res, B)
    if (cfg.get('lists') or {}).get('keepBoldLabels'):  # "• Anabe or foot rot" (bold label item) never ends a page alone
        its = res['items']
        for k, it in enumerate(its[:-1]):
            rr = [r for r in it.get('runs') or [] if r[0].strip() and not re.match(r'^[\s\u2022\uf000-\uf0ff]+$', r[0])]
            if it['s'] in ('BULLET', 'BULLET2', 'NUMLIST', 'NUMLIST2') and rr and all(r[1] for r in rr) and len((it.get('text') or '').strip()) <= 70 \
                    and its[k + 1]['s'] in ('BULLET', 'BULLET2', 'NUMLIST', 'NUMLIST2', 'BODY'):
                it['keepNext'] = True
    ipat = cfg['text'].get('italicPatterns')
    if ipat:  # publisher sets fixed Latin phrases in italic ("et al.") everywhere: formatting only, words unchanged
        rx = re.compile('|'.join(ipat))
        def ital(runs):
            text = ''.join(r[0] for r in runs)
            spans = [(m.start(), m.end()) for m in rx.finditer(text)]
            if not spans:
                return runs, 0
            out, pos = [], 0
            for r in runs:
                t, a = r[0], pos
                cuts = sorted(set([0, len(t)] + [max(0, min(len(t), v - a)) for sp in spans for v in sp]))
                for c0, c1 in zip(cuts, cuts[1:]):
                    if c1 > c0:
                        inside = any(s0 <= a + c0 and a + c1 <= s1 for s0, s1 in spans)
                        out.append([t[c0:c1], r[1], bool(r[2]) or inside] + list(r[3:]))
                pos += len(t)
            return out, len(spans)
        nit = 0
        for it in res['items']:
            if it.get('runs'):
                it['runs'], k0 = ital(it['runs']); nit += k0
            if it['s'] == 'TABLE':
                for row in it['rows']:
                    for c in row['cells']:
                        for pp in c['paras']:
                            if pp.get('runs'):
                                pp['runs'], k0 = ital(pp['runs']); nit += k0
        if nit:
            res['log'].append('%d fixed Latin phrase(s) set in italic (text.italicPatterns)' % nit)
    LS = cfg.get('lists') or {}
    if LS.get('markerFollowsLabel'):  # "1.<tab>Levelling:" - the number takes the run-in label's bold/italic (editor)
        for it in res['items']:
            rr = it.get('runs') or []
            if it['s'] in ('NUMLIST', 'NUMLIST2') and len(rr) >= 2 and re.match(r'^\s*\(?[0-9ivxa-z]{1,4}[.)]\t$', rr[0][0]) and rr[1][1] and not rr[0][1]:
                rr[0] = [rr[0][0], rr[1][1], rr[1][2]] + list(rr[0][3:])
            elif it['s'] in ('NUMLIST', 'NUMLIST2') and rr and re.match(r'^\s*\(?[0-9ivxa-z]{1,4}[.)]\t', rr[0][0]) and not rr[0][1] and len(rr) > 1 and rr[1][1]:
                m0 = re.match(r'^\s*\(?[0-9ivxa-z]{1,4}[.)]\t', rr[0][0]).group(0)
                if len(rr[0][0]) > len(m0):
                    it['runs'] = [[m0, rr[1][1], rr[1][2]] + list(rr[0][3:]), [rr[0][0][len(m0):]] + list(rr[0][1:])] + rr[1:]
    if cfg['text'].get('subheadKeep'):  # own-line bold sub-head ("Primary tillage equipment") never ends a page alone
        for k, it in enumerate(res['items']):
            rs = [r for r in it.get('runs') or [] if r[0].strip()]
            t0 = (it.get('text') or '').strip()
            if it['s'] == 'BODY' and rs and all(r[1] for r in rs) and 2 < len(t0) <= 100 and not t0.endswith('.') and k + 1 < len(res['items']):
                it['subhead'] = True
            elif it['s'] == 'BODY' and 2 < len(t0) <= 60 and not t0.endswith('.') and k + 1 < len(res['items']) \
                    and res['items'][k + 1]['s'] in ('TABLE', 'NUMLIST', 'NUMLIST2', 'BULLET', 'BULLET2'):
                it['subhead'] = True  # "Procedure", "Observation tables: ..." lead-in: stays with its table / list
    if LS.get('nestUnderTypedNumbers'):
        # editor: under a typed "1) Term: ..." item, its sub-items ((i), a), 1.) are level 2 and its run-in / sub-head
        # paragraphs keep the item's text indent, until "2)" (same marker), a heading or the next figure-free numbered run
        it_ = res['items']
        k = 0
        while k < len(it_):
            m = re.match(r'^\s*(\d{1,2})([.)])\t', it_[k].get('text') or '')
            rr = [r for r in it_[k].get('runs') or [] if r[0].strip()]
            if it_[k]['s'] in ('NUMLIST',) and m and len(rr) > 1 and any(r[1] for r in rr[:3]) and len(it_[k]['text']) > int(LS.get('shortAsBody') or 0):
                n0, d0 = int(m.group(1)), m.group(2)
                j = k + 1
                while j < len(it_):
                    t1 = it_[j].get('text') or ''
                    if it_[j]['s'] in ('H1', 'H2'):
                        break
                    m1 = re.match(r'^\s*(\d{1,2})([.)])\t', t1)
                    if m1 and m1.group(2) == d0 and it_[j]['s'] in ('NUMLIST', 'BODY'):
                        break
                    j += 1
                for q in range(k + 1, j):  # a long plain paragraph (no run-in label) ends the item's region
                    x1 = it_[q]
                    rr1 = [r for r in x1.get('runs') or [] if r[0].strip()]
                    if x1['s'] == 'BODY' and len(x1.get('text') or '') > 160 and not (rr1 and rr1[0][1]):
                        j = q
                        break
                for q in range(k + 1, j):
                    x1 = it_[q]
                    if x1['s'] in ('NUMLIST', 'NUMLIST2', 'BULLET', 'BULLET2'):
                        x1['nest'] = 2
                        x1.pop('bodyStyle', None)
                    elif x1['s'] == 'BODY':
                        x1['nest'] = 1
                k = j
            else:
                k += 1
    if LS.get('shortAsBody') and not cfg['headings'].get('infer'):
        # editor: one-line list items keep their marker + tab in the body style; long items hang (list style)
        k, nb = 0, 0
        it_ = res['items']
        TC = int(LS.get('twoColumnMaxChars') or 0)
        LK = ('BULLET', 'BULLET2', 'NUMLIST', 'NUMLIST2')
        while k < len(it_):
            if it_[k]['s'] in LK and not it_[k].get('nest'):
                j = k
                while j < len(it_) and it_[j]['s'] in LK and not it_[j].get('nest'):
                    j += 1
                if all(len(it_[q]['text']) <= int(LS['shortAsBody']) for q in range(k, j)):  # the whole list is one-line items
                    for q in range(k, j):
                        it_[q]['bodyStyle'] = True; nb += 1
                k = j
            else:
                k += 1
        if TC:  # runs of very short items of one kind: two per line (editor: "knapsack sprayer  hand atomizer")
            k, npair = 0, 0
            while k < len(it_):
                j = k
                while j < len(it_) and it_[j]['s'] == it_[k]['s'] and it_[j]['s'] in ('BULLET', 'BULLET2') and len(it_[j]['text']) <= TC and not it_[j].get('eqs') and not it_[j].get('nest'):
                    j += 1
                if j - k >= int(LS.get('twoColumnMinItems', 4)):
                    run = it_[k:j]
                    merged = []
                    for q in range(0, len(run), 2):
                        A = run[q]
                        if q + 1 < len(run):
                            Bq = run[q + 1]
                            A = dict(A, text=A['text'] + '\t' + Bq['text'], runs=A['runs'] + [['\t', False, False, False, False]] + Bq['runs'], twoCol=True, bodyStyle=True)
                            npair += 1
                        merged.append(A)
                    it_[k:j] = merged
                    k += len(merged)
                else:
                    k = max(j, k + 1)
            if npair:
                res['log'].append('%d pairs of short list items set two per line' % npair)
        res['log'].append('%d short list item(s) in the body style (marker + tab, no hanging indent)' % nb)
    if cfg['figures'].get('placeAtFirstMention'):
        place_figures_at_mention(cfg, res['items'], res['log'])
    if cfg['text'].get('chemFormulas'):
        nch = 0
        for it in res['items']:
            if 'runs' in it:
                it['runs'], k = chem_runs(it['runs']); nch += k
            if it['s'] == 'TABLE':
                for row in it['rows']:
                    for c in row['cells']:
                        for pp in c['paras']:
                            pp['runs'], k = chem_runs(pp['runs']); nch += k
        if nch:
            res['log'].append('chemical formulas: %d characters set as sub/superscript' % nch)
    if u.get('noBanner'):
        res['noBanner'] = True
    if u.get('speciesBlock') is not None or u.get('titleRuns'):
        trn = [[res['title'], True, False, False, False]]
        if u.get('speciesBlock') is not None:
            sp = strip_runs(runs_of(B[u['speciesBlock']]))
            trn += [[' ', True, False, False, False]] + [[r[0], True, r[2]] + list(r[3:]) for r in sp]
        res['titleRuns'] = u.get('titleRuns') or trn
    figs = sum(1 for i in res['items'] if i['s'] == 'FIGURE')
    caps = sum(1 for i in res['items'] if i['s'] == 'FIGCAP')
    tabs = sum(1 for i in res['items'] if i['s'] == 'TABLE')
    tcaps = sum(1 for i in res['items'] if i['s'] == 'TABCAP')
    res['queries'] = res.get('queries') or []
    if figs != caps:
        res['queries'].append('figures %d but figure captions %d - check figureCaption pattern / missing images' % (figs, caps))
    if tabs != tcaps:
        res['queries'].append('tables %d but table captions %d' % (tabs, tcaps))
    if not res['title']:
        res['queries'].append('no unit title found - set titles.%d in the config' % u['n'])
    return res


CHEM_SUB = re.compile(r'(?<![A-Za-z])(CO2|O2|H2O2|H2O|NO3|NO2|NH4|NH3|SO4|PO4|HCO3|CO3|CH4|N2O|N2|H2S|H2|PQH2|FADH2|Mn4CaO5|H2PO4|HPO4|H3BO3|MoO4|C\d{1,2}H\d{1,3}(?:[A-Z][a-z]?\d*)*)(?![a-z0-9])')
CHEM_SUP = re.compile(r'(?<![A-Za-z])(Ca|Mg|Fe|Zn|Mn|Cu|Co|Ni|K|Na|H|Al|Cl|NH4|NO3|SO4|PO4|HCO3|CO3|OH|NADP|NAD|FAD|P680|P700|e)(\d?[+\u2212-])(?![A-Za-z0-9])')


def chem_runs(runs):
    """Set digits of common formulas (CO2, H2O, NO3 ...) as subscript and ion charges (Ca2+, H+, NO3-) as superscript.
    Formatting only: the characters stay the same."""
    text = ''.join(r[0] for r in runs)
    flags = [None] * len(text)  # 'sub' / 'sup'
    for m in CHEM_SUB.finditer(text):
        for k in range(m.start(1), m.end(1)):
            if text[k].isdigit():
                flags[k] = 'sub'
    for m in re.finditer(r'\((?:OH|NH2|CH3)\)(\d)', text):  # B(OH)4, Fe(OH)3
        flags[m.start(1)] = 'sub'
    for m in re.finditer(r'(?<![A-Za-z])(?:HPO4|MoO4|SO4|CO3)\s(\d[+\u2212-])(?![A-Za-z0-9])', text):  # "HPO4 2-" typed with a space
        for k in range(m.start(1), m.end(1)):
            flags[k] = 'sup'
    for m in ISOTOPE.finditer(text):  # Δ13C, 13CO2, 15N: mass number superscript
        for k in range(m.start(1), m.end(1)):
            flags[k] = 'sup'
    for m in CHEM_SUP.finditer(text):
        sym = m.group(1)
        nxt = text[m.end(2):m.end(2) + 1]
        if m.group(1) == 'e' and m.group(2) not in ('-', '\u2212'):
            continue  # only the electron e- / e−
        if m.group(2).endswith('-') and (sym in ('H', 'K', 'Co') or nxt == '-'):
            continue  # "H-bond", "K-", "Co-" are not ions; "Ca2+-dependent" keeps its superscript charge
        for k in range(m.start(2), m.end(2)):
            flags[k] = 'sup'
    if not any(flags):
        return runs, 0
    out, pos = [], 0
    for r in runs:
        t = r[0]
        i = 0
        while i < len(t):
            f = flags[pos + i]
            j = i
            while j < len(t) and flags[pos + j] == f:
                j += 1
            seg = [t[i:j], r[1], r[2], r[3] or f == 'sup', r[4] or f == 'sub']
            out.append(seg)
            i = j
        pos += len(t)
    return out, sum(1 for f in flags if f)


ISOTOPE = re.compile(r'(?:(?<=\u0394)|(?<![A-Za-z0-9.]))(13|14|15|18)(?=C(?![a-z])|N(?![a-z])|O(?![a-z])|H(?![a-z]))')


def missing_glyphs(cfg, res):
    """Characters used in the unit that the body font cannot show (checked with fontTools against the font files in
    cfg.text.glyphCheckFonts). Returned as a list of code points; the build gives them the fallback font."""
    paths = [p for p in cfg['text'].get('glyphCheckFonts', []) if os.path.exists(p)]
    if not paths:
        return []
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return []
    cmap = set()
    for p in paths:
        try:
            cmap |= set(TTFont(p, fontNumber=0, lazy=True)['cmap'].getBestCmap().keys())
        except Exception:
            pass
    chars = set()
    def add(t):
        for ch in t:
            if ord(ch) > 0x7f:
                chars.add(ord(ch))
    for it in res['items']:
        add(it.get('text', ''))
        if it['s'] == 'TABLE':
            for row in it['rows']:
                for c in row['cells']:
                    for pp in c['paras']:
                        add(pp['text'])
    for t in (res.get('banner') or []) + (res.get('contents') or []):
        add(t)
    skip = set(range(0x2070, 0x20a0)) | set(range(0xf000, 0xf100)) | {0xb2, 0xb3, 0xb9, 0xfffc, 0x16, 0xe000, 0xe002, 0xe003}  # converted by the build (0xe000 = equation picture mark)
    return sorted(c for c in chars if c not in cmap and c not in skip)


REFNUM = re.compile(r'^\s*(\[\d+\]|\d+[.)])\s*')


def ref_key(t):
    t = re.sub(r'^(the|a|an)\s+', '', t.strip().lower())
    t = re.sub(r'[^a-z0-9 ]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def looks_like_ref(t):
    """In a references section everything is a reference except a lead-in sentence ("The following textbooks ...:")."""
    t = t.strip()
    if not t:
        return False
    if t.endswith(':') or re.match(r'^(The|These|This|Following|Below|Readers|Students|For further)\b', t):
        return False
    return True


def finish_refs(cfg, items):
    """References: optional number removal + A-Z sort of each run of consecutive REF items."""
    R = cfg.get('references', {})
    if R.get('removeNumbers'):
        for it in items:
            if it['s'] == 'REF':
                m = REFNUM.match(it['text'])
                if m:
                    it['runs'] = trim_runs(it['runs'], len(m.group(0)))
                    it['text'] = it['text'][len(m.group(0)):]
    if R.get('sort'):
        out, i = [], 0
        while i < len(items):
            if items[i]['s'] != 'REF':
                out.append(items[i]); i += 1; continue
            j = i
            while j < len(items) and items[j]['s'] == 'REF':
                j += 1
            out += sorted(items[i:j], key=lambda x: ref_key(x['text']))
            i = j
        items[:] = out
    return items


def place_figures_at_mention(cfg, items, log):
    """Editor rule (Unit 2): a figure goes right after the paragraph that FIRST mentions it ("Fig. 5", "Figure 5"),
    within the same Subhead-1 section; a mention inside a list -> after that list, unless the mention is a lead-in ending ':'.
    Figure + caption move as one block; text order is unchanged. Each figure is placed once."""
    pat = re.compile(r'\b(Figure|Figs?\.|Charts?)\s*(\d+(?:\.\d+)?(?:\s*(?:,|and|&|-|\u2013)\s*\d+(?:\.\d+)?)*)')
    capre = re.compile(r'^(Figure|Fig\.|Chart)\s*(\d+(?:\.\d+)?)')
    caps = [it for it in items if it['s'] == 'FIGCAP']
    LISTS = ('BULLET', 'BULLET2', 'NUMLIST', 'NUMLIST2')
    for cap in caps:
        i = next(k for k, it in enumerate(items) if it is cap) - 1  # figure index
        if i < 0 or items[i]['s'] != 'FIGURE':
            continue
        m = capre.match(cap['text'])
        if not m:
            continue
        num = m.group(2)
        a = i
        while a > 0 and items[a - 1]['s'] != 'H1':
            a -= 1
        b = i + 2
        while b < len(items) and items[b]['s'] != 'H1':
            b += 1
        target = None
        for k in range(a, b):
            if k in (i, i + 1) or items[k]['s'] not in ('BODY', 'EQUATION') + LISTS:
                continue
            if any(num in re.findall(r'\d+(?:\.\d+)?', mm.group(2)) for mm in pat.finditer(items[k].get('text', ''))):
                target = k
                break
        if target is None:
            continue
        end = target
        if items[target]['s'] in LISTS:
            while end + 1 < b and items[end + 1]['s'] in LISTS and end + 1 != i:
                end += 1
        if end == i - 1:
            continue  # already in place
        block = items[i:i + 2]
        del items[i:i + 2]
        pos = end + 1 if end < i else end - 1
        items[pos:pos] = block
        if items[pos - 1].get('text', '').rstrip().endswith(':'):
            items[pos - 1]['noKeep'] = True
        log.append('figure %s placed after its first mention ("%s")' % (num, items[pos - 1].get('text', '')[:45]))
    return items


def cut_label(x, sub):
    """Block x without the label text `sub` (picture labels glued into a paragraph); runs follow the text."""
    t = x['text']
    a = t.rfind(sub)
    if a < 0:
        raise SystemExit('ERROR gluedLabels: "%s" not found in block text' % sub)
    b = a + len(sub)
    runs, pos = [], 0
    for r in x.get('runs') or []:
        r0, r1 = pos, pos + len(r[0])
        keep = r[0][:max(0, min(a, r1) - r0)] + r[0][max(0, b - r0):] if r1 > a and r0 < b else r[0]
        if keep:
            runs.append([keep] + list(r[1:]))
        pos = r1
    return dict(x, text=t[:a] + t[b:], runs=runs)


def caption_runs(text, italic):
    """Runs of a caption text with the given substrings in italic (scientific names)."""
    runs, rest = [], text
    marks = sorted(set(italic or []), key=len, reverse=True)
    while rest:
        hit = None
        for m in marks:
            k = rest.find(m)
            if k >= 0 and (hit is None or k < hit[0]):
                hit = (k, m)
        if not hit:
            runs.append([rest, False, False, False, False]); break
        if hit[0]:
            runs.append([rest[:hit[0]], False, False, False, False])
        runs.append([hit[1], False, True, False, False])
        rest = rest[hit[0] + len(hit[1]):]
    return runs


def trim_runs(runs, cut):
    out = []
    for r in runs:
        if cut <= 0:
            out.append(r)
        elif len(r[0]) <= cut:
            cut -= len(r[0])
        else:
            out.append([r[0][cut:]] + r[1:])
            cut = 0
    return out


# ---------------------------------------------------------------- images
def squeeze_runs(runs):
    out = []
    prev_space = False
    for r in runs:
        t = ''
        for ch in r[0]:
            if ch == ' ' and prev_space:
                continue
            prev_space = (ch == ' ')
            t += ch
        if t:
            out.append([t] + r[1:])
    return out


def fig_caption_text(n, title, lab=None):
    """Caption of an added/moved figure title, numbered per unit like the editor's Ch 1: 'Fig. 3. Title'."""
    return '%s %d. %s' % (lab or 'Fig.', n, title.strip())


def renumber_fig_captions(cfg, items):
    """Auto-numbered captions (autoNum) get their number from their position: captions before them + 1."""
    n = 0
    for it in items:
        if it['s'] != 'FIGCAP':
            continue
        n += 1
        if it.get('autoNum'):
            old = it['runs'][0][0]
            lab = fig_caption_text(n, '', cfg['captions'].get('figureLabel'))
            it['runs'][0][0] = lab
            it['text'] = lab + it['text'][len(old):]


def fig_caption_item(cfg, items_before, title, runs):
    """FIGCAP item for figure title text (from the picture or a title line), number = captions so far in the unit + 1."""
    n = sum(1 for it in items_before if it['s'] == 'FIGCAP') + 1
    lab = fig_caption_text(n, '', cfg['captions'].get('figureLabel'))
    runs = [[r[0], False] + list(r[2:]) for r in runs] if runs else [[title.strip(), False, False, False, False]]
    while runs and not runs[0][0].strip():
        runs.pop(0)
    if runs:
        runs[0][0] = runs[0][0].lstrip()
    return {'s': 'FIGCAP', 'text': lab + title.strip(), 'runs': [[lab, False, False, False, False]] + runs, 'added': True, 'autoNum': True}


CAPLBL = re.compile(r'^\s*(Figure|Fig\.?|Table)\s*[.:]?\s*(\d+)\s*(?:\.\s*(\d+)(?:\s*\.\s*(\d+))?)?\s*(?:[.:\-\u2013]\s*)*')


def norm_caption_label(t, n):
    """captions.normalizeLabels: 'Figure3.2.' / 'Fig 4.1 .' / 'Figure 4.4.:' / 'Table6. 3.' / 'Fig10.2:' -> 'Figure 3.2. ' /
    'Table 6.3. ' (publisher's Ch 1-2 form). A number without the chapter part ('Table 13.' in chapter 6) gets it
    ('Table 6.13.'). Returns (text, label_end_in_old_text, new_label, query or None)."""
    m = CAPLBL.match(t)
    if not m or not t[m.end():m.end() + 1].strip() and m.end() < len(t):
        return t, 0, None, None
    kind = 'Table' if m.group(1) == 'Table' else 'Figure'
    q = None
    if m.group(3) is None:
        num = '%d.%s' % (n, m.group(2))
        q = 'caption number without the chapter number: "%s" set as "%s %s."' % (t[:m.end()].strip(), kind, num)
    else:
        num = m.group(2) + '.' + m.group(3) + ('.' + m.group(4) if m.group(4) else '')
    lab = '%s %s. ' % (kind, num)
    return lab + t[m.end():], m.end(), lab, q


def relabel_caption(t, lab):
    """'Figure 3. Title' -> 'Fig. 3. Title' (lab = 'Fig.'); 'Chart' captions are left alone."""
    m = re.match(r'^(Figure|Fig\.?)\s*(?=\d)', t)
    if not m:
        return t
    return lab + ' ' + t[m.end():]


def trim_white(path, pad_frac, min_margin_frac):
    """Crop uniform white margins of an image file in place (keeps pad_frac padding). Returns new (w, h) or None."""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return None
    im = Image.open(path)
    rgb = im.convert('RGB')
    w, h = rgb.size
    diff = ImageChops.difference(rgb, Image.new('RGB', rgb.size, (255, 255, 255))).convert('L').point(lambda v: 255 if v > 12 else 0)
    bb = diff.getbbox()
    if not bb:
        return None
    mx = (bb[0] + (w - bb[2])) / float(w)
    my = (bb[1] + (h - bb[3])) / float(h)
    if mx < min_margin_frac and my < min_margin_frac:
        return None
    px, py = int(w * pad_frac), int(h * pad_frac)
    box = (max(0, bb[0] - px), max(0, bb[1] - py), min(w, bb[2] + px), min(h, bb[3] + py))
    out = im.crop(box)
    dpi = (300, 300)
    out.save(path, dpi=dpi) if path.lower().endswith('.png') else out.save(path, dpi=dpi, quality=95)
    return out.size


def stamp_ppi(src, dst, ppi):
    """Copy an image, giving it a resolution when it has none (PNG pHYs / JPEG JFIF density). Pixels unchanged."""
    with open(src, 'rb') as f:
        b = f.read()
    if b[:8] == b'\x89PNG\r\n\x1a\n' and b[12:16] == b'IHDR':
        if b.find(b'pHYs', 0, 4096) < 0:
            ppm = int(round(ppi / 0.0254))
            data = b'pHYs' + struct.pack('>IIB', ppm, ppm, 1)
            chunk = struct.pack('>I', 9) + data + struct.pack('>I', zlib.crc32(data) & 0xffffffff)
            b = b[:33] + chunk + b[33:]
        px = struct.unpack('>II', b[16:24])
    elif b[:2] == b'\xff\xd8':
        if b[6:11] == b'JFIF\x00' and (b[13] == 0 or struct.unpack('>H', b[14:16])[0] in (0, 1, 72, 96)):
            b = b[:13] + bytes([1]) + struct.pack('>HH', ppi, ppi) + b[18:]
        px = jpeg_size(b)
    else:
        try:  # GIF / BMP / TIFF: same pixels as a PNG (InDesign builds here take PNG/JPEG); EMF/WMF stay unsupported
            from PIL import Image
            with Image.open(src) as im:
                im2 = im.convert('RGBA' if im.mode in ('P', 'RGBA', 'LA') and 'transparency' in im.info or im.mode == 'RGBA' else 'RGB')
                im2.save(dst, format='PNG', dpi=(ppi, ppi))
                return list(im2.size)
        except Exception:
            shutil.copyfile(src, dst)
            return None
    with open(dst, 'wb') as f:
        f.write(b)
    return list(px)


def link_name(n, f):
    """Name of a picture's copy in Links: unit prefix; GIF/BMP/TIFF become .png (converted by stamp_ppi)."""
    base, ext = os.path.splitext(f)
    return 'u%02d_%s' % (n, base + '.png' if ext.lower() in ('.gif', '.bmp', '.tif', '.tiff') else f)


def jpeg_size(b):
    i = 2
    while i < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        mk = b[i + 1]
        if mk in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack('>HH', b[i + 5:i + 9])
            return (w, h)
        i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    return (0, 0)


# ---------------------------------------------------------------- commands
def unit_of(cfg, n):
    for u in find_units(cfg, blocks(cfg)):
        if u['n'] == n:
            return u
    sys.exit('ERROR unit %d not found (run: wordbook.py units %s)' % (n, cfg['_path']))


def cmd_prep(cfg, n, quiet=False):
    B = blocks(cfg)
    u = unit_of(cfg, n)
    res = classify(cfg, B, u)
    if u.get('droppedTail'):
        a, b = u['droppedTail']
        txt = ' / '.join(B[q]['text'][:40] for q in range(a, b + 1) if B[q]['text'].strip())
        res['queries'].append('text after the unit end (looks like the next unit\'s cover, not typeset): ' + txt[:160])
    links = os.path.join(cfg['outDir'], 'Links')
    os.makedirs(links, exist_ok=True)
    crops = cfg['figures'].get('crops') or {}
    nsc = cfg['figures'].get('naturalScale') or 1.0
    tw0 = cfg['figures'].get('trimWhite')
    eqcfg = cfg.get('equations') or {}
    if eqcfg.get('render'):
        import importlib
        sys.path.insert(0, HERE)
        eqr = importlib.import_module('eqrender')
        eqr.set_vocab([b.get('text', '') for b in B if b.get('kind') == 'p'])
    for it in res['items']:
        if it.get('eqs') and eqcfg.get('render'):  # Word equations -> pictures in the MathType default look (Times New Roman)
            for k, m in enumerate(it['eqs']):
                t2, ch = eqr.space_words(m['tex'])
                for a0, b0 in ch:
                    res.setdefault('changes', []).append('equation words spaced (Word equation editor ran them together): "%s" -> "%s"' % (a0, b0))
                nm = 'u%02d_eq_%d_%d.%s' % (n, it.get('bi', 0), k, 'pdf' if eqcfg.get('vector', True) else 'png')
                try:
                    w0, h0, d0 = eqr.render_eq(t2, os.path.join(links, nm), eqcfg.get('size', 10), eqcfg.get('dpi', 600))
                except Exception as e:
                    res['queries'].append('equation could not be rendered (%s): %s' % (str(e).splitlines()[0][:80], m.get('linear', '')[:80]))
                    m['file'] = None
                    continue
                m['file'], m['w'], m['h'], m['depth'], m['tex2'] = nm, w0, h0, d0, t2
                m['px'] = list(jpeg_or_png_size(os.path.join(links, nm))) if nm.endswith('.png') else [w0, h0]
        if it['s'] == 'TABLE' and eqcfg.get('render'):
            tcount = res.setdefault('_teq', [0])
            for r in it['rows']:
                for c in r['cells']:
                    for pp in c['paras']:
                        for k, m in enumerate(pp.get('eqs') or []):
                            t2, ch = eqr.space_words(m['tex'])
                            tcount[0] += 1
                            nm = 'u%02d_eq_t%d.%s' % (n, tcount[0], 'pdf' if eqcfg.get('vector', True) else 'png')
                            try:
                                m['w'], m['h'], m['depth'] = eqr.render_eq(t2, os.path.join(links, nm), eqcfg.get('size', 10), eqcfg.get('dpi', 600))
                                m['file'], m['px'] = nm, (list(jpeg_or_png_size(os.path.join(links, nm))) if nm.endswith('.png') else [m['w'], m['h']])
                                m['tex2'] = t2
                            except Exception as e:
                                m['file'] = None
                                res['queries'].append('equation in a table could not be rendered: ' + m.get('linear', '')[:60])
        if it['s'] == 'FIGURE' and it.get('parts') and it['file'] not in crops:  # picture group row (side by side)
            for pt in it['parts']:
                name = link_name(n, pt['file'])
                pt['px'] = stamp_ppi(os.path.join(cfg['workDir'], 'parse', 'images', pt['file']), os.path.join(links, name), cfg['figures']['ppiIfMissing'])
                pt['file'] = name
                if pt['px'] and tw0:
                    ns = trim_white(os.path.join(links, name), tw0.get('pad', 0.01), tw0.get('minMargin', 0.04))
                    if ns:
                        if pt.get('w'):
                            pt['w'] = pt['w'] * ns[0] / float(pt['px'][0])
                        pt['px'] = list(ns)
                if pt.get('w'):
                    pt['w'] = round(pt['w'] * nsc, 1)
                if not pt['px']:
                    res['queries'].append('image %s is not PNG/JPEG (EMF/WMF?) - convert it first' % name)
            it['parts'] = [pt for pt in it['parts'] if pt['px']]
            if not it['parts']:
                it['px'] = None
                continue
            it['file'], it['px'] = it['parts'][0]['file'], it['parts'][0]['px']
            if len(it['parts']) == 1:
                it['w'] = it['parts'][0]['w']
                del it['parts']
            continue
        if it['s'] == 'FIGURE' and it['file'] in crops:  # screenshot: keep only the figure parts (editor's crop boxes)
            from PIL import Image, ImageDraw
            cr, parts = crops[it['file']], []
            im = Image.open(os.path.join(cfg['workDir'], 'parse', 'images', it['file'])).convert('RGB')
            W0, H0 = im.size
            if cr.get('erase'):  # printed title inside the drawing's rows: painted white on the copy (original untouched)
                dr = ImageDraw.Draw(im)
                for eb in cr['erase']:
                    dr.rectangle([int(eb[0] * W0), int(eb[1] * H0), int(eb[2] * W0), int(eb[3] * H0)], fill=(255, 255, 255))
            boxes = cr.get('parts') or [[0, 0, 1, 1]]
            sel = [it['part']] if 'part' in it else range(len(boxes))
            for pi in sel:
                box = boxes[pi]
                pc = im.crop((int(box[0] * W0), int(box[1] * H0), int(box[2] * W0), int(box[3] * H0))).convert('RGB')
                nm = 'u%02d_%s_%d.png' % (n, os.path.splitext(it['file'])[0], pi + 1)
                tmp = os.path.join(links, '_tmp_' + nm)
                pc.save(tmp)
                px = stamp_ppi(tmp, os.path.join(links, nm), cfg['figures']['ppiIfMissing'])
                os.remove(tmp)
                if cr.get('widths'):
                    pw = cr['widths'][pi]
                else:  # natural size: the author's width for the kept part (a picture under its cut-off title keeps its size)
                    col = cfg['figures'].get('maxWidth') or 396
                    w0 = it.get('w') or col
                    pw = min(col, max(w0 * (box[2] - box[0]), min(w0, 0.6 * col)))
                    if len(sel) > 1:  # parts side by side in one line
                        pw = min(pw, (col - (cfg['figures'].get('partGap') or 0) * (len(sel) - 1)) / float(len(sel)))
                parts.append({'file': nm, 'px': px, 'w': round(pw, 1)})
            it['parts'], it['px'] = parts, parts[0]['px']
            it['file'] = parts[0]['file']
            continue
        if it['s'] == 'TABLE':  # pictures inside table cells: copied to Links like figures
            for r in it['rows']:
                for c in r['cells']:
                    for p in c['paras']:
                        if p.get('images'):
                            p['images'] = [{'file': link_name(n, f), 'px': stamp_ppi(os.path.join(cfg['workDir'], 'parse', 'images', f), os.path.join(links, link_name(n, f)), cfg['figures']['ppiIfMissing'])} for f in p['images']]
        if it['s'] == 'FIGURE':
            name = link_name(n, it['file'])
            it['px'] = stamp_ppi(os.path.join(cfg['workDir'], 'parse', 'images', it['file']), os.path.join(links, name), cfg['figures']['ppiIfMissing'])
            it['file'] = name
            tw = cfg['figures'].get('trimWhite')
            if it['px'] and tw:
                ns = trim_white(os.path.join(links, name), tw.get('pad', 0.01), tw.get('minMargin', 0.04))
                if ns:
                    res['log'].append('figure %s: white margins trimmed %dx%d -> %dx%d' % (name, it['px'][0], it['px'][1], ns[0], ns[1]))
                    if it.get('w'):
                        it['w'] = it['w'] * ns[0] / float(it['px'][0])  # natural size follows the trimmed picture
                    it['px'] = list(ns)
            if it.get('w') and nsc != 1.0:
                it['w'] = round(it['w'] * nsc, 1)  # editor's sizing: the author's Word size x naturalScale (never wider than the column)
            if not it['px']:
                res['queries'].append('image %s is not PNG/JPEG (EMF/WMF?) - convert it first' % name)
    if cfg['text'].get('chemFormulas'):
        for key in ('banner', 'contents'):
            if res.get(key):
                res[key + 'Runs'] = [chem_runs([[t, False, False, False, False]])[0] for t in res[key]]
    res['missingGlyphs'] = missing_glyphs(cfg, res)
    for c in res['missingGlyphs']:
        res['queries'].append('character U+%04X "%s" is not in the body font - set in a fallback font (%s)' % (c, chr(c), ', '.join(cfg['text'].get('glyphFallbackFont') if isinstance(cfg['text'].get('glyphFallbackFont'), list) else [str(cfg['text'].get('glyphFallbackFont'))])))
    out = os.path.join(cfg['workDir'], 'u%02d_content.json' % n)
    save(out, res)
    from collections import Counter
    c = Counter(i['s'] for i in res['items'])
    if not quiet:
        print('unit %d "%s" blocks %d-%d -> %s' % (n, res['title'], u['start'], u['end'], out))
        print('  ' + ', '.join('%s %d' % kv for kv in sorted(c.items())))
        print('  unit banner: %s, "in this unit" box: %s' % (res['banner'] is not None, res['contents'] is not None))
        for q in res['queries']:
            print('  QUERY ' + q)
        for l in res['log'][:20]:
            print('  log ' + l)
    return out, res, u


def out_base(cfg, n, title):
    safe = re.sub(r'[\\/:*?"<>|]', '', title)[:60].strip()
    return os.path.join(cfg['outDir'], '%s %02d - %s' % (cfg['fileWord'], n, safe))


def cmd_build(cfg, n):
    content, res, u = cmd_prep(cfg, n)
    base = out_base(cfg, n, res['title'])
    if not os.path.abspath(base).replace('\\', '/').count('/output/'):
        sys.exit('ERROR outDir must be inside output/')
    pages = base + '_pages'
    if os.path.isdir(pages):
        for f in os.listdir(pages):
            if f.endswith('.jpg'):
                os.remove(os.path.join(pages, f))
    resolved = os.path.join(cfg['workDir'], 'config.resolved.json')  # defaults merged: the .jsx reads this
    save(resolved, cfg)
    r = subprocess.run([sys.executable, JSX, os.path.join(HERE, 'build_chapter.jsx'), resolved, content,
                        os.path.join(cfg['outDir'], 'Links'), base, str(n)], capture_output=True, text=True)
    out = (r.stdout or r.stderr).strip()
    print(out)
    if not out.startswith('OK'):
        print('STOPPED: build failed')
        print('RESULT: FAIL')
        return 1
    ok = cmd_verify(cfg, n, base, u) == 0
    pf = subprocess.run([sys.executable, JSX, os.path.join(HERE, 'preflight.jsx'), base + '.indd'], capture_output=True, text=True)
    pft = (pf.stdout or pf.stderr).strip()
    print(pft)
    allowed = cfg.get('preflightAllow', [])
    bad = [l for l in pft.splitlines() if l.startswith('PROBLEM') and not any(a in l for a in allowed)]
    if bad:
        ok = False
    if (cfg.get('equations') or {}).get('render') or (cfg.get('equations') or {}).get('mode') == 'text':
        write_eq_list(cfg, n, res)
    print('files: %s.indd / .idml%s, page images %s_pages/' % (base, '' if cfg.get('exportPdf') is False else ' / .pdf', base))
    print('RESULT: ' + ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


SUBS = dict(zip('₀₁₂₃₄₅₆₇₈₉⁰⁴⁵⁶⁷⁸⁹⁺⁻¹²³',
                '0123456789' + '0456789' + '+−' + '123'))


def words(s):
    for a, b in SUBS.items():
        s = s.replace(a, b)
    if any(ord(c) >= 0x1D400 or c == '\u210e' for c in s):  # math-italic letters are set as plain letters in italic
        s = ''.join((math_alpha(c) or (c,))[0] for c in s)
    s = s.replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'").replace('\u201f', "'")
    for ch in '\u0016￼●•\u25ba\u27a2\u25aa\u25e6\u200b\u000a ':
        s = s.replace(ch, ' ')
    s = re.sub('[\uf000-\uf0ff]', ' ', s)  # Symbol/Wingdings private-use bullets typed in Word
    s = re.sub(r'(?<![\w])-{3,}(?![\w])', ' ', s)  # dash leaders before equation numbers (set as a tab) are layout, not words
    return re.findall(r'\S+', s)


def contains(hay, needle):
    n = len(needle)
    for i in range(0, len(hay) - n + 1):
        if hay[i] == needle[0] and hay[i:i + n] == needle:
            return True
    return False


SRCLINE = re.compile(r'^\s*(Sources?|Source\s*/\s*Note)\s*:', re.I)  # 'Sources:' / 'Source/Note:' are Source lines too


def cmd_verify(cfg, n, base=None, u=None):
    verify_mode[0] = True
    try:
        return _cmd_verify(cfg, n, base, u)
    finally:
        verify_mode[0] = False


def _cmd_verify(cfg, n, base=None, u=None):
    B = blocks(cfg)
    u = u or unit_of(cfg, n)
    if base is None:
        base = out_base(cfg, n, load(os.path.join(cfg['workDir'], 'u%02d_content.json' % n))['title'])
    res = load(os.path.join(cfg['workDir'], 'u%02d_content.json' % n))
    src = []
    P = cfg['patterns']
    labels = list_labels(cfg, B)
    RC = cfg.get('references', {})
    refbuf, section, caps_src = [], None, []
    land_src, src_cap_last, prev_was_cap = [], [None], [False]
    tord = [0]
    land_out_all = []
    _inl = False
    for s0 in load(base + '_text.json'):
        if s0 == '@@LANDSCAPE@@':
            _inl = True
            continue
        if _inl and not re.match(P['tableCaption'], s0):
            land_out_all += words(s0)
    land_flags = [bool(it.get('landscape')) for it in res['items'] if it['s'] == 'TABLE']
    def flush():
        if not refbuf:
            return
        items = [{'s': 'REF', 'text': t, 'runs': [[t, False, False, False, False]]} for t in refbuf]
        finish_refs(cfg, items)
        for it in items:
            src.extend(words(it['text']))
        del refbuf[:]
    colon = set(res.get('colonBlocks') or [])
    crops = cfg['figures'].get('crops') or {}
    fig_titles = dict((int(k), v) for k, v in (u.get('figTitles') or {}).items())
    figlab = cfg['captions'].get('figureLabel')
    nfc, pend = [0], []  # figure captions so far (same numbering as classify), title lines waiting for their picture

    def add_figcap(title):
        nfc[0] += 1
        caps_src.append(' '.join(words(fig_caption_text(nfc[0], title, figlab))))
    glued = dict((int(k), v) for k, v in (u.get('gluedLabels') or {}).items())
    fig_caps = u.get('figCaptions') or {}
    tfr = typed_fractions(cfg, B, u)
    for bi in range(u['start'], u['end'] + 1):
        x = B[bi]
        if bi in tfr:
            if tfr[bi] is None:
                continue
            x = dict(tfr[bi], text=tfr[bi]['text'].replace(EQ_MARK, ' '))  # the fraction picture carries no words
        if skip_block(cfg, u, bi, x):
            continue
        for gl in glued.get(bi, []):
            x = cut_label(x, gl)
        if x['kind'] == 'p':
            x = pic_text(cfg, x)
        elif x['kind'] == 'table':
            x = dict(x, rows=[dict(r, cells=[dict(c, paras=[pic_text(cfg, p) for p in c['paras']]) for c in r['cells']]) for r in x['rows']])
        if cfg.get('equations', {}).get('mode') == 'text' and x['kind'] == 'p' and x.get('math'):
            x = with_eq_text(B, x, False, bool(cfg['equations'].get('fractionPictures')), True)[0]  # live-text equations checked word for word; fraction pictures carry no words
        elif cfg.get('equations', {}).get('mode') == 'text' and x['kind'] == 'table':
            x = dict(x, rows=[dict(r, cells=[dict(c, paras=[with_eq_text(B, p, False, bool(cfg['equations'].get('fractionPictures')), True)[0] if p.get('math') else p for p in c['paras']]) for c in r['cells']]) for r in x['rows']])
        if cfg['figures'].get('txbxCaptions') and x['kind'] == 'p':
            x, tcaps, _ = txbx_cuts(cfg, x)  # same cut as classify; captions move with their pictures: compared as a set
            for c in tcaps:
                nfc[0] += 1
                caps_src.append(' '.join(words(c)))
        if bi in fig_titles and x['kind'] == 'p' and x['text'].strip() and not x['images']:
            ft = fig_titles[bi] if isinstance(fig_titles[bi], dict) else {'mode': fig_titles[bi]}
            if ft['mode'] == 'moved':
                continue
            tts = [c['text'] for c in ft['captions']] if ft.get('captions') else [x['text'].strip()]
            if ft['mode'] == 'next':
                pend.extend(tts)
            else:
                for t0 in tts:
                    add_figcap(t0)
            continue
        if x['kind'] == 'p':
            for im in x['images']:
                spec = image_table(cfg, im['file'])
                if spec is not None:  # typed-out table picture: its cells are expected in the output at this place
                    if spec.get('mergedInto'):
                        continue
                    cap, tw = image_table_words(spec)
                    if cap and re.match(P['tableCaption'], cap):
                        caps_src.append(' '.join(words(cap)))
                    elif cap:
                        src.extend(words(cap))  # an unnumbered title is checked as running text
                    if len(spec['rows']) > 1 and tw and contains(land_out_all, tw):  # set on a rotated page
                        land_src.extend(tw)
                    else:
                        src.extend(tw)
                    continue
                cr = crops.get(im['file'], {})
                if cr.get('split'):
                    for t0 in cr.get('titles') or []:
                        if t0:
                            add_figcap(t0)
                elif pend:
                    add_figcap(pend.pop(0))
                elif cr.get('title'):
                    add_figcap(cr['title'])
                elif ('%d:%s' % (bi, im['file'])) in fig_caps:
                    add_figcap(fig_caps['%d:%s' % (bi, im['file'])]['text'])
                elif cr.get('caption'):
                    nfc[0] += 1
                    caps_src.append(' '.join(words(cr['caption'])))
                if cr.get('source'):
                    caps_src.append(' '.join(words(cr['source'])))
        if bi in colon:
            x = dict(x, text=x['text'].rstrip() + ':')
        if bi in (u.get('dropText') or []):
            x = dict(x, text='')
        if cfg['text'].get('fixGluedSentences'):
            if x['kind'] == 'p':
                x = dict(x, text=glued_text(x['text']))
            else:
                x = dict(x, rows=[dict(r, cells=[dict(c, paras=[dict(p0, text=glued_text(p0['text'])) for p0 in c['paras']]) for c in r['cells']]) for r in x['rows']])
        if x['kind'] == 'table' or (x['kind'] == 'p' and x['text'].strip()):
            pwc = prev_was_cap[0]
            prev_was_cap[0] = x['kind'] == 'p' and bool(re.match(P['tableCaption'], x['text']))
            if x['kind'] == 'table':
                prev_was_cap[0] = pwc  # read below for this table, then reset
        if x['kind'] == 'p' and re.match(P['h1WordStyle'], x.get('wstyle') or '') and not re.match(P['figureCaption'], x['text']) and not re.match(P['tableCaption'], x['text']):
            flush()
            low = x['text'].lower()
            section = 'review' if re.search(P['reviewSection'], low) else ('refs' if re.search(P['refsSection'], low) else None)
        is_h1 = x['kind'] == 'p' and re.match(P['h1WordStyle'], x.get('wstyle') or '')
        if section == 'refs' and x['kind'] == 'p' and re.match(P['h2WordStyle'], x.get('wstyle') or ''):
            flush()  # reference group label ("Textbooks", "Key Articles and Reviews"): each group is sorted on its own
        if x['kind'] == 'p' and cfg['captions'].get('normalizeLabels') and (re.match(P['tableCaption'], x['text']) or re.match(P['figureCaption'], x['text'])):
            x = dict(x, text=norm_caption_label(x['text'].strip(), u['n'])[0])
        if x['kind'] == 'p' and re.match(P['tableCaption'], x['text']):
            caps_src.append(' '.join(words(re.sub(r' {2,}', ' ', x['text']))))
            continue
        if x['kind'] == 'p' and SRCLINE.match(x['text']):  # "Source:" lines move with their figure: compared as a set
            caps_src.append(' '.join(words(x['text'])))
            continue
        if x['kind'] == 'p' and re.match(P['figureCaption'], x['text']):
            nfc[0] += 1
            lab = cfg['captions'].get('figureLabel')
            caps_src.append(' '.join(words(relabel_caption(x['text'], lab) if lab else x['text'])))  # figures (with captions) may be moved for page fill
            continue
        if section == 'refs' and x['kind'] == 'p' and x['text'].strip() and not looks_like_ref(x['text']):
            flush()  # a lead-in sentence between reference groups
        if section == 'refs' and not is_h1 and not re.match(P['h2WordStyle'], x.get('wstyle') or '') and x['kind'] == 'p' and x['text'].strip() and (RC.get('removeNumbers') or RC.get('sort')) \
                and (re.match(P['numbered'], x['text']) or (bi in labels and labels[bi][0] == 'number') or len(x['text']) > 20) \
                and looks_like_ref(x['text']):
            refbuf.append(x['text'])
            continue
        htx = (res.get('headingText') or {}).get(str(bi))
        if htx is not None and x['kind'] == 'p':  # headings.wordList / titleCase: same words as Word (case aside), number per chapter
            hw = words(re.sub(r'^\s*\d+(?:\s*\.\s*\d+)+\s*\.?\s*', '', x['text']))
            ow = words(re.sub(r'^\s*\d+(?:\.\d+)*\.\s*', '', htx))
            if [w.lower() for w in hw] != [w.lower() for w in ow]:
                print('  heading differs: WORD %s | INDD %s' % (x['text'][:80], htx[:80]))
                src += ['<heading-mismatch>']
            src += words(htx)
            continue
        if bi in labels and labels[bi][0] == 'number':
            src += words(labels[bi][2])
        if x['kind'] == 'table':
            tord[0] += 1 if not (len(x['rows']) == 1 and table_paras(x) and (re.search(P.get('unitBannerTable') or '^$', table_paras(x)[0]['text']) or re.search(P.get('unitContents') or '^$', table_paras(x)[0]['text']))) else 0
            tw = []
            for p in table_paras(x):
                tw.extend(words(p['text']))
            is_land = len(x['rows']) > 1 and bool(tw) and contains(land_out_all, tw)
            if is_land:
                pv = B[bi - 1] if bi - 1 >= u['start'] else None  # a short "Unit: ..." line between caption and table rotates with it
                if pv and pv['kind'] == 'p' and pv['text'].strip() and len(pv['text']) < 90 and bi - 2 >= u['start'] and re.match(P['tableCaption'], B[bi - 2].get('text') or ''):
                    uw = words(pv['text'])
                    if uw and src[-len(uw):] == uw:
                        del src[-len(uw):]
                        land_src.extend(uw)
                for p in table_paras(x):
                    land_src.extend(words(p['text']))
                prev_was_cap[0] = False
                continue
            prev_was_cap[0] = False
            for r0 in x['rows']:
                for c0 in r0['cells']:
                    ps0 = [p['text'] for p in c0['paras']]
                    if cfg['figures'].get('txbxCaptions') and ps0 and (re.match(P['figureCaption'], ps0[0]) or re.match(P['tableCaption'], ps0[0])):
                        caps_src.append(' '.join(words(' '.join(ps0))))  # caption cell of a picture table (all its lines)
                    else:
                        for t0 in ps0:
                            src += words(t0)
        elif P.get('unitHeading') and re.match(P['unitHeading'], x['text']):
            continue  # used as opener title (layout text)
        elif re.match(P['tableCaption'], x['text']):
            src_cap_last[0] = words(x['text'])
            src += src_cap_last[0]
        elif P.get('typedBullet') and re.match(P['typedBullet'], x['text']):
            src += words(re.sub(P['typedBullet'], '', x['text']))
        else:
            src += words(x['text'])
    flush()
    out, caps_out, reF = [], [], re.compile(P['figureCaption'])
    land_out, in_land = [], False
    for s in load(base + '_text.json'):
        if s == '@@LANDSCAPE@@':
            in_land = True
            continue
        if in_land:
            if re.match(P['tableCaption'], s) or SRCLINE.match(s):
                caps_out.append(' '.join(words(s)))
            else:
                land_out += words(s)
            continue
        if re.match(P['tableCaption'], s):
            caps_out.append(' '.join(words(s)))
            continue
        if reF.match(s.lstrip('\t')) or SRCLINE.match(s):
            for c in (s.strip('\t').split('\t') if '\t' in s.strip('\t') and all(reF.match(c0.strip()) for c0 in s.strip('\t').split('\t') if c0.strip()) else [s]):
                if c.strip():
                    caps_out.append(' '.join(words(c)))
            continue
        out += words(s)
    sm = difflib.SequenceMatcher(None, src, out, autojunk=False)
    bad = [op for op in sm.get_opcodes() if op[0] != 'equal']
    for t, i1, i2, j1, j2 in bad[:30]:
        print('  %s WORD: %s | INDD: %s' % (t, ' '.join(src[i1:i2])[:160], ' '.join(out[j1:j2])[:160]))
    capdiff = sorted(set(caps_src) ^ set(caps_out)) if sorted(caps_src) != sorted(caps_out) else []
    for c in capdiff[:10]:
        print('  caption differs: ' + c[:150])
    landbad = land_src != land_out
    if landbad:
        print('  landscape table text differs: Word %d words, InDesign %d words' % (len(land_src), len(land_out)))
    ok = not bad and not capdiff and not landbad
    print('verify: words word=%d indd=%d diffs=%d, figure captions %d/%d %s -> %s' % (len(src), len(out), len(bad), len(caps_out), len(caps_src),
          'same' if not capdiff else 'DIFFER', 'PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def cmd_init(job, docx, src):
    wd = os.path.join(ROOT, 'work', job)
    os.makedirs(wd, exist_ok=True)
    p = os.path.join(wd, 'config.json')
    if os.path.exists(p):
        print('config exists, not overwritten: ' + p)
    else:
        save(p, {'job': job, 'docx': os.path.abspath(docx), 'styleSource': os.path.abspath(src),
                 'workDir': wd, 'outDir': os.path.join(ROOT, 'output', job), 'book': 'BOOK TITLE - set me',
                 'replaceHeaderText': 'TEXT OF THE SOURCE BOOK TITLE IN ITS MASTER - set me'})
        print('wrote ' + p + ' - set book, replaceHeaderText, styles, patterns (see config.example.json)')
    cfg = config(p)
    run_parse(cfg)
    cmd_units(cfg)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == 'init' and len(a) == 4:
        return cmd_init(a[1], a[2], a[3])
    cfg = config(a[1])
    if a[0] == 'units':
        cmd_units(cfg)
        return 0
    n = int(a[2])
    if a[0] == 'prep':
        cmd_prep(cfg, n)
        return 0
    if a[0] == 'build':
        return cmd_build(cfg, n)
    if a[0] == 'verify':
        return cmd_verify(cfg, n)
    sys.exit(__doc__)


if __name__ == '__main__':
    sys.exit(main() or 0)

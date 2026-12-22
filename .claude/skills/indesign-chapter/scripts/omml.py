#!/usr/bin/env python3
"""omml.py - Word equations (OMML, <m:oMath>) -> matplotlib mathtext (LaTeX subset) + a linear text form.
Used by parse_docx.py (records both per equation) and wordbook.py (renders the mathtext to a picture).
Python 3.8 compatible; standard library only.

    to_tex(el)    -> 'Q=m\\times c_{p}\\times dt'
    to_linear(el) -> 'Q=m×cp×dt'  (the words of the equation, for logs / proofreading)
"""
import re

M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

SYM = {'×': r'\times ', '÷': r'\div ', '∝': r'\propto ', '≈': r'\approx ', '≤': r'\leq ', '≥': r'\geq ', '±': r'\pm ',
       '∓': r'\mp ', '−': '-', '∞': r'\infty ', '→': r'\rightarrow ', '←': r'\leftarrow ', '⇒': r'\Rightarrow ', '≠': r'\neq ',
       '∑': r'\sum ', '∫': r'\int ', '∏': r'\prod ', '√': '√', '∆': r'\Delta ', 'Δ': r'\Delta ', '°': r'^{\circ}',
       '·': r'\cdot ', '⋅': r'\cdot ', '∂': r'\partial ', '∇': r'\nabla ', '%': r'\%', '#': r'\#', '&': r'\&', '$': r'\$',
       '{': r'\{', '}': r'\}', '_': r'\_', '^': r'\^{}', '~': r'\sim ', '\u2009': r'\,', '\u00a0': r'\ ', '…': r'\ldots '}
GREEK = dict(zip('αβγδεζηθικλμνξπρστυφχψωΓΘΛΞΠΣΦΨΩ',
                 ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'zeta', 'eta', 'theta', 'iota', 'kappa', 'lambda', 'mu', 'nu',
                  'xi', 'pi', 'rho', 'sigma', 'tau', 'upsilon', 'phi', 'chi', 'psi', 'omega', 'Gamma', 'Theta', 'Lambda', 'Xi',
                  'Pi', 'Sigma', 'Phi', 'Psi', 'Omega']))
NARY = {'∑': r'\sum', '∫': r'\int', '∏': r'\prod', '∬': r'\iint', '∮': r'\oint'}


def _chr(el, tag, default):
    x = el.find(tag)
    if x is None:
        return default
    v = x.find(M + 'chr') if x.tag != M + 'chr' else x
    return default if v is None else v.get(M + 'val', default)


def _esc_text(t, upright):
    """A run's text: words (2+ letters) upright, single letters italic (maths), symbols mapped."""
    out = []
    for tok in re.findall(r'[A-Za-z]{2,}|\s+|.', t):
        if re.match(r'^[A-Za-z]{2,}$', tok) or (upright and re.match(r'^[A-Za-z]$', tok)):
            out.append(r'\mathrm{' + tok + '}')
        elif tok.isspace():
            out.append(r'\ ')
        elif tok in GREEK:
            out.append('\\' + GREEK[tok] + ' ')
        elif tok in SYM:
            out.append(SYM[tok])
        else:
            out.append(tok)
    return ''.join(out)


def _kids(el, tag):
    x = el.find(M + tag)
    return x


def tex(el):
    """Recursive OMML element -> mathtext."""
    t = el.tag
    if t in (M + 'oMath', M + 'e', M + 'num', M + 'den', M + 'sub', M + 'sup', M + 'deg', M + 'fName', M + 'lim', M + 'oMathPara'):
        return ''.join(tex(c) for c in el)
    if t == M + 'r':
        txt = ''.join(x.text or '' for x in el.iter(M + 't'))
        rpr = el.find(M + 'rPr')
        upright = rpr is not None and (rpr.find(M + 'nor') is not None or (rpr.find(M + 'sty') is not None and rpr.find(M + 'sty').get(M + 'val') == 'p'))
        return _esc_text(txt, upright)
    if t == M + 'f':
        return r'\dfrac{' + tex(_kids(el, 'num')) + '}{' + tex(_kids(el, 'den')) + '}'
    if t == M + 'sSub':
        return '{' + tex(_kids(el, 'e')) + '}_{' + tex(_kids(el, 'sub')) + '}'
    if t == M + 'sSup':
        return '{' + tex(_kids(el, 'e')) + '}^{' + tex(_kids(el, 'sup')) + '}'
    if t == M + 'sSubSup':
        return '{' + tex(_kids(el, 'e')) + '}_{' + tex(_kids(el, 'sub')) + '}^{' + tex(_kids(el, 'sup')) + '}'
    if t == M + 'sPre':
        return '{}_{' + tex(_kids(el, 'sub')) + '}^{' + tex(_kids(el, 'sup')) + '}' + tex(_kids(el, 'e'))
    if t == M + 'rad':
        deg = _kids(el, 'deg')
        d = tex(deg) if deg is not None else ''
        return (r'\sqrt[' + d + ']{' if d.strip() else r'\sqrt{') + tex(_kids(el, 'e')) + '}'
    if t == M + 'd':
        pr = el.find(M + 'dPr')
        beg = end = None
        if pr is not None:
            b = pr.find(M + 'begChr'); e = pr.find(M + 'endChr')
            beg = b.get(M + 'val') if b is not None else None
            end = e.get(M + 'val') if e is not None else None
        beg = '(' if beg is None else beg
        end = ')' if end is None else end
        inner = ','.join(tex(c) for c in el.findall(M + 'e'))
        def dl(c):
            return {'(': '(', ')': ')', '[': '[', ']': ']', '{': r'\{', '}': r'\}', '|': '|', '': '.', '⌊': r'\lfloor', '⌋': r'\rfloor', '⌈': r'\lceil', '⌉': r'\rceil'}.get(c, c)
        return r'\left' + dl(beg) + inner + r'\right' + dl(end)
    if t == M + 'nary':
        op = NARY.get(_chr(el, M + 'naryPr', '∫'), r'\int')
        s = el.find(M + 'sub'); p = el.find(M + 'sup')
        return op + ('_{' + tex(s) + '}' if s is not None and tex(s) else '') + ('^{' + tex(p) + '}' if p is not None and tex(p) else '') + ' ' + tex(_kids(el, 'e'))
    if t == M + 'func':
        return r'\mathrm{' + re.sub(r'\\mathrm\{([^}]*)\}', r'\1', tex(_kids(el, 'fName'))) + r'}\,' + tex(_kids(el, 'e'))
    if t == M + 'acc':
        c = _chr(el, M + 'accPr', '\u0302')
        cmd = {'\u0302': r'\hat', '\u0303': r'\tilde', '\u0307': r'\dot', '\u0308': r'\ddot', '\u20d7': r'\vec', '\u0304': r'\bar', '\u0305': r'\bar'}.get(c, r'\hat')
        return cmd + '{' + tex(_kids(el, 'e')) + '}'
    if t == M + 'bar':
        return r'\overline{' + tex(_kids(el, 'e')) + '}'
    if t in (M + 'limLow', M + 'limUpp'):
        return '{' + tex(_kids(el, 'e')) + ('}_{' if t == M + 'limLow' else '}^{') + tex(_kids(el, 'lim')) + '}'
    if t == M + 'groupChr':
        return tex(_kids(el, 'e'))
    if t in (M + 'box', M + 'borderBox', M + 'phant'):
        return tex(_kids(el, 'e'))
    if t == M + 'eqArr':  # rows of an equation array: mathtext has no arrays - rows joined by wide spaces
        return r'\quad '.join(tex(c) for c in el.findall(M + 'e'))
    if t == M + 'm':  # matrix: rows joined
        rows = []
        for mr in el.findall(M + 'mr'):
            rows.append(r'\ \ '.join(tex(c) for c in mr.findall(M + 'e')))
        return r'\left[' + r'\quad '.join(rows) + r'\right]'
    if t.endswith('Pr') or t == M + 'ctrlPr' or t.startswith(W):
        return ''
    return ''.join(tex(c) for c in el)


def to_tex(el):
    s = tex(el)
    for _ in range(3):  # runs split by Word inside one word: \mathrm{G}\mathrm{rains} -> \mathrm{Grains}
        s = re.sub(r'\\mathrm\{([A-Za-z]+)\}\\mathrm\{([A-Za-z]+)\}', r'\\mathrm{\1\2}', s)
    s = re.sub(r'(\\ )+', r'\\ ', s)
    s = re.sub(r'^(\s|\\ )+|(\s|\\ )+$', '', s)
    return s


def to_linear(el):
    return ''.join(x.text or '' for x in el.iter(M + 't'))


# ---------------------------------------------------------------- live text (no pictures)
# runs: [text, bold, italic, sup, sub] - the run format of parse_docx / wordbook. Fractions are written linearly
# ("(a + b)/c", brackets only when a side has an operator or space), roots as √(..), n-ary operators with sub/superscripts.
_OPS = re.compile(r'[\s+\-−×÷=<>≤≥±∝/]')


def _txt(runs):
    return ''.join(r[0] for r in runs)


def _wrap(runs):
    t = _txt(runs).strip()
    if len(t) > 1 and not re.match(r'^[A-Za-z0-9.,%\u0370-\u03ff]+$', t) and not (t.startswith('(') and t.endswith(')') and t.count('(') == 1):
        return [['(', False, False, False, False]] + runs + [[')', False, False, False, False]]
    return runs


def _shift(runs, sup=False, sub=False):
    return [[r[0], r[1], r[2], sup or r[3], sub or r[4]] for r in runs]


_STACK = [0]  # 0 linear; 1 stacked mode, top level; 2 inside a stacked part / script (fractions linear there)
_TOPSCRIPT = (M + 'sSub', M + 'sSup', M + 'sSubSup', M + 'sPre', M + 'rad', M + 'nary', M + 'limLow', M + 'limUpp')


def runs_of_math(el):
    t = el.tag
    if _STACK[0] == 1 and t == M + 'f':  # top-level fraction, stacked mode: one marker run carrying numerator / denominator
        _STACK[0] = 2
        try:
            num = _post(runs_of_math(el.find(M + 'num')))
            den = _post(runs_of_math(el.find(M + 'den')))
        finally:
            _STACK[0] = 1
        _STACK[0] = 0
        try:
            lin = to_runs(el)
        finally:
            _STACK[0] = 1
        return [['\ue003', False, False, False, False, {'num': num, 'den': den, 'lin': ''.join(r[0] for r in lin)}]]
    if _STACK[0] == 1 and t in _TOPSCRIPT:
        _STACK[0] = 2
        try:
            return runs_of_math_inner(el)
        finally:
            _STACK[0] = 1
    return runs_of_math_inner(el)


def runs_of_math_r(el):
    txt = ''.join(x.text or '' for x in el.iter(M + 't'))
    rpr = el.find(M + 'rPr')
    upright = rpr is not None and (rpr.find(M + 'nor') is not None or (rpr.find(M + 'sty') is not None and rpr.find(M + 'sty').get(M + 'val') == 'p'))
    wb = el.find(W + 'rPr')
    bold = wb is not None and wb.find(W + 'b') is not None
    out = []
    for tok in re.findall(r'[A-Za-z]{2,}|\s+|.', txt):
        ital = (not upright) and len(tok) == 1 and tok.isalpha()  # single-letter variables italic (maths convention)
        out.append([tok, bold, ital, False, False])
    return out


def runs_of_math_inner(el):
    t = el.tag
    if t in (M + 'oMath', M + 'e', M + 'num', M + 'den', M + 'sub', M + 'sup', M + 'deg', M + 'fName', M + 'lim', M + 'oMathPara'):
        out = []
        for c in el:
            out += runs_of_math(c)
        return out
    if t == M + 'r':
        return runs_of_math_r(el)
    if t == M + 'f':
        def trim(rs):
            rs = [list(r) for r in rs if r[0]]
            while rs and not rs[0][0].strip():
                rs.pop(0)
            while rs and not rs[-1][0].strip():
                rs.pop()
            if rs:
                rs[0][0] = rs[0][0].lstrip(); rs[-1][0] = rs[-1][0].rstrip()
            return rs
        return _wrap(trim(runs_of_math(el.find(M + 'num')))) + [['/', False, False, False, False]] + _wrap(trim(runs_of_math(el.find(M + 'den'))))
    if t == M + 'sSub':
        return runs_of_math(el.find(M + 'e')) + _shift(runs_of_math(el.find(M + 'sub')), sub=True)
    if t == M + 'sSup':
        return runs_of_math(el.find(M + 'e')) + _shift(runs_of_math(el.find(M + 'sup')), sup=True)
    if t == M + 'sSubSup':
        return runs_of_math(el.find(M + 'e')) + _shift(runs_of_math(el.find(M + 'sub')), sub=True) + _shift(runs_of_math(el.find(M + 'sup')), sup=True)
    if t == M + 'sPre':
        return _shift(runs_of_math(el.find(M + 'sub')), sub=True) + _shift(runs_of_math(el.find(M + 'sup')), sup=True) + runs_of_math(el.find(M + 'e'))
    if t == M + 'rad':
        deg = el.find(M + 'deg')
        d = _shift(runs_of_math(deg), sup=True) if deg is not None and _txt(runs_of_math(deg)).strip() else []
        inner = runs_of_math(el.find(M + 'e'))
        return d + [['√', False, False, False, False]] + (_wrap(inner) if len(_txt(inner).strip()) > 1 else inner)
    if t == M + 'd':
        pr = el.find(M + 'dPr')
        beg, end = '(', ')'
        if pr is not None:
            b = pr.find(M + 'begChr'); e = pr.find(M + 'endChr')
            beg = b.get(M + 'val') if b is not None else '('
            end = e.get(M + 'val') if e is not None else ')'
        out = [[beg, False, False, False, False]] if beg else []
        es = el.findall(M + 'e')
        for k, c in enumerate(es):
            if k:
                out.append([', ', False, False, False, False])
            out += runs_of_math(c)
        return out + ([[end, False, False, False, False]] if end else [])
    if t == M + 'nary':
        op = _chr(el, M + 'naryPr', '∫')
        s, p = el.find(M + 'sub'), el.find(M + 'sup')
        return [[op, False, False, False, False]] + (_shift(runs_of_math(s), sub=True) if s is not None else []) + \
            (_shift(runs_of_math(p), sup=True) if p is not None else []) + [[' ', False, False, False, False]] + runs_of_math(el.find(M + 'e'))
    if t == M + 'func':
        return runs_of_math(el.find(M + 'fName')) + [[' ', False, False, False, False]] + runs_of_math(el.find(M + 'e'))
    if t == M + 'acc':
        return runs_of_math(el.find(M + 'e')) + [[_chr(el, M + 'accPr', '̂'), False, False, False, False]]
    if t == M + 'bar':
        return [[r[0] + '̅' if len(r[0]) == 1 else r[0]] + list(r[1:]) for r in runs_of_math(el.find(M + 'e'))]
    if t in (M + 'limLow', M + 'limUpp'):
        return runs_of_math(el.find(M + 'e')) + _shift(runs_of_math(el.find(M + 'lim')), sub=(t == M + 'limLow'), sup=(t == M + 'limUpp'))
    if t in (M + 'groupChr', M + 'box', M + 'borderBox', M + 'phant'):
        return runs_of_math(el.find(M + 'e'))
    if t == M + 'eqArr':
        out = []
        for k, c in enumerate(el.findall(M + 'e')):
            if k:
                out.append(['\n', False, False, False, False])
            out += runs_of_math(c)
        return out
    if t == M + 'm':
        out = []
        for k, mr in enumerate(el.findall(M + 'mr')):
            if k:
                out.append(['; ', False, False, False, False])
            for j, c in enumerate(mr.findall(M + 'e')):
                if j:
                    out.append(['  ', False, False, False, False])
                out += runs_of_math(c)
        return [['[', False, False, False, False]] + out + [[']', False, False, False, False]]
    if t.endswith('Pr') or t.startswith(W):
        return []
    out = []
    for c in el:
        out += runs_of_math(c)
    return out


_BIN = re.compile(r'\s*([=+\u2212\u00d7\u221d\u2248\u2264\u2265]|(?<=[\w)])-(?=[\w(]))\s*')


def _post(raw):
    """Spaces around = + - x and relations (not inside sub/superscripts), runs merged, edges trimmed."""
    raw = [([_BIN.sub(lambda m: ' ' + m.group(1) + ' ', r[0])] + list(r[1:])) if not (r[3] or r[4]) else list(r) for r in raw]
    raw2 = []
    for r in raw:
        if raw2 and raw2[-1][0].endswith(' ') and r[0].startswith(' '):
            r = [r[0].lstrip(' ')] + list(r[1:])
        raw2.append(r)
    while raw2 and not raw2[0][0].strip():
        raw2.pop(0)
    while raw2 and not raw2[-1][0].strip():
        raw2.pop()
    if raw2:
        raw2[0] = [raw2[0][0].lstrip(' ')] + list(raw2[0][1:])
        raw2[-1] = [raw2[-1][0].rstrip(' ')] + list(raw2[-1][1:])
    out = []
    for r in raw2:
        if not r[0]:
            continue
        if out and out[-1][1:] == r[1:] and len(r) == 5:
            out[-1][0] += r[0]
        else:
            out.append(list(r))
    return out


def to_runs(el, stacked=False):
    """Word equation -> formatted runs (live text). stacked: each top-level fraction is ONE marker run '\\ue003' whose 6th
    element is {num, den, lin} (numerator / denominator runs, linear text) - built as a stacked fraction in InDesign."""
    old = _STACK[0]
    _STACK[0] = 1 if stacked else 0
    try:
        return _post(runs_of_math(el))
    finally:
        _STACK[0] = old

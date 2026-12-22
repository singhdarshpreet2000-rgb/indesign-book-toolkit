#!/usr/bin/env python3
"""eqrender.py - render Word equations (mathtext from parse_docx 'math') as tight PNG pictures for InDesign.
Words the Word equation editor ran together ("Totalgraininput") are split with a dictionary ("Total grain input");
every split is returned so the caller logs it (author query). Python 3.8; needs matplotlib.

    render(tex, path, size_pt=10, dpi=600) -> (width_pt, height_pt, depth_pt)   # depth = part below the baseline
    space_words(tex) -> (tex2, [(old, new), ...])
"""
import os, re, math

_WORDS = None
_FREQ = {}


VOCAB = []  # extra vocabulary: the caller adds the manuscript's own words (set_vocab) - best for technical terms


def set_vocab(texts):
    """Words of the manuscript itself (each word seen separately somewhere in the book)."""
    global _WORDS
    _WORDS = None
    VOCAB[:] = [w.lower() for t in texts for w in re.findall(r'[A-Za-z]{2,}', t)]


def _load_words():
    global _WORDS
    if _WORDS is not None:
        return _WORDS
    from collections import Counter
    global _FREQ
    _FREQ = Counter(VOCAB)
    ws = set(_FREQ)
    for p in ('/usr/share/dict/words', '/usr/share/dict/web2'):
        if os.path.exists(p):
            with open(p, encoding='utf8', errors='ignore') as f:
                for line in f:
                    w = line.strip().lower()
                    if w and (len(w) > 1 or w in ('a',)):
                        ws.add(w)
            break
    ws.update(['kg', 'kj', 'kw', 'hp', 'rpm', 'ha', 'cm', 'mm', 'mw', 'kwh', 'pto', 'efficiency', 'input', 'output', 'per', 'of', 'in',
               'at', 'to', 'and', 'the', 'from', 'by', 'for', 'is', 'on'])
    _WORDS = ws
    return ws


def split_word(w):
    """Best split of a run-together word into words of the manuscript (frequent words cheaper); an unknown piece (author
    typo, e.g. "Demage") stays whole rather than being chopped into short words."""
    import math
    _load_words()
    F = _FREQ
    lw, n = w.lower(), len(w)
    if F.get(lw, 0) >= 2 or n < 7:
        return w
    SHORT = ('of', 'in', 'at', 'to', 'by', 'kg', 'is', 'on', 'a', 'per')
    best = [(0.0, None)] + [(1e9, None)] * n
    for i in range(1, n + 1):
        for j in range(max(0, i - 24), i):
            piece = lw[j:i]
            f = F.get(piece, 0)
            if not f:  # prefix + known word ("unthreshed", "nonuniform"): one word
                for pre in ('un', 'non', 're', 'pre', 'sub'):
                    if piece.startswith(pre) and F.get(piece[len(pre):], 0) and len(piece) - len(pre) >= 4:
                        f = 1
                        break
            if f and (len(piece) >= 4 or piece in SHORT or (len(piece) == 3 and f >= 5)):
                c = 0.5 + 1.0 / (1.0 + math.log(1 + f))
            else:
                c = 2.0 + 0.45 * len(piece) + (3.0 if len(piece) < 4 else 0.0)
            if best[j][0] + c < best[i][0]:
                best[i] = (best[j][0] + c, j)
    out, i = [], n
    while i > 0:
        j = best[i][1]
        out.append(w[j:i])
        i = j
    out.reverse()
    return ' '.join(out) if len(out) > 1 and best[n][0] < 2.0 + 0.45 * n else w


def space_words(tex):
    changes = []
    def rep(m):
        w = m.group(1)
        s = split_word(w)
        if s != w:
            changes.append((w, s))
            return r'\mathrm{' + s.replace(' ', r'\ ') + '}'
        return m.group(0)
    return re.sub(r'\\mathrm\{([A-Za-z]{7,})\}', rep, tex), changes


def render(tex, path, size_pt=10, dpi=600):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import rcParams
    # MathType's default look: Times New Roman text, italic variables, upright words/numbers (stix only as fallback)
    rcParams['mathtext.fontset'] = 'custom'
    rcParams['mathtext.rm'] = 'Times New Roman'
    rcParams['mathtext.it'] = 'Times New Roman:italic'
    rcParams['mathtext.bf'] = 'Times New Roman:bold'
    rcParams['mathtext.fallback'] = 'stix'
    rcParams['font.family'] = 'Times New Roman'
    fig = plt.figure(figsize=(0.01, 0.01))
    t = fig.text(0, 0, '$' + tex + '$', fontsize=size_pt)
    fig.savefig(path, dpi=dpi, bbox_inches='tight', pad_inches=0.01, transparent=False, facecolor='white')
    plt.close(fig)
    from PIL import Image
    im = Image.open(path)
    w, h = im.size
    return round(w * 72.0 / dpi, 2), round(h * 72.0 / dpi, 2)


def render_eq(tex, path, size_pt=10, dpi=600):
    """Equation picture sized exactly to the formula box (no padding) + its depth below the baseline, all in points.
    Returns (width_pt, height_pt, depth_pt). MathType default look (Times New Roman)."""
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import rcParams, mathtext
    from matplotlib.font_manager import FontProperties
    rcParams['mathtext.fontset'] = 'custom'
    rcParams['mathtext.rm'] = 'Times New Roman'
    rcParams['mathtext.it'] = 'Times New Roman:italic'
    rcParams['mathtext.bf'] = 'Times New Roman:bold'
    rcParams['mathtext.fallback'] = 'stix'
    rcParams['pdf.fonttype'] = 42  # TrueType fonts embedded in the PDF (sharp, searchable)
    prs = mathtext.MathTextParser('path').parse('$' + tex + '$', dpi=dpi, prop=FontProperties(family='Times New Roman', size=size_pt))
    if path.lower().endswith('.pdf'):  # vector: crisp at any size; page = formula box + a small margin (nothing clipped)
        import matplotlib.pyplot as plt
        PAD = 1.5  # pt on every side
        prs72 = mathtext.MathTextParser('path').parse('$' + tex + '$', dpi=72, prop=FontProperties(family='Times New Roman', size=size_pt))
        w0, h0, d0 = float(prs72[0]), float(prs72[1]), float(prs72[2])
        fig = plt.figure(figsize=((w0 + 2 * PAD) / 72.0, (h0 + 2 * PAD) / 72.0), dpi=72)
        fig.text(PAD / (w0 + 2 * PAD), (PAD + d0) / (h0 + 2 * PAD), '$' + tex + '$', fontproperties=FontProperties(family='Times New Roman', size=size_pt))
        fig.savefig(path, format='pdf', transparent=True)
        plt.close(fig)
        return round(w0 + 2 * PAD, 2), round(h0 + 2 * PAD, 2), round(d0 + PAD, 2)
    mathtext.math_to_image('$' + tex + '$', path, prop=FontProperties(family='Times New Roman', size=size_pt), dpi=dpi, format='png')
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
        im2 = im.convert('RGB')
    im2.save(path, dpi=(dpi, dpi))
    return round(w * 72.0 / dpi, 2), round(h * 72.0 / dpi, 2), round(float(prs[2]) * 72.0 / dpi, 2)


if __name__ == '__main__':
    import sys, json
    raw = json.load(open(sys.argv[1]))
    set_vocab([b.get('text', '') for b in raw if b.get('kind') == 'p'])
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    bad = 0
    for b in raw:
        for k, m in enumerate(b.get('math', [])):
            t2, ch = space_words(m['tex'])
            try:
                wh = render(t2, os.path.join(out, 'eq_%d_%d.png' % (b['id'], k)))
            except Exception as e:
                bad += 1
                print('FAIL', b['id'], k, str(e).splitlines()[0][:120], '|', t2[:120])
                continue
            if ch:
                print('split', b['id'], ch)
    print('failed', bad)

#!/usr/bin/env python3
"""agri.py - 'Agriculture Frontier' Word chapter -> IDML in the publisher's style (samples 1/2.indd theory, 5.indd MCQ).
Shared part: Word reading (runs, numbering, shapes), IDML writing (paragraphs, tables, boxes, diagrams, pages)."""
import os, re, sys, zipfile, copy, shutil, json, io
from lxml import etree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(BASE))
sys.path[:0] = [HERE, ROOT + '/.claude/skills/indesign-chapter/scripts', ROOT + '/.claude/skills/indesign-word-book/scripts']
from peek import N, W, g
import omml, eqrender
from PIL import Image, ImageFont
M = '{%s}' % N['m']; A = '{%s}' % N['a']; WPS = '{%s}' % N['wps']; MC = '{%s}' % N['mc']; WP = '{%s}' % N['wp']; R = '{%s}' % N['r']
COL = 396.0; GREY = 'Color/Grey 15%25'; WORDCOL = 451.0
_T = '/System/Library/Fonts/Supplemental/Times New Roman%s.ttf'
F = {k: ImageFont.truetype(_T % v, 100) for k, v in (('', ''), ('b', ' Bold'), ('i', ' Italic'), ('bi', ' Bold Italic'))}
def width(runs, size=10): return sum(F[('b' if r['b'] else '') + ('i' if r['i'] else '')].getlength(r['t']) * size / 100 * (0.6 if r['v'] else 1) for r in runs if 't' in r)
SUBS = dict(zip('₀₁₂₃₄₅₆₇₈₉₊₋ₙₛ', '0123456789+-ns')); SUPS = dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ', '0123456789+−n'))
ALT = {'℃': '°C', '∣': '|', '⋅': '·', '𝛼': 'α', '∘': '°', '\u200b': '', '\u2009': ' ', '\ufeff': '', '\xad': ''}
SYMF = 'Arial Unicode MS'; SYMC = '⇒⇓⇄⇌∝'
FIGDASH = {'−': '−'}

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def qesc(s): return esc(s).replace('"', '&quot;')

class Doc:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path); self.path = path
        self.body = ET.fromstring(self.z.read('word/document.xml')).find('w:body', N)
        self.rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(self.z.read('word/_rels/document.xml.rels'))}
        self.cs = {}
        for s in ET.fromstring(self.z.read('word/styles.xml')).findall('w:style', N):
            rp = s.find('w:rPr', N); self.cs[s.get(W + 'styleId')] = (rp, g(s, 'w:basedOn'))
        nx = ET.fromstring(self.z.read('word/numbering.xml'))
        self.abs = {a.get(W + 'abstractNumId'): {l.get(W + 'ilvl'): l for l in a.findall('w:lvl', N)} for a in nx.findall('w:abstractNum', N)}
        self.num = {}
        for n in nx.findall('w:num', N):
            ov = {o.get(W + 'ilvl'): o for o in n.findall('w:lvlOverride', N)}
            self.num[n.get(W + 'numId')] = (g(n, 'w:abstractNumId'), ov)
        self.cnt = {}; self.seen = set()
        for x in list(self.body.iter(MC + 'Fallback')): x.getparent().remove(x)
        for t in ('del', 'moveFrom'):
            for x in list(self.body.iter(W + t)): x.getparent().remove(x)
    def styled(self, sid, tag):
        while sid:
            rp, base = self.cs.get(sid, (None, None))
            if rp is not None and rp.find('w:' + tag, N) is not None: return g(rp, 'w:' + tag) not in ('0', 'false')
            sid = base
        return False
    def runs(self, p, psid=None):
        """-> list of run dicts {t,b,i,v,u,sh} / {'obj':element}/{'math':el}; tabs '\\t', breaks '\\n'"""
        out = []
        def add(t, r):
            rp = r.find('w:rPr', N); sid = g(rp, 'w:rStyle') if rp is not None else None
            def on(k):
                if rp is not None and rp.find('w:' + k, N) is not None: return g(rp, 'w:' + k) not in ('0', 'false')
                return self.styled(sid, k)
            va = g(rp, 'w:vertAlign') if rp is not None else None
            f = g(rp, 'w:shd', 'fill') if rp is not None else None
            u = rp is not None and g(rp, 'w:u') not in (None, 'none')
            d = dict(b=on('b'), i=on('i'), v={'superscript': 'Superscript', 'subscript': 'Subscript'}.get(va), u=u, sh=f == 'BFBFBF', sym=None)
            cur = ''
            def flush():
                nonlocal cur
                if cur: out.append(dict(d, t=cur)); cur = ''
            for c in t:
                c = ALT.get(c, c)
                if c == '': continue
                if c in SUBS: flush(); out.append(dict(d, t=SUBS[c], v='Subscript'))
                elif c in SUPS and c not in '¹²³': flush(); out.append(dict(d, t=SUPS[c], v='Superscript'))
                elif c == '₹': flush(); out.append(dict(d, t='`', sym='Rupee Foradian', b=False, i=False))
                elif c in SYMC: flush(); out.append(dict(d, t=c, sym=SYMF, b=False, i=False))
                elif c in '💡🧠📌': flush(); out.append(dict(d, t=c, sym='$ID/Segoe UI Emoji', b=False, i=False))
                else: cur += c
            flush()
        def walk(e):
            for c in e:
                if c.tag == W + 'r':
                    for x in c:
                        if x.tag == W + 't': add(x.text or '', c)
                        elif x.tag == W + 'tab': add('\t', c)
                        elif x.tag == W + 'noBreakHyphen': add('-', c)
                        elif x.tag == W + 'br' and x.get(W + 'type') in (None, 'textWrapping'): add('\n', c)
                        elif x.tag == W + 'cr': add('\n', c)
                        elif x.tag == W + 'drawing': out.append({'obj': x})
                        elif x.tag == MC + 'AlternateContent':
                            for q in x.iter(W + 'drawing'):
                                if not any(a.tag == W + 'txbxContent' and x in a.iterancestors() for a in q.iterancestors()): out.append({'obj': q})
                elif c.tag == M + 'oMath': out.append({'math': c})
                elif c.tag in (W + 'hyperlink', W + 'ins', W + 'smartTag', W + 'sdt', W + 'sdtContent', M + 'oMathPara'): walk(c)
        walk(p)
        m = []
        for r in out:
            if m and 't' in r and 't' in m[-1] and all(m[-1][k] == r[k] for k in ('b', 'i', 'v', 'u', 'sh', 'sym')): m[-1]['t'] += r['t']
            else: m.append(r)
        return m
    def marker(self, p):
        """(kind, text, level, bold) of the paragraph's list marker, or None. kind: bullet/o/num/let"""
        pp = p.find('w:pPr', N); np = pp.find('w:numPr', N) if pp is not None else None
        if np is None: return None
        nid = g(np, 'w:numId'); il = g(np, 'w:ilvl') or '0'
        if nid == '0' or nid not in self.num: return None
        aid, ov = self.num[nid]; lv = self.abs[aid]
        l = lv.get(il)
        if il in ov and ov[il].find('w:lvl', N) is not None: l = ov[il].find('w:lvl', N)
        if l is None: return None
        fmt = g(l, 'w:numFmt'); txt = g(l, 'w:lvlText') or ''
        if fmt == 'none': return None
        if fmt == 'bullet': return ('o' if txt == 'o' else 'bullet', '•', int(il), False)
        c = self.cnt.setdefault(aid, {})
        if nid not in self.seen:
            self.seen.add(nid)
            for k, o in ov.items():
                if o.find('w:startOverride', N) is not None: c[int(k)] = int(g(o, 'w:startOverride')) - 1
        i = int(il); st = int(g(l, 'w:start') or 1)
        c[i] = c[i] + 1 if i in c else st
        for k in [k for k in c if k > i]: del c[k]
        def f(n, fm):
            if fm in ('lowerLetter', 'upperLetter'):
                s = chr(96 + (n - 1) % 26 + 1); return s if fm == 'lowerLetter' else s.upper()
            if fm in ('lowerRoman', 'upperRoman'):
                s = ''
                for v, r in ((10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')):
                    while n >= v: s += r; n -= v
                return s if fm == 'lowerRoman' else s.upper()
            return str(n)
        def sub(m):
            k = int(m.group(1)) - 1; q = lv.get(str(k))
            return f(c.get(k, 1), g(q, 'w:numFmt') if q is not None else 'decimal')
        t = re.sub(r'%(\d)', sub, txt).replace(').', ')')
        b = l.find('w:rPr/w:b', N) is not None and g(l, 'w:rPr/w:b') not in ('0', 'false')
        return ('let' if 'etter' in fmt or 'oman' in fmt else 'num', t, i, b)

def text(runs): return ''.join(r.get('t', '') for r in runs)
def strip(runs):
    r = [dict(x) for x in runs]
    while r and 't' in r[0] and not r[0]['t'].strip(' \t\n\xa0'): r.pop(0)
    while r and 't' in r[-1] and not r[-1]['t'].strip(' \t\n\xa0'): r.pop()
    if r and 't' in r[0]: r[0]['t'] = r[0]['t'].lstrip(' \t\n\xa0')
    if r and 't' in r[-1]: r[-1]['t'] = r[-1]['t'].rstrip(' \t\n\xa0')
    return r

class IDML:
    """Collects story XML; items get unique ids."""
    def __init__(self, tpl, out, log):
        self.tpl = tpl; self.out = out; self.n = 0; self.stories = {}; self.log = log; self.imgs = os.path.splitext(out)[0] + '_img'
        shutil.rmtree(self.imgs, ignore_errors=True); os.makedirs(self.imgs)
        self.pend = []
    def id(self, p='ag'): self.n += 1; return '%s%x' % (p, self.n)
    # ---- text
    def run(self, r, size=None, bold=None, color=None, extra=''):
        t = r['t']
        if not t: return ''
        b = r['b'] if bold is None else bold
        at = ''
        fs = 'Bold Italic' if b and r['i'] else 'Bold' if b else 'Italic' if r['i'] else None
        if bold is False and not r['i']: fs = None
        if r.get('sym'): fs = 'Regular'
        if r.get('plain'): fs = 'Regular'
        if fs: at += ' FontStyle="%s"' % fs
        if size: at += ' PointSize="%g"' % size
        if r['v']: at += ' Position="%s"' % r['v']
        if r['u']: at += ' Underline="true"'
        if color: at += ' FillColor="%s"' % color
        pr = '<Properties><AppliedFont type="string">%s</AppliedFont></Properties>' % r['sym'] if r.get('sym') else ''
        return '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"%s%s>%s<Content>%s</Content></CharacterStyleRange>' % (at, extra, pr, esc(t).replace('\n', '&#x2028;'))
    def inline(self, runs, **k):
        o = ''
        for r in runs:
            if 't' in r: o += self.run(r, **k)
            elif 'xml' in r: o += '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">%s</CharacterStyleRange>' % r['xml']
            elif 'math' in r: o += self.math(r['math'], k.get('size') or 10)
        return o
    def para(self, style, runs, attrs='', tabs=None, last=False, **k):
        body = runs if isinstance(runs, str) else self.inline(runs, **k)
        pr = ''
        if tabs: pr = '<Properties><TabList type="list">%s</TabList></Properties>' % ''.join('<ListItem type="record"><Alignment type="enumeration">LeftAlign</Alignment><AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string"></Leader><Position type="unit">%g</Position></ListItem>' % t for t in tabs)
        br = '' if last else '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"><Br/></CharacterStyleRange>'
        return '<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/%s"%s>%s%s%s</ParagraphStyleRange>' % (style, (' ' + attrs) if attrs else '', pr, body, br)
    # ---- equations / pictures (placed by finish.jsx from the frame's Name)
    def math(self, el, size):
        lin = omml.to_linear(el)
        if not any(x.tag in (M + 'f', M + 'rad', M + 'm', M + 'nary') for x in el.iter()):
            rr = omml.runs_of_math(el); o = ''
            for a in rr:
                t = ''.join(ALT.get(c, c) for c in a[0]); o += self.run(dict(t=t, b=a[1], i=a[2] and len(t) == 1 and t.isalpha() and len(lin) < 40, v='Superscript' if a[3] else 'Subscript' if a[4] else None, u=False), size=size if size != 10 else None)
            return o
        tx = omml.to_tex(el).replace('\u200b', '').replace('\\mathrm{desnsity}', '\\mathrm{desnsity}')
        for c, t in (('₂', '_{2}'), ('⁺', '^{+}'), ('℃', r'^{\circ}C'), ('–', '-')): tx = tx.replace(c, t)
        nm = 'eq%d.pdf' % (len([f for f in os.listdir(self.imgs) if f.startswith('eq')]) + 1)
        if '-----' in lin:   # reaction with conditions on the arrow (Word matrix): real arrow, author's words above and below
            w, h, d = self.arrow(lin, os.path.join(self.imgs, nm)); self.log.append('EQ-ARROW %s = %s' % (nm, lin))
            return '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">%s</CharacterStyleRange>' % self.rect(nm, w, h, yoff=-d)
        try: w, h, d = eqrender.render_eq(tx, os.path.join(self.imgs, nm), size_pt=size)
        except Exception as e:
            self.log.append('EQ-FAIL %s | %s | %s' % (lin, tx, str(e).splitlines()[0][:80])); return self.run(dict(t=lin.replace('\u200b', ''), b=False, i=False, v=None, u=False))
        self.log.append('EQ %s = %s' % (nm, lin)); s = min(1, (COL - 20) / w)
        return '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">%s</CharacterStyleRange>' % self.rect(nm, w * s, h * s, yoff=-d * s)
    def arrow(self, lin, fp):
        import matplotlib; matplotlib.use('pdf'); import matplotlib.pyplot as plt
        m = re.match(r'(.*?)\s*(Temperature:.*?)\s*(Pressure:.*?)-{5,}\s*→\s*(2\s*NH3)\s*(Promotor:.*?)\s*(Catalyst:.*)$', lin.replace('\u200b', ' ').replace('℃', '°C')); assert m, lin
        L, a1, a2, R_, b1, b2 = m.groups(); f = lambda t: re.sub(r'(?<=[A-Za-z])(\d)', r'$_{\1}$', t).replace('cm2', 'cm$^{2}$') if 'cm$' not in t else t
        w, h = 270.0, 52.0; fig = plt.figure(figsize=(w / 72, h / 72)); k = dict(family='Times New Roman', va='center', math_fontfamily='stix')
        with matplotlib.rc_context({'pdf.fonttype': 42}):
            T = lambda x, y, t, z, ha: fig.text(x / w, y / h, t, size=z, ha=ha, **k)
            f2 = lambda t: f(t.replace('cm2', 'cm\x01')).replace('\x01', '$^{2}$')
            T(56, 26, f2(L), 10, 'right'); T(222, 26, f2(R_), 10, 'left'); c = 139
            T(c, 45, f2(a1), 8, 'center'); T(c, 34, f2(a2), 8, 'center'); T(c, 17, f2(b1), 8, 'center'); T(c, 6, f2(b2), 8, 'center')
            ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off'); ax.set_xlim(0, w); ax.set_ylim(0, h); ax.annotate('', (218, 25.5), (62, 25.5), arrowprops=dict(arrowstyle='-|>', lw=0.7, color='black', mutation_scale=7, shrinkA=0, shrinkB=0)); fig.savefig(fp, transparent=True)
        plt.close(fig); return w, h, 22.0
    def path(self, pts, closed=True):
        return '<PathGeometry><GeometryPathType PathOpen="%s"><PathPointArray>%s</PathPointArray></GeometryPathType></PathGeometry>' % ('false' if closed else 'true', ''.join('<PathPointType Anchor="%g %g" LeftDirection="%g %g" RightDirection="%g %g"/>' % (tuple(p) if len(p) == 6 else (p[0], p[1]) * 3) for p in pts))
    ANCH = '<AnchoredObjectSetting AnchoredPosition="InlinePosition" SpineRelative="false" LockPosition="false" PinPosition="true" AnchorPoint="BottomRightAnchor" HorizontalAlignment="LeftAlign" HorizontalReferencePoint="TextFrame" VerticalAlignment="BottomAlign" VerticalReferencePoint="LineBaseline" AnchorXoffset="0" AnchorYoffset="%g" AnchorSpaceAbove="0"/>'
    def box(self, x, y, w, h): return [(x, y), (x, y + h), (x + w, y + h), (x + w, y)]
    def rect(self, name, w, h, x=0, y=None, yoff=0, anchored=True, stroke=0, rnd=0):
        y = -h if y is None else y
        return '<Rectangle Self="%s" ContentType="GraphicType" Name="IMG:%s" StrokeWeight="%g" StrokeColor="%s" FillColor="Swatch/None"%s ItemTransform="1 0 0 1 0 0"><Properties>%s</Properties>%s</Rectangle>' % (
            self.id(), qesc(name), stroke, 'Color/Black' if stroke else 'Swatch/None', self.corner(rnd), self.path(self.box(x, y, w, h)), self.ANCH % yoff if anchored else '')
    def corner(self, r): return ''.join(' %sCornerOption="RoundedCorner" %sCornerRadius="%g"' % (c, c, r) for c in ('TopLeft', 'TopRight', 'BottomLeft', 'BottomRight')) if r else ''
    def story(self, xml):
        s = self.id('st'); self.stories[s] = xml; return s
    def frame(self, xml, x, y, w, h, fill='Swatch/None', stroke=0, rnd=0, inset=(0, 0, 0, 0), auto=False, name='', anchored=False, valign='TopAlign', pts=None):
        s = self.story(xml)
        return ('<TextFrame Self="%s" ParentStory="%s" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" Name="%s" FillColor="%s" StrokeWeight="%g" StrokeColor="%s"%s ItemTransform="1 0 0 1 0 0"><Properties>%s</Properties>'
                '<TextFramePreference TextColumnCount="1" TextColumnFixedWidth="%g" VerticalJustification="%s"%s><Properties><InsetSpacing type="list">%s</InsetSpacing></Properties></TextFramePreference>%s</TextFrame>') % (
            self.id(), s, qesc(name), fill, stroke, 'Color/Black' if stroke else 'Swatch/None', self.corner(rnd), self.path(pts or self.box(x, y, w, h)), max(1, w - inset[1] - inset[3]), valign,
            ' AutoSizingType="HeightOnly" AutoSizingReferencePoint="TopCenterPoint"' if auto else '', ''.join('<ListItem type="unit">%g</ListItem>' % i for i in inset), self.ANCH % 0 if anchored else '')
    def line(self, x1, y1, x2, y2, l='None', r='None', wt=0.75):
        return '<GraphicLine Self="%s" StrokeWeight="%g" StrokeColor="Color/Black" FillColor="Swatch/None" LeftLineEnd="%s" RightLineEnd="%s" ItemTransform="1 0 0 1 0 0"><Properties>%s</Properties></GraphicLine>' % (self.id(), wt, l, r, self.path([(x1, y1), (x2, y2)], False))
    def poly(self, pts, closed, fill='Swatch/None', wt=0.75, tag='Polygon'):
        return '<%s Self="%s" ContentType="Unassigned" StrokeWeight="%g" StrokeColor="Color/Black" FillColor="%s" ItemTransform="1 0 0 1 0 0"><Properties>%s</Properties></%s>' % (tag, self.id(), wt, fill, self.path(pts, closed), tag)
    def group(self, items, name=''): return '<Group Self="%s" Name="%s" ItemTransform="1 0 0 1 0 0">%s%s</Group>' % (self.id(), qesc(name), ''.join(items), self.ANCH % 0)
    # ---- table
    def table(self, widths, rows, header, tag=None):
        """rows: list of list of dict(col,cs,rs,fill,xml,valign)"""
        T = self.id('tb'); nc = len(widths)
        o = '<Table Self="%s" HeaderRowCount="%d" FooterRowCount="0" BodyRowCount="%d" ColumnCount="%d" AppliedTableStyle="TableStyle/$ID/[No table style]" TableDirection="LeftToRightDirection">' % (T, header, len(rows) - header, nc)
        for i in range(len(rows)): o += '<Row Self="%sRow%d" Name="%d" SingleRowHeight="3" MinimumHeight="3" AutoGrow="true"/>' % (T, i, i)
        for i, w in enumerate(widths): o += '<Column Self="%sColumn%d" Name="%d" SingleColumnWidth="%g"/>' % (T, i, i, w)
        for i, r in enumerate(rows):
            for c in r:
                o += '<Cell Self="%si%d_%d" Name="%d:%d" RowSpan="%d" ColumnSpan="%d" CellType="TextTypeCell" AppliedCellStyle="CellStyle/Cell Style 1" AppliedCellStylePriority="1"%s%s TextTopInset="4" TextLeftInset="3" TextBottomInset="4" TextRightInset="3">%s</Cell>' % (
                    T, i, c['col'], c['col'], i, c['rs'], c['cs'], (' FillColor="%s" FillTint="100"' % c['fill'] if c.get('fill') else '') + (' RightEdgeStrokeWeight="0" BottomEdgeStrokeWeight="0"' if c.get('blank') else '') + ((' TopEdgeStrokeWeight="0"' if c['part'][0] else '') + (' BottomEdgeStrokeWeight="0"' if c['part'][1] else '') if c.get('part') else ''), ' VerticalJustification="%s"' % c['valign'] if c.get('valign') else '', c['xml'])
        return o + '</Table>'
    # ---- package
    def write(self, main, title, npages, start=1):
        src = self.tpl; tmp = self.out + '.d'; shutil.rmtree(tmp, ignore_errors=True)
        shutil.copytree(src, tmp)
        for d in ('Spreads', 'Stories'): 
            for f in os.listdir(tmp + '/' + d):
                if f not in ('Story_u390a.xml', 'Story_u3921.xml', 'Story_u3938.xml'): os.remove('%s/%s/%s' % (tmp, d, f))
        p = tmp + '/Stories/Story_u3938.xml'; t = ET.parse(p); cs = [c for c in t.getroot().iter('Content') if c.text and re.search('[A-Za-z]{3}', c.text)]
        assert len(cs) == 1; cs[0].text = re.sub(r'[A-Za-z].*[A-Za-z]', lambda m: title, cs[0].text); t.write(p, xml_declaration=True, encoding='UTF-8', standalone=True)
        H = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        def st(i, x): open('%s/Stories/Story_%s.xml' % (tmp, i), 'w', encoding='utf8').write(H + '<idPkg:Story xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="21.5"><Story Self="%s" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n"><StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>%s</Story></idPkg:Story>' % (i, x))
        self.stories['main'] = main
        NW = '<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None"/>'
        for i_ in self.stories: self.stories[i_] = re.sub(r'</(TextFrame|Rectangle|GraphicLine|Polygon|Oval|Group)>', lambda m: NW + m.group(0), self.stories[i_])   # template default is wrap ON
        for i, x in self.stories.items(): st(i, x)
        # spreads
        npages += npages % 2; sp = []; k = 0
        fr = lambda n: 'pf%d' % n if 1 <= n <= npages else 'n'
        def page(n, left): return ('<Page Self="pg%d" GeometricBounds="0 0 738 540" ItemTransform="1 0 0 1 %d -369" Name="%d" AppliedTrapPreset="TrapPreset/$ID/kDefaultTrapStyleName" OverrideList="" AppliedMaster="%s" MasterPageTransform="1 0 0 1 0 0" TabOrder="" GridStartingPoint="TopOutside" UseMasterGrid="true"><MarginPreference ColumnCount="1" ColumnGutter="12" Top="96" Bottom="72" Left="72" Right="72" ColumnDirection="Horizontal" ColumnsPositions="0 396"/></Page>' % (n, -540 if left else 0, n + start - 1, 'n' if n == 1 else 'ucd'),
                                   '<TextFrame Self="pf%d" ParentStory="main" PreviousTextFrame="%s" NextTextFrame="%s" ContentType="TextType" StrokeWeight="0" FillColor="Swatch/None" StrokeColor="Swatch/None" ItemLayer="uc3" ItemTransform="1 0 0 1 %d 12"><Properties>%s</Properties><TextFramePreference TextColumnCount="1" TextColumnFixedWidth="396"/></TextFrame>' % (n, fr(n - 1), fr(n + 1), -270 if left else 270, self.path(self.box(-198, -285, 396, 570))))
        n = 1
        while n <= npages:
            ps = [page(n, False)] if n == 1 else [page(n, True)] + ([page(n + 1, False)] if n < npages else [])
            sid = 'sp%d' % k; bl = 0 if n == 1 else 1
            open('%s/Spreads/Spread_%s.xml' % (tmp, sid), 'w', encoding='utf8').write(H + '<idPkg:Spread xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="21.5"><Spread Self="%s" FlattenerOverride="Default" SpreadHidden="false" AllowPageShuffle="true" ItemTransform="1 0 0 1 0 %d" ShowMasterItems="true" PageCount="%d" BindingLocation="%d" PageTransitionType="None">%s%s</Spread></idPkg:Spread>' % (sid, k * 798, len(ps), bl, ''.join(a for a, _ in ps), ''.join(b for _, b in ps)))
            sp.append(sid); n += len(ps); k += 1
        d = open(tmp + '/designmap.xml', encoding='utf8').read()
        d = re.sub(r'<idPkg:(Story|Spread) [^>]*/>', '', d)
        d = re.sub(r'StoryList="[^"]*"', 'StoryList="%s"' % ' '.join(['main', 'u390a', 'u3921', 'u3938'] + [s for s in self.stories if s != 'main']), d)
        for tg in ('Hyperlink', 'Bookmark', 'HyperlinkPageDestination', 'HyperlinkURLDestination', 'Assignment', 'IndexingSortOption', 'CrossReferenceSource', 'ParagraphDestination'): d = re.sub(r'<%s [^>]*?/>|<%s [^>]*?[^/]>.*?</%s>' % (tg, tg, tg), '', d, flags=re.S)
        d = re.sub(r'(<Section [^>]*?)Length="\d+"', r'\1Length="%d"' % npages, d); d = re.sub(r'PageNumberStart="\d+"', 'PageNumberStart="%d"' % start, d); d = re.sub(r'ContinueNumbering="\w+"', 'ContinueNumbering="false"', d); d = re.sub(r'PageStart="\w+"', 'PageStart="pg1"', d)
        ins = ''.join('<idPkg:Spread src="Spreads/Spread_%s.xml"/>' % s for s in sp) + ''.join('<idPkg:Story src="Stories/Story_%s.xml"/>' % s for s in ['main', 'u390a', 'u3921', 'u3938'] + [q for q in self.stories if q != 'main'])
        i = d.index('<idPkg:MasterSpread'); j = d.index('/>', i) + 2; d = d[:j] + ins + d[j:]
        open(tmp + '/designmap.xml', 'w', encoding='utf8').write(d)
        if os.path.exists(self.out): os.remove(self.out)
        with zipfile.ZipFile(self.out, 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(tmp + '/mimetype', 'mimetype', zipfile.ZIP_STORED)
            for r_, _, fs in os.walk(tmp):
                for f in fs:
                    q = os.path.join(r_, f); a = os.path.relpath(q, tmp)
                    if a != 'mimetype' and not f.startswith('.'): z.write(q, a)
        shutil.rmtree(tmp)
def T(t, b=False, i=False, **k): return dict(dict(t=t, b=b, i=i, v=None, u=False, sh=False, sym=None), **k)
ORN = lambda D, mid: D.para('body left', '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">' + D.group([D.line(0, -12, 162, -12, 'CircleSolidArrowHead', 'CircleSolidArrowHead'), D.line(234, -12, 396, -12, 'CircleSolidArrowHead', 'CircleSolidArrowHead')] + ([D.frame(D.para('Indent-1', '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]" PointSize="24"><Properties><AppliedFont type="string">Wingdings</AppliedFont></Properties><Content>???</Content></CharacterStyleRange>', 'LeftIndent="0" FirstLineIndent="0" Justification="CenterAlign"', last=True), 162, -26, 72, 27)] if mid else []), 'ORNAMENT') + '</CharacterStyleRange>', 'SpaceBefore="18"', last=True)

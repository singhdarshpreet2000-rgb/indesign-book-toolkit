#!/usr/bin/env python3
"""theory.py in.docx out.idml [plan.json] - Word chapter -> IDML in the style of samples 1/2.indd"""
from agri import *
from copy import deepcopy
PT = 12700.0
CRN = '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">%s</CharacterStyleRange>'
EMO = '💡🧠📌'

class Theory:
    def __init__(self, src, out, plan=None):
        self.log = []; self.src = Doc(src); self.D = IDML(BASE + '/x2', out, self.log); self.blocks = []; self.out = out
        self.plan = plan or {}; self.level = 0; self.lastb = 0; self.pics = []; self.nimg = 0; self.title = ''; self.no = None
        self.dropped = []; self.used = {}
    # blocks: dict(kind, xml(list of paragraph xml), text)
    def add(self, kind, xml, tx='', **k): self.blocks.append(dict(kind=kind, xml=xml, tx=tx, **k))
    # ---------------------------------------------------------------- pictures
    def picture(self, pic, maxw=None):
        """pic:pic -> (file name, crop applied)"""
        bl = pic.find('.//' + A + 'blip'); 
        if bl is None: return None
        tgt = self.src.rels[bl.get(R + 'embed')]; data = self.src.z.read('word/' + tgt if not tgt.startswith('/') else tgt[1:])
        sr = pic.find('.//' + A + 'srcRect'); key = (tgt, tuple(sorted(sr.attrib.items())) if sr is not None else ())
        self.used.setdefault(tgt, 0); self.used[tgt] += 1
        if not hasattr(self, 'pc'): self.pc = {}
        if key in self.pc: return self.pc[key]
        im = Image.open(io.BytesIO(data)); fmt = im.format; crop = None
        if sr is not None and sr.attrib:
            l, t, r, b = [int(sr.get(k, 0)) / 100000 for k in 'ltrb']; w, h = im.size
            if max(l, t, r, b) > 0.002: crop = (round(w * max(0, l)), round(h * max(0, t)), round(w * (1 - max(0, r))), round(h * (1 - max(0, b))))
        self.nimg += 1; nm = 'img%02d.%s' % (self.nimg, 'jpg' if fmt == 'JPEG' and not crop else 'png')
        fp = os.path.join(self.D.imgs, nm)
        if fmt in ('PNG', 'JPEG') and not crop: open(fp, 'wb').write(data)
        else:
            if crop: im = im.crop(crop)
            (im if im.mode in ('RGB', 'RGBA', 'L') else im.convert('RGBA')).save(fp)
        self.pc[key] = nm; return nm
    # ---------------------------------------------------------------- shapes in a group / single shape
    def tbparas(self, tx, size, wd=300):
        """text box content -> list of paragraph xml, plus plain text"""
        ps = []; plain = []
        for e in tx:
            if e.tag == W + 'p':
                mk = self.src.marker(e); rr = strip([r for r in self.src.runs(e) if 't' in r or 'math' in r])
                if not rr: continue
                for r in rr: 
                    if 'sh' in r: r['sh'] = False
                j = g(e.find('w:pPr', N), 'w:jc') if e.find('w:pPr', N) is not None else None
                at = 'SpaceBefore="0" SpaceAfter="0"' + (' Justification="CenterAlign"' if j == 'center' else ' Justification="LeftAlign"')
                if mk:
                    rr = [T((mk[1] if mk[0] in ('num', 'let') else '•') + '\t', b=mk[3])] + rr; at += ' LeftIndent="9" FirstLineIndent="-9"'
                ps.append((rr, at)); plain.append(text(rr))
            elif e.tag == W + 'tbl': ps.append((self.tight(self.table(e, wd)[0]), 'TBL')); plain.append('[tbl]')
        return ps, plain
    def tight(self, x):
        """small table inside a diagram box: 7.5 pt, narrow insets"""
        x = re.sub(r'Text(Top|Bottom)Inset="4"', lambda m: 'Text%sInset="%s"' % (m.group(1), '2.4' if m.group(1) == 'Top' else '1.8'), x); x = re.sub(r' PointSize="[^"]*"', '', x)
        return x.replace('<CharacterStyleRange ', '<CharacterStyleRange PointSize="7.5" ')
    def shapes(self, node, sx=1, sy=1, ox=0, oy=0):
        """flatten group -> [(kind, element, x, y, w, h, flipH, flipV)] in points"""
        out = []
        for c in node:
            q = ET.QName(c).localname
            if q in ('grpSp', 'wgp'):
                x = c.find('{*}grpSpPr/{*}xfrm')
                if x is None: out += self.shapes(c, sx, sy, ox, oy); continue
                o, e, co, ce = [x.find('{*}' + k) for k in ('off', 'ext', 'chOff', 'chExt')]
                kx = int(e.get('cx')) / max(1, int(ce.get('cx'))); ky = int(e.get('cy')) / max(1, int(ce.get('cy')))
                out += self.shapes(c, sx * kx, sy * ky, ox + sx * (int(o.get('x')) - int(co.get('x')) * kx), oy + sy * (int(o.get('y')) - int(co.get('y')) * ky))
            elif q in ('wsp', 'pic', 'cxnSp'):
                x = c.find('{*}spPr/{*}xfrm')
                if x is None: continue
                o, e = x.find('{*}off'), x.find('{*}ext')
                out.append((q, c, (ox + sx * int(o.get('x'))) / PT, (oy + sy * int(o.get('y'))) / PT, sx * int(e.get('cx')) / PT, sy * int(e.get('cy')) / PT, x.get('flipH') == '1', x.get('flipV') == '1', int(x.get('rot', 0)) / 60000))
        return out
    def fillof(self, c):
        sp = c.find('{*}spPr')
        if sp.find('{*}noFill') is not None: return 'Swatch/None'
        s = sp.find('{*}solidFill')
        if s is not None:
            k = s[0]; v = k.get('val')
            if v == 'bg1' and k.find('{*}lumMod') is None or v == 'FFFFFF': return 'Color/Paper'
            return GREY
        fr = c.find('{*}style/{*}fillRef')
        if fr is not None and fr.get('idx') not in (None, '0'): return 'Color/Paper'
        return 'Swatch/None'
    def hasline(self, c):
        ln = c.find('{*}spPr/{*}ln')
        if ln is not None and ln.find('{*}noFill') is not None: return False
        if ln is not None and ln.find('{*}solidFill') is not None: return True
        lr = c.find('{*}style/{*}lnRef'); return lr is not None and lr.get('idx') != '0'
    def loose(self, d, dx, dy):
        """a floating drawing as shape tuples, shifted"""
        gd = d.find('.//{*}graphicData')
        if d.find('.//{*}wgp') is not None: r = self.shapes(gd)
        else:
            q = 'pic' if d.find('.//{*}wsp') is None else 'wsp'; c = d.find('.//{*}' + q); e = d.find('.//wp:extent', N); x = c.find('{*}spPr/{*}xfrm')
            r = [(q, c, 0, 0, int(e.get('cx')) / PT, int(e.get('cy')) / PT, x is not None and x.get('flipH') == '1', x is not None and x.get('flipV') == '1', 0)]
        return [(q, c, x + dx, y + dy) + tuple(z) for q, c, x, y, *z in r]
    def cluster(self):
        """Word drawings made of several floating objects anchored in the same / following empty paragraphs -> one diagram.
        self.extra[drawing] = [(drawing, dx, dy)]; members are skipped on their own."""
        st = ET.fromstring(self.src.z.read('word/styles.xml')); dd = st.find('w:docDefaults', N)
        dl = g(dd, 'w:pPrDefault/w:pPr/w:spacing', 'line') or '240'; ds = g(dd, 'w:rPrDefault/w:rPr/w:sz') or '20'
        def off(d, t):
            e = d.find('.//wp:position%s/wp:posOffset' % t, N); return int(e.text) / PT if e is not None else None
        def ht(d): return int(d.find('.//wp:extent', N).get('cy')) / PT
        def wd(d): return int(d.find('.//wp:extent', N).get('cx')) / PT
        self.extra = {}; self.member = set(); B = [e for e in self.src.body]
        rows = []
        for e in B:
            if e.tag != W + 'p': rows.append(None); continue
            rr = self.src.runs(e); t = text(rr).strip() or any('math' in r for r in rr)
            rows.append((t, [r['obj'] for r in rr if 'obj' in r and off(r['obj'], 'V') is not None and off(r['obj'], 'H') is not None],
                         int(g(e, 'w:pPr/w:rPr/w:sz') or ds) / 2 * 1.15 * int(g(e, 'w:pPr/w:spacing', 'line') or dl) / 240))
        for i, r in enumerate(rows):
            if not r: continue
            gs = [d for d in r[1] if d not in self.member and d.find('.//{*}wgp') is not None and wd(d) > 200 and ht(d) > 40]
            small = [d for d in r[1] if d not in self.member and wd(d) < 200 and ht(d) < 80]
            base = gs[0] if gs else small[0] if len(small) >= 3 else None
            if base is None: continue
            top, left = off(base, 'V'), off(base, 'H'); end = top + ht(base); y = 0; ex = []
            if not gs: end = max(off(d, 'V') + ht(d) for d in small)
            for k in range(i, len(rows)):
                q = rows[k]
                if q is None or (k > i and q[0]): break
                for d in q[1]:
                    if d is base or d in self.member: continue
                    a = y + off(d, 'V')
                    if a >= top - 6 and a + ht(d) <= end + 6 and wd(d) < 330: ex.append((d, off(d, 'H') - left, a - top)); self.member.add(d)
                y += q[2]
                if y > end: break
            if ex: self.extra[base] = ex; self.log.append('MERGED %d loose shapes into one diagram' % len(ex))
    def grow(self, real, k):
        if any(s[0] == 'pic' for s in real): return 1
        f = 1.0; import math
        for q, c, x, y, w, h, *_ in real:
            tx = c.find('{*}txbx/' + W + 'txbxContent')
            if tx is None or tx.find(W + 'tbl') is not None or h < 1: continue
            n = 0
            for p in tx.iter(W + 'p'):
                t = strip([r for r in self.src.runs(p) if 't' in r]); 
                if t: n += max(1, math.ceil(width(t, 8.5) * 1.08 / max(10, w * k - 6 - (9 if p.find('.//w:numPr', N) is not None else 0))))
            f = max(f, (n * 10.2 + 3.5) / (h * k))
        return min(f, 1.7)
    def diagram(self, node, more=()):
        sh = [s for s in (self.shapes(node) if node is not None else []) + list(more) if s[4] > 0.4 or s[5] > 0.4]
        real = [s for s in sh if s[0] == 'pic' or s[1].find('{*}spPr/{*}prstGeom') is not None]
        if not real: return None
        x0 = min(s[2] for s in real); y0 = min(s[3] for s in real); x1 = max(s[2] + s[4] for s in real); y1 = max(s[3] + s[5] for s in real)
        k = min((COL - 2) / max(x1 - x0, 1), 0.9 if x1 - x0 > 430 else 0.92)
        items = []; plain = []; lines = []; pics = []; bx = []
        ky = k * self.grow(real, k) * self.plan.get('dy', {}).get('DIAGRAM%d' % (getattr(self, 'dcount', 0) + 1), 1)
        for q, c, x, y, w, h, fh, fv, rot in real:
            X, Y, w, h = (x - x0) * k, (y - y0) * ky, w * k, h * ky
            if q == 'pic':
                nm = self.picture(c); 
                if nm: pics.append(self.D.rect(nm, w, h, x=X, y=Y, anchored=False)); continue
            ge = c.find('{*}spPr/{*}prstGeom').get('prst')
            if ge in ('line', 'straightConnector1') or min(w, h) < 0.5:
                a = [X, Y, X + w, Y + h]
                if fh: a[0], a[2] = a[2], a[0]
                if fv: a[1], a[3] = a[3], a[1]
                ln = c.find('{*}spPr/{*}ln'); hd = ln.find('{*}headEnd') if ln is not None else None; tl = ln.find('{*}tailEnd') if ln is not None else None
                f = lambda t: 'TriangleArrowHead' if t is not None and t.get('type') not in (None, 'none') else 'None'
                L_ = (a[2] - a[0]) ** 2 + (a[3] - a[1]) ** 2
                if L_ < 0.3: continue
                lines.append(self.D.line(*a, l=f(hd), r=f(tl), wt=0.5)); continue
            fill = self.fillof(c); st = 0.75 if self.hasline(c) else 0; rnd = 0; pts = None
            tx = c.find('{*}txbx/' + W + 'txbxContent')
            if ge in ('leftBrace', 'rightBrace'):
                s = 1 if (ge == 'leftBrace') != fh else -1; xl = X + w if s > 0 else X; xm = X + w / 2; xr = X if s > 0 else X + w; r = min(w / 2, h / 6); m = Y + h / 2
                lines.append(self.D.poly([(xl, Y, xl, Y, xm, Y), (xm, Y + r, xm, Y, xm, Y + r), (xm, m - r, xm, m - r, xm, m), (xr, m, xm, m, xm, m), (xm, m + r, xm, m, xm, m + r), (xm, Y + h - r, xm, Y + h - r, xm, Y + h), (xl, Y + h, xm, Y + h, xl, Y + h)], False, wt=0.5)); continue
            if ge == 'arc': lines.append(self.D.poly([(X + w / 2, Y, X, Y, X + w, Y), (X + w, Y + h / 2, X + w, Y, X + w, Y + h / 2)], False, wt=0.5)); continue
            if ge == 'roundRect': rnd = 4
            if ge == 'ellipse':
                e = 0.5523; a, b, cx, cy = w / 2, h / 2, X + w / 2, Y + h / 2
                pts = [(cx, Y, cx - a * e, Y, cx + a * e, Y), (X + w, cy, X + w, cy - b * e, X + w, cy + b * e), (cx, Y + h, cx + a * e, Y + h, cx - a * e, Y + h), (X, cy, X, cy + b * e, X, cy - b * e)]
            if ge == 'triangle': pts = [(X + w / 2, Y), (X, Y + h), (X + w, Y + h)]
            if ge == 'homePlate': pts = [(X, Y), (X, Y + h), (X + w - h / 2, Y + h), (X + w, Y + h / 2), (X + w - h / 2, Y)]
            if ge == 'chevron': pts = [(X, Y), (X + h / 2, Y + h / 2), (X, Y + h), (X + w - h / 2, Y + h), (X + w, Y + h / 2), (X + w - h / 2, Y)]
            ps, pl = self.tbparas(tx, 9, w - 6) if tx is not None else ([], [])
            if not ps:
                if fill == 'Swatch/None' and not st: continue
                bx.append((w * h, self.D.poly(pts or self.D.box(X, Y, w, h), True, fill, st) if not rnd else self.D.poly(self.D.box(X, Y, w, h), True, fill, st, 'Rectangle').replace('ContentType="Unassigned"', 'ContentType="Unassigned"' + self.D.corner(rnd)))); continue
            plain += pl
            xml = ''.join(self.D.para('Table', a if b != 'TBL' else CRN % a, b if b != 'TBL' else '', last=i == len(ps) - 1, **({'size': 9} if b != 'TBL' else {})) for i, (a, b) in enumerate(ps))
            if fill == 'Swatch/None' and any(z[4] > 8 and min(z[4], z[5]) < 1 and Y + 2 < (z[3] - y0) * ky < Y + h - 2 and (z[2] - x0) * k < X + w - 6 and (z[2] + z[4] - x0) * k > X + 6 for z in real if z[0] != 'pic'): fill = 'Color/Paper'
            body = c.find('{*}bodyPr'); va = {'ctr': 'CenterAlign', 'b': 'BottomAlign'}.get(body.get('anchor') if body is not None else None, 'TopAlign')
            if body is not None and body.get('vert') == 'vert270':   # text reads upwards
                fr = self.D.frame(xml, -h / 2, -w / 2, h, w, fill, st, rnd, (1.5, 2.5, 1.5, 2.5), name='DIA', valign=va)
                i = fr.index('ItemTransform="1 0 0 1 0 0"'); bx.append((w * h, fr[:i] + 'ItemTransform="0 -1 1 0 %g %g"' % (X + w / 2, Y + h / 2) + fr[i + 27:])); continue
            bx.append((w * h, self.D.frame(xml, X, Y, w, h, fill, st, rnd, (1.5, 2.5, 1.5, 2.5), name='DIA', valign=va, pts=pts)))
        bx = [b for _, b in sorted(bx, key=lambda z: -z[0])]
        self.dcount = getattr(self, 'dcount', 0) + 1
        return self.D.group(lines + bx + pics if more else lines + pics + bx, 'DIAGRAM%d' % self.dcount), '\n'.join(plain), (x1 - x0) * k, (y1 - y0) * ky
    # ---------------------------------------------------------------- one floating object
    def floating(self, d):
        ext = d.find('.//wp:extent', N); w, h = int(ext.get('cx')) / PT, int(ext.get('cy')) / PT
        pos = d.find('.//wp:positionH/wp:posOffset', N); hx = int(pos.text) / PT if pos is not None else 0
        if d in self.member: return
        if d.find('.//{*}wgp') is not None or d in self.extra:
            more = [z for q in self.extra.get(d, []) for z in self.loose(*q)]
            r = self.diagram(d.find('.//{*}graphicData'), more) if d.find('.//{*}wgp') is not None else self.diagram(None, self.loose(d, 0, 0) + more)
            if r is None: self.dropped.append('decorative icon %dx%d pt' % (w, h)); return
            xml, tx, gw, gh = r
            if not tx and abs(h - 14) < 3 and w > 400: return  # chapter-end ornament: added by us
            return self.add('dia', name='DIAGRAM%d' % self.dcount, xml=[self.D.para('Table', CRN % xml, 'Justification="CenterAlign" SpaceBefore="4" SpaceAfter="6"')], tx=tx, h=gh + 2, w=gw)
        pic = d.find('.//{*}pic')
        if pic is not None and d.find('.//{*}wsp') is None:
            nm = self.picture(pic); k = COL / WORDCOL
            if w < 30 and h < 30: self.dropped.append('small icon %s' % nm); return
            return self.add('pic', None, nm, w=w * k, h=h * k, hx=hx, name=nm)
        c = d.find('.//{*}wsp')
        if c is None: self.log.append('UNKNOWN OBJECT'); return
        tx = c.find('{*}txbx/' + W + 'txbxContent')
        has = tx is not None and (''.join(t.text or '' for t in tx.iter(W + 't', M + 't'))).strip()
        if not has:
            ge = c.find('{*}spPr/{*}prstGeom'); ge = ge.get('prst') if ge is not None else 'freeform'
            if w < 440 or h > 1: self.dropped.append('empty shape %s %dx%d pt' % (ge, w, h))
            return
        if self.no is None and re.match(r'^\d+\.$', has): self.no = int(has[:-1]); return
        self.callout(tx, c, w)
    def callout(self, tx, c, w):
        D = self.D; ps = []; plain = []; first = True; title = False; simple = True
        for e in tx:
            if e.tag == W + 'tbl':
                ps.append(D.para('Table', CRN % self.table(e, 380)[0], 'SpaceBefore="3" SpaceAfter="3"')); simple = False; continue
            if e.tag != W + 'p': continue
            mk = self.src.marker(e); raw = self.src.runs(e)
            rr = strip([r for r in raw if 't' in r or 'math' in r])
            for r in raw:
                if 'obj' in r: self.log.append('OBJECT INSIDE BOX')
            if not rr: continue
            for r in rr:
                if 'sh' in r: r['sh'] = False
            t = text(rr); plain.append(t)
            if first and rr[0].get('t') and rr[0]['t'][0] in EMO:
                title = True; em = rr[0]['t'][0]; rest = (rr[0]['t'][1:] + text(rr[1:])).strip()
                f2 = 'Calibri' if em != '🧠' else 'Arial Rounded MT Bold'
                ps.append(D.para('Table', D.run(dict(T(em), sym='$ID/Segoe UI Emoji'), size=9) + '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]" FontStyle="%s" PointSize="9"><Properties><AppliedFont type="string">%s</AppliedFont></Properties><Content> %s</Content></CharacterStyleRange>' % ('Bold' if f2 == 'Calibri' else 'Regular', f2, esc(rest)), 'SpaceAfter="3"'))
            elif mk:
                simple = False; m = mk[1] if mk[0] in ('num', 'let') else '•'
                ps.append(D.para('Indent', [T(m + '\t', b=mk[3])] + rr, '', size=9))
            else:
                j = g(e.find('w:pPr', N), 'w:jc') if e.find('w:pPr', N) is not None else None
                ps.append(D.para('Body Text', rr, 'Justification="CenterAlign"' if j == 'center' else 'Justification="LeftAlign"' if '\n' in t else '', size=9))
            first = False
        if not ps: return
        ps[-1] = re.sub(r'<CharacterStyleRange [^>]*><Br/></CharacterStyleRange></ParagraphStyleRange>$', '</ParagraphStyleRange>', ps[-1])
        nofill = self.fillof(c) == 'Swatch/None' and not self.hasline(c); t = '\n'.join(plain)
        if nofill and not title and len(t) < 60:   # label under a picture
            lb = dict(kind='label', xml=[D.para('Table head', [T(re.sub(r'\s{3,}', '      ', t.strip()), b=True)], 'SpaceBefore="0" SpaceAfter="4"')], tx=t)
            for z in range(len(self.blocks) - 1, max(-1, len(self.blocks) - 7), -1):
                if self.blocks[z]['kind'] == 'label' or self.blocks[z]['kind'] in ('h2', 'h3'): break
                if self.blocks[z]['kind'] == 'pic': self.blocks.insert(z + 1, lb); return
            return self.add('label', [D.para('Table head', [T(re.sub(r'\s{3,}', '      ', t.strip()), b=True)], 'SpaceBefore="0" SpaceAfter="4"')], t)
        if not title and simple and len(plain) <= 2 and len(t) < 200 and not re.match('Note|Except', t):   # formula / statement: grey one-cell table as in sample 2
            xml = ''.join(D.para('Table', x[1], x[0]) for x in [])
            cells = []
            for q in ps: cells.append(re.sub('ParagraphStyle/Body Text"( Justification="[^"]*")?', 'ParagraphStyle/Table" Justification="CenterAlign"', q))
            tb = D.table([COL], [[dict(col=0, cs=1, rs=1, fill=GREY, xml=''.join(cells))]], 0)
            return self.add('eq', [D.para('Table', CRN % tb, 'Justification="CenterAlign" SpaceBefore="3" SpaceAfter="6"')], t)
        fr = D.frame(''.join(ps), 0, -40, COL - 1, 40, GREY, 0.75, 7, (5, 7, 5, 7), auto=True, name='CALLOUT', anchored=True)
        self.add('box', [D.para('Table', CRN % fr, 'SpaceBefore="4" SpaceAfter="6"')], t)
    # ---------------------------------------------------------------- tables
    def cellxml(self, c, w, hdr):
        o = []; D = self.D; plain = []
        for e in c.findall('*'):
            if e.tag == W + 'tbl':
                for p in e.iter(W + 'p'):
                    rr = strip([r for r in self.src.runs(p) if 't' in r])
                    if rr: o.append(('Table', rr, 'Justification="LeftAlign"')); plain.append(text(rr))
                self.log.append('NESTED TABLE flattened'); continue
            if e.tag != W + 'p': continue
            mk = self.src.marker(e); raw = self.src.runs(e)
            rr = [r for r in raw if 't' in r or 'math' in r]
            for r in rr:
                if 'sh' in r: r['sh'] = False
            for r in raw:
                if 'obj' in r:
                    pc = r['obj'].find('.//{*}pic')
                    if r['obj'].find('.//{*}wgp') is None and pc is not None:
                        ext = r['obj'].find('.//wp:extent', N); pw, ph = int(ext.get('cx')) / PT, int(ext.get('cy')) / PT; k = min(COL / WORDCOL, (w - 8) / pw)
                        o.append(('Table', [{'xml': D.rect(self.picture(pc), pw * k, ph * k)}], 'Justification="CenterAlign"'))
                    else: 
                        tx = ''.join(t.text or '' for t in r['obj'].iter(W + 't')); self.dropped.append('shape in table cell ' + tx[:40])
            rr = strip(rr)
            if not rr: continue
            j = g(e.find('w:pPr', N), 'w:jc') if e.find('w:pPr', N) is not None else None
            t = text(rr); plain.append(t)
            at = 'Justification="CenterAlign"' if j == 'center' else 'Justification="LeftAlign"' if w < 200 or '\n' in t else ''
            if mk and mk[0] in ('bullet', 'o'):
                L = 18 if w > 130 else 12 if w > 80 else 8
                o.append(('Table', rr, '%s LeftIndent="%d" FirstLineIndent="-%d" BulletsAndNumberingListType="BulletList"' % ('Justification="LeftAlign"' if w < 200 else '', L, L)))
            elif mk: o.append(('Table', [T(mk[1] + '\t', b=mk[3])] + rr, '%s LeftIndent="15" FirstLineIndent="-15"' % ('Justification="LeftAlign"' if w < 200 else '')))
            else: o.append(('Table', rr, at))
        if not o: o = [('Table', [], '')]
        return ''.join(D.para(s, r, a, last=i == len(o) - 1) for i, (s, r, a) in enumerate(o)), '\n'.join(plain)
    BR = '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"><Br/></CharacterStyleRange></ParagraphStyleRange>'
    def splitrows(self, rows, ws):
        """a body row taller than ~200 pt cannot break over pages: stack it as several rows without a line between them"""
        import math; out = []
        for r in rows:
            if any(c['rs'] > 1 or '<Rectangle' in c['xml'] or '<Table' in c['xml'] for c in r): out.append(r); continue
            C = []
            for c in r:
                w = sum(ws[c['col']:c['col'] + c['cs']]) - 6; ps = re.findall(r'<ParagraphStyleRange .*?</ParagraphStyleRange>', c['xml'], re.S)
                hs = [max(1, math.ceil(F[''].getlength(re.sub(r'<[^>]+>', '', p)) * 0.09 * 1.06 / max(10, w - (18 if 'BulletList' in p else 0)))) * 10.8 for p in ps]; C.append((ps, hs))
            H_ = max(sum(h) for _, h in C); n = int(math.ceil(H_ / 110)) if H_ > 200 else 1
            if n == 1 or max(len(p) for p, _ in C) < 4: out.append(r); continue
            cum = lambda hs: [sum(hs[:i]) for i in range(len(hs))]
            for k in range(n):
                row = []
                for c, (ps, hs) in zip(r, C):
                    q = [p for p, y in zip(ps, cum(hs)) if k * H_ / n <= y < (k + 1) * H_ / n]
                    q = [p if p.endswith(self.BR) else p[:-len('</ParagraphStyleRange>')] + self.BR for p in q]
                    if q: q[-1] = q[-1][:-len(self.BR)] + '</ParagraphStyleRange>'
                    row.append(dict(c, xml=''.join(q) or self.D.para('Table', [], last=True), row=len(out), part=(k > 0, k < n - 1)))
                out.append(row)
            self.log.append('TALL ROW split into %d' % n)
        if len(out) != len(rows):
            y = 0
            for i, r in enumerate(out):
                for c in r: c['row'] = i
        return out
    def table(self, t, total=COL):
        gc = [int(x.get(W + 'w')) for x in t.find('w:tblGrid', N)]; rows = t.findall('w:tr', N)
        # keep only grid lines that are really used
        use = set(); R_ = []
        for r in rows:
            gb = g(r, 'w:trPr/w:gridBefore'); p = int(gb) if gb else 0; cc = []
            for c in r.iterchildren(W + 'tc', W + 'sdt'):
                if c.tag == W + 'sdt': c = c.find('.//' + W + 'tc')
                tp = c.find('w:tcPr', N); s = int(g(tp, 'w:gridSpan') or 1)
                vm = None if tp.find('w:vMerge', N) is None else (tp.find('w:vMerge', N).get(W + 'val') or 'continue')
                cc.append([p, p + s, vm, c, tp]); use.add(p); p += s; use.add(p)
            R_.append(cc)
        nG = max(max(c[1] for c in r) for r in R_); 
        while len(gc) < nG: gc.append(400)
        ed = sorted(use | {0, nG}); ix = {e: i for i, e in enumerate(ed)}; ws = [sum(gc[a:b]) for a, b in zip(ed, ed[1:])]
        k = total / sum(ws); ws = [w * k for w in ws]; hdr = 0; grey = []
        out = []; plain = []
        own = [[None] * len(ws) for _ in R_]
        for i, r in enumerate(R_):
            row = []
            for a, b, vm, c, tp in r:
                a, b = ix[a], ix[b]
                if vm == 'continue' and i and own[i - 1][a] is not None: 
                    cell = own[i - 1][a]; cell['rs'] += 1
                    for q in range(a, b): own[i][q] = cell
                    ex = ''.join(x.text or '' for x in c.iter(W + 't')).strip()
                    if ex: self.log.append('TEXT IN MERGED CELL ' + ex[:50])
                    continue
                f = g(tp, 'w:shd', 'fill'); cw = sum(ws[a:b]); xml, pl = self.cellxml(c, cw, f == 'BFBFBF')
                va = {'center': 'CenterAlign', 'bottom': 'BottomAlign'}.get(g(tp, 'w:vAlign'))
                cell = dict(col=a, cs=b - a, rs=1, fill=GREY if f not in (None, 'auto', 'FFFFFF') else None, xml=xml, valign=va, row=i)
                for q in range(a, b): own[i][q] = cell
                row.append(cell); plain.append(pl)
            miss = [q for q in range(len(ws)) if own[i][q] is None]
            while miss:
                a = miss[0]; b = a
                while b in miss: miss.remove(b); b += 1
                cell = dict(col=a, cs=b - a, rs=1, xml=self.D.para('Table', [], last=True)); row.append(cell)
                for q in range(a, b): own[i][q] = cell
            row.sort(key=lambda c: c['col']); out.append(row)
        for i, row in enumerate(out):
            if row and all(c.get('fill') for c in row) and all(c['rs'] == 1 for c in row): hdr = i + 1
            else: break
        out = self.splitrows(out, ws)
        if hdr >= len(out) or hdr > 2: hdr = 0 if hdr >= len(out) else hdr
        return self.D.table(ws, out, min(hdr, 2)), '\n'.join(plain), len(out)
    # ---------------------------------------------------------------- body
    def late(self, d):
        if d.find('.//{*}pic') is None or d.find('.//{*}wgp') is not None: return False
        v = d.find('.//wp:positionV/wp:posOffset', N); h = d.find('.//wp:positionH/wp:posOffset', N)
        return v is not None and h is not None and int(v.text) / PT > 20 and int(h.text) / PT > 200
    def flushfloats(self, fl):
        for d in fl: self.floating(d)
    def run(self):
        D = self.D; titlep = []; started = False; hold = []; pend = []; self.cluster()
        for e in self.src.body:
            if e.tag == W + 'sdt': continue
            if e.tag == W + 'tbl':
                self.flushfloats(pend); pend = []
                xml, pl, nr = self.table(e); self.level = 0; started = True
                self.add('table', [D.para('Table', CRN % xml, 'SpaceBefore="3" SpaceAfter="6"')], pl, rows=nr); continue
            if e.tag != W + 'p': continue
            raw = self.src.runs(e); objs = [r['obj'] for r in raw if 'obj' in r]
            mk = self.src.marker(e); rr = strip([r for r in raw if 'obj' not in r]); t = text(rr).strip()
            pp = e.find('w:pPr', N); shd = g(pp, 'w:shd', 'fill') if pp is not None else None; j = g(pp, 'w:jc') if pp is not None else None
            if not started:
                if shd == 'BFBFBF' or mk or (t and j != 'center'): started = True; self.title = ' '.join(x.strip() for x in titlep)
                else:
                    if t: titlep.append(t)
                    self.flushfloats(objs); continue
            if not t and not any('math' in r for r in rr):
                if objs: self.flushfloats(objs)
                continue
            alls = sum(len(r['t']) for r in rr if r.get('sh') and 't' in r); tot = sum(len(r.get('t', '')) for r in rr)
            head = shd == 'BFBFBF' or alls > 0.6 * tot
            if head and shd != 'BFBFBF' and any(q.tag in (M + 'f', M + 'rad') for r in rr if 'math' in r for q in r['math'].iter()):   # shaded formula: grey centred box, as the publisher does
                self.flushfloats(pend); pend = []
                for r in rr:
                    if 'sh' in r: r['sh'] = False
                tb = D.table([COL], [[dict(col=0, cs=1, rs=1, fill=GREY, xml=D.para('Table', rr, 'Justification="CenterAlign"', last=True))]], 0)
                self.add('eq', [D.para('Table', CRN % tb, 'Justification="CenterAlign" SpaceBefore="3" SpaceAfter="6"')], t); self.flushfloats(objs); continue
            if head:
                late = [o for o in pend if self.late(o)]; self.flushfloats([o for o in pend if o not in late]); pend = []
                h2 = shd == 'BFBFBF'; rr = [dict(r, b=False) if 't' in r else r for r in rr]
                for r in rr:
                    if 't' in r: r['t'] = r['t'].replace('\n', ' ').replace('\t', ' ')
                pre = mk[1] + ' ' if mk and mk[0] in ('num', 'let') else ''
                D_ = [T(' ' + pre)] + rr; x = D.inline(D_) + (D.run(T('..'), color=GREY) if not h2 else '')
                self.level = 0 if h2 or not pre else 0; self.lastb = 0
                self.add('h2' if h2 else 'h3', [D.para('Subhead-2' if h2 else 'subhead-3', x, 'KeepWithNext="2"')], pre + t); pend = late + objs; continue
            brk = ' Justification="LeftAlign"' if '\n' in t else ''
            if mk:
                kind, m, il, b = mk
                if kind in ('num', 'let'):
                    lv = 1 if kind == 'num' else (2 if self.level >= 1 and self.numk == 'num' or getattr(self, 'letlv', 0) == 2 and self.level == 2 else 1)
                    if kind == 'num':   # Word often starts a list at level 2: only a level deeper than the first number of this part is nested
                        if not self.level or getattr(self, 'baseil', None) is None: self.baseil = il
                        self.baseil = min(self.baseil, il); lv = 2 if il > self.baseil else 1
                    if kind == 'let': self.letlv = lv
                    self.level = lv; self.numk = kind; self.lastb = 0
                    # a short numbered label is a run-in heading of the list: bold as in sample 2
                    short = len(t) < 70 and not any(r.get('b') for r in rr)
                    self.pendnum = len(self.blocks) if short else None
                    mb = b or rr[0].get('b', False)
                    self.add('num', None, m + ' ' + t, lv=lv, m=m, mb=mb, rr=rr, short=short, brk=brk)
                else:
                    if kind == 'o': lv = min(3, self.lastb + 1 if self.lastb else self.level + 1); self.lasto = True
                    else: lv = min(3, self.level + 1 + (1 if il >= 1 and self.lastb else 0)); self.lasto = False; self.lastb = lv
                    P = self.blocks[-1] if self.blocks else None
                    if P and P['kind'] == 'num' and P.get('short'): P['bold'] = True
                    st = ['Indent', 'Indent-1', 'Indent-2'][lv - 1]
                    self.add('bul', [D.para(st, [T('\t' * (lv - 1) + '•\t')] + rr, brk.strip())], t)
            else:
                at = []
                if j == 'center': at.append('Justification="CenterAlign"')
                elif brk: at.append(brk.strip())
                allb = all(r.get('b') for r in rr if r.get('t', 'x').strip()) and len(t) < 110
                if len(t) < 90 and (allb or t.endswith(':')): at.append('KeepWithNext="1"')
                self.level = 0; self.lastb = 0
                m1 = re.match(r'^(\d{1,2}[.)])\s+(?=\S)', rr[0].get('t', '')) if j != 'center' else None
                if m1 and not allb: rr = [dict(rr[0], t=m1.group(1) + '\t' + rr[0]['t'][m1.end():])] + rr[1:]
                self.add('lab' if allb else 'p', [D.para('Indent' if m1 and not allb else 'body left', rr, ' '.join(at))], t)
            self.flushfloats(pend); pend = []
            if objs: self.flushfloats([o for o in objs if not self.late(o)]); pend = [o for o in objs if self.late(o)]
        self.flushfloats(pend)
        for z, b in enumerate(self.blocks):
            nx = self.blocks[z + 1]['kind'] if z + 1 < len(self.blocks) else ''
            if b['kind'] == 'num':
                rr = [dict(r, b=True) if 't' in r and b.get('bold') else r for r in b['rr']]
                st = ['Indent', 'Indent-1'][b['lv'] - 1]
                b['xml'] = [D.para(st, [T('\t' * (b['lv'] - 1) + b['m'] + '\t', b=b['mb'] or b.get('bold', False))] + rr, (b['brk'].strip() + (' KeepWithNext="1"' if b.get('bold') or nx == 'bul' and len(b['tx']) < 70 else '')).strip())]
        self.picrows()
    def picrows(self):
        """pictures: consecutive ones side by side; centred, natural size"""
        out = []; i = 0; B = self.blocks; D = self.D
        while i < len(B):
            if B[i]['kind'] != 'pic': out.append(B[i]); i += 1; continue
            row = [B[i]]; i += 1
            while i < len(B) and B[i]['kind'] == 'pic' and sum(p['w'] for p in row) + B[i]['w'] + 10 * len(row) <= COL: row.append(B[i]); i += 1
            sc = self.plan.get('scale', {}).get(row[0]['name'], 1)
            tw = sum(p['w'] for p in row); boost = min(1.35, 280 / tw) if tw < 270 else 1
            for p in row: p['w'] *= boost; p['h'] *= boost
            rr = []
            for q, p in enumerate(row):
                s = min(sc, (COL - 1) / p['w'])
                if q: rr.append(T('   '))
                rr.append({'xml': D.rect(p['name'], p['w'] * s, p['h'] * s)})
            out.append(dict(kind='pics', xml=[D.para('Table', rr, 'Justification="CenterAlign" SpaceBefore="3" SpaceAfter="4"' + (' KeepWithNext="1"' if i < len(B) and B[i]['kind'] == 'label' else ''))], tx='', name=row[0]['name'], h=max(p['h'] for p in row), w=sum(p['w'] for p in row)))
        self.blocks = out
    def finish(self, start=1, npages=None):
        D = self.D; order = self.plan.get('order') or list(range(len(self.blocks)))
        assert sorted(order) == list(range(len(self.blocks))), 'plan does not match'
        tb = D.table([76, 27], [[dict(col=0, cs=1, rs=1, fill='Color/C=0 M=0 Y=0 K=15', xml=D.para('Chapter no', [T('CHAPTER')], 'Justification="LeftAlign"', last=True)), dict(col=1, cs=1, rs=1, fill='Color/Black', xml=D.para('Chapter no', [T('%d' % self.no)], last=True, color='Color/Paper'))]], 0)
        tb = tb.replace('CellStyle/Cell Style 1', 'CellStyle/$ID/[None]').replace(' TextTopInset="4"', ' LeftEdgeStrokeWeight="0" RightEdgeStrokeWeight="0" TopEdgeStrokeWeight="0" BottomEdgeStrokeWeight="0" TextTopInset="4"')
        main = D.para('Chapter no', CRN % tb) + D.para('Chapter head', [T(self.title)])
        words = 0; adj = self.plan.get('adj', {})
        for i in order:
            x = self.blocks[i]['xml'][0]
            if str(i) in adj: x = self.tweak(x, adj[str(i)])
            main += x; words += len(self.blocks[i]['tx'].split())
        main += ORN(D, False)
        D.write(main, self.title, npages or int(words / 170 + 14), start)
        json.dump(dict(title=self.title, no=self.no, kinds=['no', 'title'] + [self.blocks[i]['kind'] for i in order] + ['orn'], order=order, texts=[self.blocks[i]['tx'] for i in order], kwn=[int((re.match(r'<ParagraphStyleRange [^>]*KeepWithNext="(\d)', self.blocks[i]['xml'][0]) or [0, 0])[1]) for i in order], dropped=self.dropped, log=self.log, scalable={str(i): [b['name'], b['h']] for i, b in enumerate(self.blocks) if b['kind'] == 'pics'}, hdr=[int((re.search(r'HeaderRowCount="(\d)', self.blocks[i]['xml'][0]) or [0, 0])[1]) for i in order], dias={str(i): b['name'] for i, b in enumerate(self.blocks) if b['kind'] == 'dia'}), open(os.path.splitext(self.out)[0] + '.json', 'w'), ensure_ascii=False, indent=0)
    def tweak(self, x, attrs):
        def f(m):
            s = m.group(0)
            for k, v in attrs.items(): s = re.sub(r' %s="[^"]*"' % k, '', s); s = s[:-1] + ' %s="%s">' % (k, v)
            return s
        return re.sub(r'^<ParagraphStyleRange [^>]*>', f, x)
def build(src, out, plan=None, start=1):
    t = Theory(src, out, plan); t.run(); t.finish(start); return t
if __name__ == '__main__':
    t = build(sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None)
    from collections import Counter
    print(t.no, t.title, Counter(b['kind'] for b in t.blocks)); print('dropped', Counter(t.dropped)); print('\n'.join(t.log))

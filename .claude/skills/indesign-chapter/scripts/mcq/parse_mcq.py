#!/usr/bin/env python3
"""parse_mcq.py  <chapter.docx> <out.json>

Parses a bilingual (English/Hindi) MCQ chapter in the "First Year Vet MCQs" Word format into
structured blocks for build_mcq.jsx, in Chapter 1's house format. Every deviation from the Word text
is recorded in out.json["changes"] with its location. Unknown paragraphs abort the run (exit 2).

InDesign paragraph text conventions (as typeset in chap-1.indd):
  question   "N.\t<text>"            number bold (A/R: "N.\tAssertion (A): " bold)
  line       "\t<text>"              Hindi question / instruction / statement lead-in
  item       "\t1.\t<text>"          numbered statement / sequence item
  option     "\t(A)\t<text>"
  matchhead  "\t<List-I ...>\t<List-II ...>"
  matchrow   "\tP.\t<left>\t1.\t<right>"
"""
import json, re, sys, unicodedata, zipfile

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def runs_of(p_xml):
    """[(text, bold, sup)] for a paragraph's runs; tabs -> \t, breaks -> \n."""
    out = []
    for r in re.findall(r'<w:r[ >].*?</w:r>', p_xml, re.S):
        rpr = re.search(r'<w:rPr>.*?</w:rPr>', r, re.S)
        rpr = rpr.group(0) if rpr else ''
        bold = bool(re.search(r'<w:b/>|<w:b w:val="(1|true|on)"/>', rpr))
        sup = 'w:val="superscript"' in rpr
        t = ''
        for m in re.finditer(r'<w:t(?: [^>]*)?>([^<]*)</w:t>|<w:tab/>|<w:br/>|<w:cr/>', r):
            g = m.group(0)
            t += '\t' if g == '<w:tab/>' else '\n' if g in ('<w:br/>', '<w:cr/>') else m.group(1)
        if t:
            out.append([unescape(t), bold, sup])
    return out


def unescape(s):
    return (s.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
             .replace('&apos;', "'").replace('&amp;', '&'))


def text_of(p_xml):
    return ''.join(r[0] for r in runs_of(p_xml))


class Parser:
    def __init__(self, path):
        self.path = path
        z = zipfile.ZipFile(path)
        x = z.read('word/document.xml').decode('utf8')
        body = x.split('<w:body>')[1]
        self.blocks = re.findall(r'<w:tbl>.*?</w:tbl>|<w:p[ >].*?</w:p>|<w:p/>', body, re.S)
        self.changes = []
        self.chapter = None

    def log(self, where, kind, before, after, note=''):
        self.changes.append({'where': where, 'kind': kind, 'before': before, 'after': after, 'note': note})

    OPEN_BEFORE = set(' \t\n([{/\u2014\u2013-')

    def quotes(self, s, where):
        """Straight quotes -> typographic quotes (Chapter 1 house style). Opening after start/space/bracket,
        closing (or apostrophe) otherwise."""
        if "'" not in s and '"' not in s:
            return s
        out = []
        for i, ch in enumerate(s):
            prev = s[i - 1] if i else ' '
            if ch == "'":
                out.append('\u2018' if prev in self.OPEN_BEFORE else '\u2019')
            elif ch == '"':
                out.append('\u201c' if prev in self.OPEN_BEFORE else '\u201d')
            else:
                out.append(ch)
        r = ''.join(out)
        self.log(where, 'typography', s, r, 'straight quotes set as typographic quotes (Chapter 1 style)')
        return r

    def clean(self, s, where, log=True):
        """Whitespace normalisation that keeps every word: trims ends, collapses repeated spaces."""
        s2 = unicodedata.normalize('NFC', s)
        s3 = re.sub(r'(?<=\S) {2,}(?=\S)', ' ', s2).strip(' ')
        if log and s3 != s2.strip(' '):
            self.log(where, 'whitespace', s, s3, 'repeated spaces collapsed to one')
        if s2 != s:
            self.log(where, 'unicode', s, s2, 'Unicode NFC normalisation (same characters, canonical encoding)')
        return self.quotes(s3, where)

    def run(self):
        B = self.blocks
        i = 0
        paras = []  # (index, kind, xml)
        for k, b in enumerate(B):
            paras.append((k, 'tbl' if b.startswith('<w:tbl>') else 'p', b))
        texts = [(k, kd, b, (text_of(b) if kd == 'p' else '')) for k, kd, b in paras]

        # ---- opener -------------------------------------------------------
        pos = 0
        def next_nonblank(pos):
            while pos < len(texts) and texts[pos][1] == 'p' and not texts[pos][3].strip():
                pos += 1
            return pos

        pos = next_nonblank(pos)
        t0 = texts[pos][3]
        m = re.match(r'\s*Chapter\s*([\d ]+?)\s*$', t0)
        if not m:
            raise SystemExit(f'ERROR {self.path}: first paragraph is not "Chapter N": {t0!r}')
        num = int(m.group(1).replace(' ', ''))
        self.chapter = num
        box = f'CHAPTER - {num}'
        self.log(f'Ch{num} opener', 'house-style', t0, box, 'chapter number set in Chapter 1 box format')
        pos = next_nonblank(pos + 1)
        title_raw = texts[pos][3]
        title = self.clean(title_raw, f'Ch{num} title')
        if title.startswith('Topic:'):
            t2 = title[len('Topic:'):].strip()
            self.log(f'Ch{num} title', 'text', title, t2, '"Topic:" label removed from chapter title')
            title = t2
        title = self.fix_known_typos(title, f'Ch{num} title')
        pos = next_nonblank(pos + 1)

        # authors (bold paragraph with superscripts)
        auth_runs = [[unicodedata.normalize('NFC', r[0]), r[1], r[2]] for r in runs_of(texts[pos][2])]
        if not re.search(r'Dr\.|Prof|\w', ''.join(r[0] for r in auth_runs)):
            raise SystemExit(f'ERROR Ch{num}: no author paragraph')
        pos += 1
        affs = []
        while pos < len(texts) and texts[pos][1] == 'p':
            t = texts[pos][3]
            if not t.strip():
                pos += 1; continue
            if t.strip().lower().startswith('corresponding author'):
                break
            if re.match(r'\s*(Q\s*\d+\.|Topic:)', t):
                break
            affs.append(self.clean(t, f'Ch{num} affiliation'))
            pos += 1
        corr = None
        if pos < len(texts) and texts[pos][3].strip().lower().startswith('corresponding author'):
            ct = self.clean(texts[pos][3], f'Ch{num} corresponding author')
            corr = re.sub(r'(?i)^corresponding author\s*:\s*', '', ct)
            pos += 1
        # affiliation numbering: Word auto-numbers these (numPr) -> numbers 1..n as superscripts in Ch1
        # corresponding author marker '*' (Ch1 style): match e-mail to an author name
        star_after = self.match_corresponding(auth_runs, corr, num)

        opener = {'box': box, 'title': title, 'authors': auth_runs, 'affiliations': affs,
                  'corresponding': corr, 'starAfterSup': star_after}

        # ---- body ---------------------------------------------------------
        items = []  # sequence of blocks
        q = None
        state = 'body'
        keys = []
        while pos < len(texts):
            k, kd, xml, t = texts[pos]
            pos += 1
            if kd == 'tbl':
                rows = []
                for tr in re.findall(r'<w:tr[ >].*?</w:tr>', xml, re.S):
                    rows.append([self.clean(''.join(text_of(p) for p in re.findall(r'<w:p[ >].*?</w:p>', tc, re.S)), f'Ch{num} answer key')
                                 for tc in re.findall(r'<w:tc>.*?</w:tc>', tr, re.S)])
                if state != 'key':
                    raise SystemExit(f'ERROR Ch{num}: table outside answer key at block {k}')
                # each 10x10 key covers one set of 100: cell (r,c) must be number base + 10r + c + 1
                base = len(keys) * 100
                for ri, r in enumerate(rows):
                    for ci, c in enumerate(r):
                        mk = re.match(r'^(\d+)-([A-D])$', c)
                        if not mk:
                            raise SystemExit(f'ERROR Ch{num}: answer key cell {c!r} (key {len(keys)+1} r{ri+1}c{ci+1})')
                        want = base + ri * 10 + ci + 1
                        if int(mk.group(1)) != want:
                            fixed = f'{want}-{mk.group(2)}'
                            self.log(f'Ch{num} answer key {len(keys)+1}, row {ri+1} col {ci+1}', 'text', c, fixed,
                                     'question number in key cell mistyped; corrected from its grid position (answer letter unchanged)')
                            r[ci] = fixed
                items.append({'type': 'keytable', 'rows': rows}); keys.append(rows)
                continue
            raw = t
            if not raw.strip():
                continue
            s = unicodedata.normalize('NFC', raw)
            where = f'Ch{num} ' + (f'Q{q["n"]}' if q else 'start')
            st = s.strip()
            if re.match(r'Topic\s*:', st):
                q = None
                topic = self.clean(re.sub(r'^Topic\s*:\s*', '', st), where)
                self.log(f'Ch{num} before Q{self.next_q_hint(texts, pos)}', 'house-style', st, topic,
                         '"Topic:" label dropped; topic set in Chapter 1 section-heading box')
                items.append({'type': 'topic', 'text': topic})
                continue
            if st.startswith('ANSWER KEY'):
                q = None; state = 'key'
                if st != 'ANSWER KEY / उत्तर कुंजी':
                    self.log(f'Ch{num} answer key', 'text', st, 'ANSWER KEY / उत्तर कुंजी', 'heading normalised')
                items.append({'type': 'keyhead'})
                continue
            if st.startswith('★'):
                mm = re.match(r'★\s*(High-confusion questions \(for teacher reference\):)\s*(.*)$', st)
                if not mm:
                    raise SystemExit(f'ERROR Ch{num}: unexpected star line {st!r}')
                nums = self.clean(mm.group(2), f'Ch{num} high-confusion list')
                items.append({'type': 'star', 'label': mm.group(1), 'nums': nums})
                continue
            if state == 'key':
                raise SystemExit(f'ERROR Ch{num}: unexpected paragraph in answer key: {st!r}')

            mq = re.match(r'Q\s*(\d+)\s*\.\s*(.*)$', st, re.S)
            if mq:
                n = int(mq.group(1)); body = self.clean(mq.group(2), f'Ch{num} Q{n}')
                ar = body.startswith('Assertion (A):')
                q = {'type': 'q', 'n': n, 'ar': ar, 'lines': []}
                items.append(q)
                if ar:
                    q['lines'].append({'k': 'question', 'num': f'{n}.', 'bold': 'Assertion (A): ',
                                       'text': body[len('Assertion (A):'):].strip()})
                else:
                    q['lines'].append({'k': 'question', 'num': f'{n}.', 'bold': '', 'text': body})
                continue
            if q is None:
                raise SystemExit(f'ERROR Ch{num}: paragraph outside a question: {st!r}')
            sep = bool(re.search(r'\s[—–]\s', st))
            line = self.clean(st, where, log=not sep)
            if '\t' in line or '\n' in line:
                self.log(where, 'whitespace', line, re.sub(r'[\t\n]+', ' ', line), 'tab/line break inside paragraph replaced by space')
                line = re.sub(r'[\t\n]+', ' ', line)
            mo = re.match(r'\(([A-D])\)\s*(.*)$', line)
            ml = re.match(r'(Reason \(R\):|अभिकथन \(A\):|कारण \(R\):)\s*(.*)$', line)
            mm = re.match(r'([PQRS])\.\s*(.*?)\s+[—–-]{1,2}\s+(\d)\.\s*(.*)$', line)
            mh = re.match(r'((?:List|सूची)-I\b.*?)\s+[—–-]{1,2}\s+((?:List|सूची)-II\b.*)$', line)
            mi = re.match(r'(\d)\.\s+(.*)$', line)
            if mo:
                q['lines'].append({'k': 'option', 'letter': mo.group(1), 'text': mo.group(2)})
            elif ml:
                q['lines'].append({'k': 'line', 'bold': ml.group(1), 'text': ml.group(2)})
            elif mh:
                self.log(where, 'house-style', line, f'{mh.group(1)} ⇥ {mh.group(2)}', 'list separator " — " set as a tab (Chapter 1 layout)')
                q['lines'].append({'k': 'matchhead', 'left': mh.group(1), 'right': mh.group(2)})
            elif mm:
                self.log(where, 'house-style', line, f'{mm.group(1)}. {mm.group(2)} ⇥ {mm.group(3)}. {mm.group(4)}', 'list separator " — " set as a tab (Chapter 1 layout)')
                q['lines'].append({'k': 'matchrow', 'l': mm.group(1), 'left': mm.group(2), 'n': mm.group(3), 'right': mm.group(4)})
            elif mi:
                q['lines'].append({'k': 'item', 'num': mi.group(1) + '.', 'text': mi.group(2)})
            else:
                if re.search(r'\s[—–]\s', line) and re.match(r'[PQRS]\.', line):
                    raise SystemExit(f'ERROR Ch{num} {where}: unparsed match row {line!r}')
                q['lines'].append({'k': 'line', 'bold': '', 'text': line})
        self.validate(items, num)
        return {'chapter': num, 'source': self.path, 'opener': opener, 'items': items, 'changes': self.changes}

    def next_q_hint(self, texts, pos):
        for k, kd, xml, t in texts[pos:pos + 5]:
            m = re.match(r'\s*Q\s*(\d+)', t)
            if m:
                return m.group(1)
        return '?'

    KNOWN_TYPOS = [('Fo dder', 'Fodder')]

    def fix_known_typos(self, s, where):
        for a, b in self.KNOWN_TYPOS:
            if a in s:
                s2 = s.replace(a, b)
                self.log(where, 'text', s, s2, f'typo "{a}" -> "{b}"')
                s = s2
        return s

    def match_corresponding(self, auth_runs, email, num):
        if not email:
            return None
        local = re.sub(r'[^a-z]', '', email.split('@')[0].lower())
        names, cur = [], ''
        for t, b, sup in auth_runs:
            if sup:
                names.append((cur, t)); cur = ''
            else:
                cur += t
        if cur.strip(' ,'):
            names.append((cur, ''))
        best = None
        if len(names) == 1:
            best = (1, 0, names[0][0].strip(' ,'), names[0][1])
        else:
            stop = {'dr', 'kr', 'kumar', 'and', 'prof'}
            for idx, (nm, supn) in enumerate(names):
                parts = [w for w in re.split(r'[^a-z]+', nm.lower()) if len(w) > 2 and w not in stop]
                score = sum(len(w) for w in parts if w in local)
                if score and (best is None or score > best[0]):
                    best = (score, idx, nm.strip(' ,'), supn)
        if not best:
            self.log(f'Ch{num} authors', 'query', email, '', 'could not match corresponding e-mail to an author; no * marker added')
            return None
        self.log(f'Ch{num} authors', 'house-style', best[2], best[2] + ' ' + best[3] + '*',
                 'corresponding-author marker * added after the matching author (Chapter 1 style); "*" also prefixed to the Corresponding author line')
        return best[1]

    def validate(self, items, num):
        qs = [it for it in items if it['type'] == 'q']
        ns = [q['n'] for q in qs]
        if ns != list(range(1, len(ns) + 1)):
            raise SystemExit(f'ERROR Ch{num}: question numbers not 1..N: gaps near {[(a,b) for a,b in zip(ns,ns[1:]) if b!=a+1][:5]}')
        for q in qs:
            letters = [l['letter'] for l in q['lines'] if l['k'] == 'option']
            if letters != ['A', 'B', 'C', 'D']:
                raise SystemExit(f'ERROR Ch{num} Q{q["n"]}: options {letters}')
        keys = [c for it in items if it['type'] == 'keytable' for r in it['rows'] for c in r if c]
        kn = [int(c.split('-')[0]) for c in keys]
        if sorted(kn) != ns:
            raise SystemExit(f'ERROR Ch{num}: answer key covers {len(kn)} numbers vs {len(ns)} questions')


if __name__ == '__main__':
    p = Parser(sys.argv[1])
    data = p.run()
    json.dump(data, open(sys.argv[2], 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    qs = [it for it in data['items'] if it['type'] == 'q']
    kinds = {}
    for q in qs:
        for l in q['lines']:
            kinds[l['k']] = kinds.get(l['k'], 0) + 1
    print(f"Ch{data['chapter']}: {data['opener']['title']!r} questions={len(qs)} "
          f"topics={sum(1 for it in data['items'] if it['type']=='topic')} keys={sum(1 for it in data['items'] if it['type']=='keytable')} "
          f"lines={kinds} changes={len(data['changes'])}")

#!/usr/bin/env python3
"""mcq.py in.docx out.idml chapterNo - MCQ Word table -> 5.indd format"""
from agri import *
def build(src, out, no, start=1):
    log = []; W_ = Doc(src); D = IDML(BASE + '/x5', out, log); m = []; key = []; nq = 0; title = None
    TABS = [18, 36, 198, 216]
    def cell(c):
        r = []
        for k, p in enumerate(c.findall('w:p', N)):
            q = strip([x for x in W_.runs(p) if 't' in x])
            if q: r += ([T(' ')] if r else []) + q
        for x in r: x['t'] = x['t'].replace('\n', ' '); x['sh'] = False
        return r
    ind = 'SpaceAfter="2"'; opts = []
    for tr in W_.body.find('w:tbl', N).findall('w:tr', N):
        cs = tr.findall('w:tc', N); c = [cell(x) for x in cs]; t = [text(x).strip() for x in c]
        if title is None: title = t[0]; continue
        if t == ['Answer Key']: continue
        if len(cs) == 1 and cs[0].find('.//w:numPr', N) is not None:
            nq += 1; m.append(('q', D.para('Indent', [T('%d.\t' % nq)] + [dict(x, b=True) for x in c[0]], ind + ' KeepWithNext="1" KeepLinesTogether="true"', TABS)))
        elif len(cs) == 4 and re.match(r'^[AB]\.$', t[0]) and re.match(r'^[CD]\.$', t[2]):
            opts.append(c)
            if len(opts) == 2:
                wl = max(width(o[1]) for o in opts); wr = max(width(o[3]) for o in opts)
                if wl <= 198 - 36 - 12 and wr <= COL - 216: 
                    for o in opts: m.append(('o', D.para('Indent', [T('\t%s\t' % text(o[0]))] + o[1] + [T('\t%s\t' % text(o[2]))] + o[3], ind, TABS)))
                elif wl + wr <= COL - 36 - 18 - 18:  # both still fit on one line: shift the second column for this question
                    x = max(198, 36 + wl + 16) if wl > 150 else 198; x = min(x, COL - 18 - wr)
                    for o in opts: m.append(('o', D.para('Indent', [T('\t%s\t' % text(o[0]))] + o[1] + [T('\t%s\t' % text(o[2]))] + o[3], ind, [18, 36, round(x, 1), round(x + 18, 1)])))
                else:
                    for o in opts:
                        for a in (0, 2): m.append(('o', D.para('Indent', [T('\t%s\t' % text(o[a]))] + o[a + 1], ind + ' LeftIndent="36" FirstLineIndent="-36"', TABS)))
                for q in range(len(m) - 2, -1, -1):   # question and options stay on one page
                    if m[q][0] != 'o': break
                    if 'KeepWithNext' not in m[q][1][:300]: m[q] = ('o', m[q][1].replace('SpaceAfter="2"', 'SpaceAfter="2" KeepWithNext="1"', 1))
                opts = []
        elif all(re.match(r'^(\d+\.?|[A-D]|)$', x) for x in t): key += [x for x in t if x]
        else: m.append(('n', D.para('body left', c[0], 'LeftIndent="18" SpaceAfter="4"'))); log.append('NOTE ' + t[0])
    ks = {int(key[i].rstrip('.')): key[i + 1] for i in range(0, len(key), 2)}
    assert sorted(ks) == list(range(1, nq + 1)), 'answer key does not match the questions'
    one = lambda s, b: D.para('Table', [T(s, b)], 'Justification="CenterAlign"', last=True, size=10)
    rows = [[dict(col=0, cs=16, rs=1, fill=GREY, xml=one('Answer Key', True))]]
    for r in range((nq + 7) // 8):
        row = []
        for c in range(8):
            q = r * 8 + c + 1
            if q <= nq: row += [dict(col=2 * c, cs=1, rs=1, xml=one('%d.' % q, False)), dict(col=2 * c + 1, cs=1, rs=1, xml=one(ks[q], True))]
            else: row.append(dict(col=2 * c, cs=16 - 2 * c, rs=1, xml=one('', False), blank=1)); break
        rows.append(row)
    cr = lambda x: '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">%s</CharacterStyleRange>' % x
    ti = 'PREVIOUS YEARS \u2028MULTIPLE CHOICE QUESTIONS'
    main = D.para('Chapter no', [T('CHAPTER - %d' % no)]) + D.para('Chapter head', [T(ti)])
    main += ''.join(x for _, x in m) + D.para('Table', cr(D.table([COL / 16] * 16, rows, 0)), 'SpaceBefore="6"') + ORN(D, True)
    D.write(main, 'Previous Years Multiple Choice Questions', nq // 6 + 6, start)
    json.dump(dict(title='Previous Years Multiple Choice Questions', no=no, q=nq, key=ks, log=log, kinds=['no', 'title'] + [a for a, _ in m] + ['table', 'orn']), open(os.path.splitext(out)[0] + '.json', 'w'), ensure_ascii=False, indent=0)
    print(os.path.basename(out), 'questions', nq, 'key', len(ks), 'notes', len(log), 'title in Word:', title)
if __name__ == '__main__': build(sys.argv[1], sys.argv[2], int(sys.argv[3]))

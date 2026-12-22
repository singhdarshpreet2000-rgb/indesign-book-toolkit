#!/usr/bin/env python3
"""classify.py <raw.json> <decisions.json|-> <out_dir>
Turns parsed Word blocks into InDesign-ready blocks using the house rules of the book
(see reference/style-rules.md). Rules are deterministic; anything ambiguous is either
resolved by an entry in decisions.json (written by Claude/editor) or flagged for review.

Output: chapter.json (blocks for build_chapter.jsx) + review.md (paragraph -> style table + queries).
"""
import json, os, re, sys

CH_RE = re.compile(r'^\s*Chapter\s+(\d+)\s*$', re.I)
H1_RE = re.compile(r'^\s*(\d+)\.(\d+)\s+\S')
H2_RE = re.compile(r'^\s*(\d+)\.(\d+)\.(\d+)\s+\S')
FIG_RE = re.compile(r'^\s*Fig(?:ure)?\.?\s*(\d+)\.(\d+)\s*[:.]?\s*', re.I)
TAB_RE = re.compile(r'^\s*Table\s+(\d+(?:\.\d+)?)\s*[:.]?\s*', re.I)


def smart_quotes(s):
    s = re.sub(r'(^|[\s(\[\u2014\u2013-])"', '\\1\u201c', s)
    s = s.replace('"', '\u201d')
    s = re.sub(r"(^|[\s(\[\u2014\u2013-])'", '\\1\u2018', s)
    s = s.replace("'", '\u2019')
    return s


def clean_runs(runs):
    """Typographic cleanup that a typesetter always does: curly quotes, collapse double spaces,
    trim. Returns runs as [text, bold, italic, sup, sub]."""
    out = []
    for t, b, i, sup, sub in runs:
        t = smart_quotes(t.replace('\t', ' '))
        t = re.sub(r' {2,}', ' ', t)
        if out and out[-1][1:] == [b, i, sup, sub]:
            out[-1][0] += t
        else:
            out.append([t, b, i, sup, sub])
    if out:
        out[0][0] = out[0][0].lstrip()
        out[-1][0] = out[-1][0].rstrip()
    return [r for r in out if r[0]]


def strip_prefix(runs, n):
    """remove first n characters from runs"""
    out = []
    for r in runs:
        if n <= 0:
            out.append(r); continue
        if len(r[0]) <= n:
            n -= len(r[0]); continue
        out.append([r[0][n:]] + r[1:]); n = 0
    return out


def text(runs):
    return ''.join(r[0] for r in runs)


def split_runs(runs, sep_regex):
    """split a run list at regex matches in the concatenated text (separator removed)"""
    full = text(runs)
    cuts = [(m.start(), m.end()) for m in re.finditer(sep_regex, full)]
    pieces, start = [], 0
    for a, b in cuts + [(len(full), len(full))]:
        pieces.append((start, a)); start = b
    res = []
    for a, b in pieces:
        seg, pos = [], 0
        for r in runs:
            L = len(r[0]); s, e = max(a, pos), min(b, pos + L)
            if s < e:
                seg.append([r[0][s - pos:e - pos]] + r[1:])
            pos += L
        seg = clean_runs(seg)
        if seg:
            res.append(seg)
    return res


def bold_all(runs):
    return [[r[0], True] + r[2:] for r in runs]


def unbold(runs):
    return [[r[0], False] + r[2:] for r in runs]


def main(raw_path, dec_path, out_dir):
    raw = json.load(open(raw_path, encoding='utf8'))
    dec = json.load(open(dec_path, encoding='utf8')) if dec_path != '-' else {}
    D = {int(k): v for k, v in dec.get('blocks', {}).items()}
    out, review, queries = [], [], list(dec.get('queries', []))
    chap = None
    prev = None  # previous emitted kind for first-paragraph rule
    fig_pending = []
    table_title_from_cell = None

    def emit(b, src, why):
        nonlocal prev
        b['src'] = src
        out.append(b)
        review.append((src, b.get('style', b['kind']), why, (text(b['runs']) if 'runs' in b else b.get('caption', ''))[:80]))
        prev = b

    for blk in raw:
        i = blk['id']
        d = D.get(i, {})
        if d.get('action') == 'skip':
            continue
        if blk['kind'] == 'table':
            rows = blk['rows']
            title = None
            # house style: title row merged across the table -> caption above the table
            if rows and len(rows[0]['cells']) == 1 and rows[0]['cells'][0]['span'] > 1:
                title = clean_runs([r for p in rows[0]['cells'][0]['paras'] for r in p['runs']])
                rows = rows[1:]
            grid = []
            for r in rows:
                cells = []
                for c in r['cells']:
                    paras = [clean_runs(p['runs']) for p in c['paras']]
                    paras = [p for p in paras if p] or [[]]
                    cells.append({'span': c['span'], 'vmerge': c['vmerge'], 'paras': paras})
                grid.append(cells)
            hdr = d.get('header_rows', 1)
            if title:
                emit(caption_block('table', title, chap, d, queries, i), i, 'table title (merged first row) -> caption above table')
            emit({'kind': 'table', 'grid_pt': blk['grid_pt'], 'rows': grid, 'header_rows': hdr,
                  'font_size': d.get('font_size')}, i, f'table {len(grid)}x{len(blk["grid_pt"])}, header rows={hdr}')
            continue

        runs = clean_runs(blk['runs'])
        t = text(runs)
        if blk['images']:
            for im in blk['images']:
                emit({'kind': 'figure', 'file': im['file'], 'w_pt': im['w_pt'], 'h_pt': im['h_pt'],
                      'width': d.get('width')}, i, 'inline image -> centred figure paragraph')
            continue
        if not t:
            continue
        if 'style' in d:  # explicit decision
            b = {'kind': 'para', 'style': d['style'], 'runs': runs}
            if d.get('bold'): b['runs'] = bold_all(runs)
            if d.get('list'): b['list'] = d['list']
            emit(b, i, 'decision: ' + d.get('why', ''))
            continue
        if d.get('action') == 'split':
            parts = split_runs(blk['runs'], d['sep'])
            for k, pr in enumerate(parts):
                st = d['styles'][min(k, len(d['styles']) - 1)]
                b = {'kind': 'para', 'style': st, 'runs': pr}
                if st == 'Indent':
                    b['bullet'] = '\u2022'
                emit(b, i, f'decision: split part {k+1}/{len(parts)} ' + d.get('why', ''))
            continue

        m = CH_RE.match(t)
        if m:
            chap = int(m.group(1))
            emit({'kind': 'chapter_no', 'number': chap, 'runs': runs}, i, 'matches "Chapter N" -> keep existing chapter-number table')
            continue
        if prev and prev['kind'] == 'chapter_no':
            emit({'kind': 'chapter_head', 'style': 'Chapter head', 'runs': unbold(runs)}, i, 'line after chapter number')
            continue
        m = H2_RE.match(t)
        if m and len(t) < 120:
            emit({'kind': 'para', 'style': 'Subhead-2', 'runs': unbold(runs)}, i, 'pattern N.N.N heading')
            continue
        m = H1_RE.match(t)
        if m and len(t) < 120 and not t.rstrip().endswith('.'):
            b = {'kind': 'para', 'style': 'Subhead-1', 'runs': unbold(runs)}
            if prev and prev['kind'] == 'chapter_head':
                b['spaceBefore'] = 0
            emit(b, i, 'pattern N.N heading')
            continue
        if FIG_RE.match(t):
            emit(caption_block('figure', runs, chap, d, queries, i), i, 'starts with "Figure N.N" -> figure caption')
            continue
        if TAB_RE.match(t):
            emit(caption_block('table', runs, chap, d, queries, i), i, 'starts with "Table N" -> table caption above table')
            continue
        if blk['num']:
            fmt = dec.get('lists', {}).get(blk['num']['numId'], 'bullet')
            b = {'kind': 'para', 'style': 'Indent', 'runs': runs}
            if fmt == 'numbered':
                b['list'] = 'numbered'
            elif fmt.startswith('letter'):
                b['label'] = fmt  # filled below
            else:
                b['bullet'] = '\u2022'
            emit(b, i, f'Word list numId={blk["num"]["numId"]} -> {fmt}')
            continue
        # body text: first after heading/caption/figure/table -> Body left, else Body Text
        after_break = prev is None or prev.get('style') in ('Subhead-1', 'Subhead-2', 'Chapter head') or prev['kind'] in ('chapter_head',)
        emit({'kind': 'para', 'style': 'Body left' if after_break else 'Body Text', 'runs': runs}, i,
             'body paragraph' + (' (first after heading -> no indent)' if after_break else ''))

    # lettered lists: assign A., B., ...
    k = 0
    for b in out:
        if b.get('label'):
            b['label'] = chr(ord('A') + k) + '.'; k += 1
        else:
            if b['kind'] == 'para' and b.get('style') != 'Indent':
                k = 0
    # numbered lists: mark first item to restart
    last = None
    for b in out:
        if b.get('list') == 'numbered' and (last is None or last.get('list') != 'numbered'):
            b['restart'] = True
        last = b

    # content checks
    checks(out, chap, queries)
    os.makedirs(out_dir, exist_ok=True)
    json.dump({'chapter': chap, 'blocks': out}, open(os.path.join(out_dir, 'chapter.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, 'review.md'), 'w', encoding='utf8') as f:
        f.write(f'# Chapter {chap}: style mapping review\n\n| Word block | InDesign style | Reason | Text |\n|---|---|---|---|\n')
        for src, st, why, tx in review:
            f.write(f'| {src} | {st} | {why} | {tx.replace("|", "/")} |\n')
        f.write('\n## Queries / notes for editor and author\n\n')
        for q in queries:
            f.write(f'- {q}\n')
    print(f'{len(out)} blocks, {len(queries)} queries -> {out_dir}')


def caption_block(kind, runs, chap, d, queries, src):
    t = text(runs)
    if kind == 'figure':
        m = FIG_RE.match(t)
        num = f'{m.group(1)}.{m.group(2)}'
        body = strip_prefix(runs, m.end())
        label = f'Figure {num}'
    else:
        m = TAB_RE.match(t)
        num = m.group(1)
        if '.' not in num and chap:
            new = f'{chap}.{num}'
            queries.append(f'Word block {src}: "Table {num}" renumbered to "Table {new}" to match the book (Table 8.1, 6.1, ...).')
            num = new
        body = strip_prefix(runs, m.end())
        label = f'Table {num}'
    body = clean_runs(body)
    return {'kind': 'caption', 'of': kind, 'number': num, 'style': 'Table head',
            'runs': [[label + ' ', True, False, False, False]] + bold_all(body)}


def checks(out, chap, queries):
    figs = [b['number'] for b in out if b['kind'] == 'caption' and b['of'] == 'figure']
    tabs = [b['number'] for b in out if b['kind'] == 'caption' and b['of'] == 'table']
    for name, seq in (('Figure', figs), ('Table', tabs)):
        exp = [f'{chap}.{k+1}' for k in range(len(seq))]
        if seq != exp:
            queries.append(f'{name} numbering is {seq}, expected {exp}.')
    body = ' '.join(text(b['runs']) for b in out if 'runs' in b and b['kind'] == 'para')
    for n in figs:
        if not re.search(r'Fig(ure)?\.?\s*' + re.escape(n) + r'\b', body):
            queries.append(f'Figure {n} is not cited in the text.')
    for n in tabs:
        if not re.search(r'Table\s*' + re.escape(n) + r'\b', body):
            queries.append(f'Table {n} is not cited in the text.')


if __name__ == '__main__':
    main(*sys.argv[1:4])

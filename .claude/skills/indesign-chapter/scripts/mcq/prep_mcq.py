#!/usr/bin/env python3
"""prep_mcq.py <chNN.json> <out.jsxinc> <expected.txt>

Turns parse_mcq.py output into a flat op list for build_mcq.jsx (ASCII-escaped JS literal) and writes
the exact text InDesign must contain for the chapter (one paragraph per line, tables as cell lists),
used by verify_mcq.py.
"""
import json, sys

d = json.load(open(sys.argv[1], encoding='utf8'))
ops = []
expected = []
o = d['opener']

# opener ---------------------------------------------------------------
auth = []
star_idx = o['starAfterSup']
sup_count = -1
for t, b, sup in o['authors']:
    auth.append([t, 1 if sup else 0])
    if sup:
        sup_count += 1
        if star_idx is not None and sup_count == star_idx:
            auth.append(['*', 1])
if star_idx is not None and not any(s for _, _, s in o['authors']):
    auth.append(['*', 1])  # single author without affiliation number
ops.append({'op': 'opener', 'box': o['box'], 'title': o['title'], 'authors': auth,
            'affs': o['affiliations'], 'numbered': any(s for _, _, s in o['authors']),
            'corr': o['corresponding'], 'star': star_idx is not None})
expected.append('[box] ' + o['box'])
expected.append(o['title'])
expected.append(''.join(t for t, _ in auth))
aff_lines = []
for i, a in enumerate(o['affiliations']):
    aff_lines.append((f'{i+1}' if ops[0]['numbered'] else '') + a)
if o['corresponding']:
    aff_lines.append(('*' if ops[0]['star'] else '') + 'Corresponding author: ' + o['corresponding'])
expected.append('\n'.join(aff_lines))

# body -----------------------------------------------------------------
first_topic = True
for it in d['items']:
    t = it['type']
    if t == 'topic':
        ops.append({'op': 'topic', 't': it['text'], 'first': first_topic and not any(x['op'] == 'para' for x in ops)})
        expected.append('[box] ' + it['text'])
        first_topic = False
    elif t == 'q':
        n = it['n']
        item_run = 0
        for li, l in enumerate(it['lines']):
            k = l['k']
            bold = []
            if k == 'question':
                txt = f"{l['num']}\t{l['bold']}{l['text']}"
                bold = [[0, len(l['num']) + 1 + len(l['bold'])]] if l['bold'] else [[0, len(l['num'])]]
                g = ''
            elif k == 'line':
                txt = f"\t{l['bold']}{' ' if l['bold'] else ''}{l['text']}"
                bold = [[1, len(l['bold'])]] if l['bold'] else []
                g = ''
            elif k == 'option':
                txt = f"\t({l['letter']})\t{l['text']}"
                g = f'o{n}'
            elif k == 'item':
                prev = it['lines'][li - 1]['k'] if li else ''
                if prev != 'item':
                    item_run += 1
                txt = f"\t{l['num']}\t{l['text']}"
                g = f'i{n}_{item_run}'
            elif k == 'matchhead':
                txt = f"\t{l['left']}\t{l['right']}"
                g = f'm{n}'
            elif k == 'matchrow':
                txt = f"\t{l['l']}.\t{l['left']}\t{l['n']}.\t{l['right']}"
                g = f'm{n}'
            ops.append({'op': 'para', 't': txt, 'b': bold, 'k': k, 'g': g, 'ar': 1 if it['ar'] else 0, 'q': n})
            expected.append(txt)
    elif t == 'keyhead':
        ops.append({'op': 'keyhead'})
        expected.append('[box] ANSWER KEY / उत्तर कुंजी')
    elif t == 'keytable':
        ops.append({'op': 'keytable', 'rows': it['rows']})
        expected.append('[table] ' + ' | '.join(c for r in it['rows'] for c in r))
    elif t == 'star':
        ops.append({'op': 'star', 'label': it['label'], 'nums': it['nums']})
        expected.append('★ ' + it['label'] + ' ' + it['nums'])

with open(sys.argv[2], 'w', encoding='ascii') as f:
    f.write('var DATA=' + json.dumps({'chapter': d['chapter'], 'ops': ops}, ensure_ascii=True) + ';\n')
with open(sys.argv[3], 'w', encoding='utf8') as f:
    f.write('\n'.join(e.replace('\n', '\\n') for e in expected) + '\n')
print(f"Ch{d['chapter']}: {len(ops)} ops, {sum(1 for x in ops if x['op']=='para')} paragraphs")

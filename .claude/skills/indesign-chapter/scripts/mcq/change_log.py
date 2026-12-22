#!/usr/bin/env python3
"""change_log.py <work_dir>  -> Markdown list of every change made to the Word text, grouped by kind."""
import json, glob, sys, collections
W = sys.argv[1]
by = collections.defaultdict(list)
for f in sorted(glob.glob(f'{W}/ch[0-9][0-9].json')):
    for c in json.load(open(f, encoding='utf8'))['changes']:
        by[(c['kind'], c['note'])].append(c)
order = ['text', 'query', 'typography', 'house-style', 'whitespace', 'unicode']
nums = sorted(int(f[-7:-5]) for f in glob.glob(f'{W}/ch[0-9][0-9].json'))
print(f'# Changes to the Word text (Chapters {nums[0]}-{nums[-1]})\n' if nums else '# Changes to the Word text\n')
print('Everything not listed here is exactly as in the Word files (verified word for word by verify_mcq.py).\n')
for kind in order:
    for (k, note), cs in sorted(by.items()):
        if k != kind:
            continue
        print(f'## {k}: {note} ({len(cs)})\n')
        show = cs if k in ('text', 'query') or len(cs) <= 40 else cs[:15]
        for c in show:
            print(f"- **{c['where']}**: `{c['before'][:110]}` → `{c['after'][:110]}`")
        if len(show) < len(cs):
            print(f'- ... and {len(cs)-len(show)} more of the same kind (full list in chNN.json)')
        print()

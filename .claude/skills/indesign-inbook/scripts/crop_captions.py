#!/usr/bin/env python3
"""crop_captions.py <config.json> <figDir>   (figDir holds list.tsv from extract_figs.jsx + the images)
Finds the caption band baked into the TOP of each image (patterns.ocrCaption, e.g. "FIGURE\\s*{NUM}", plus its centred
description lines), outer border and white margins; writes crops.json (fractions) and preview/<key>.png.
OCR is only a first pass (about 60 % right on the books so far): always have the previews reviewed and put corrections in
overrides.json {"fig15_3": {"top": 0.07}}. Needs the tesseract CLI and Pillow. Python 3.8 compatible."""
import json, os, re, subprocess, sys
from PIL import Image

INK = 200      # pixel < INK = ink
PAD = 10       # px kept around the ink


def ocr_lines(path):
    r = subprocess.run(['tesseract', path, '-', '--psm', '3', 'tsv'], capture_output=True, text=True)
    lines = {}
    for row in r.stdout.splitlines()[1:]:
        f = row.split('\t')
        if len(f) < 12 or not f[11].strip():
            continue
        k = (f[2], f[3], f[4])
        x, y, w, h = int(f[6]), int(f[7]), int(f[8]), int(f[9])
        L = lines.setdefault(k, {'x0': x, 'y0': y, 'x1': x + w, 'y1': y + h, 'words': []})
        L['x0'] = min(L['x0'], x); L['y0'] = min(L['y0'], y); L['x1'] = max(L['x1'], x + w); L['y1'] = max(L['y1'], y + h)
        L['words'].append(f[11])
    out = [dict(v, text=' '.join(v['words'])) for v in lines.values()]
    return sorted(out, key=lambda l: l['y0'])


def row_ink(px, W, y, x0=0, x1=None):
    x1 = W if x1 is None else x1
    return sum(1 for x in range(x0, x1) if px[x, y] < INK)


def analyse(path, num, pattern):
    im = Image.open(path).convert('L')
    W, H = im.size
    small = im  # full res is small enough (~1-1.5 Mpx)
    px = small.load()
    lines = ocr_lines(path)
    fig = None
    for l in lines:
        if re.search(pattern.replace('{NUM}', re.escape(num)), l['text'], re.I) and l['y0'] < H * 0.3:
            fig = l
            break
    note = []
    if not fig:
        note.append('NO CAPTION FOUND - margins trimmed only, needs visual check')
        cap = []
        cut = 0
    else:
        cap = [fig]
    lh = (fig['y1'] - fig['y0']) if fig else 0
    for l in (lines if fig else []):
        if l['y0'] <= cap[-1]['y0']:
            continue
        gap = l['y0'] - cap[-1]['y1']
        h = l['y1'] - l['y0']
        cx = (l['x0'] + l['x1']) / 2.0
        centred = abs(cx - W / 2.0) < W * 0.08 or (l['x1'] - l['x0']) > W * 0.8
        if gap < max(40, lh * 1.2) and 10 < h < lh * 1.3 and re.search(r'[A-Za-z]{3}', l['text']) and centred and len(cap) < 4:
            cap.append(l)
            if l['text'].rstrip().endswith('.'):
                break
        elif l['y0'] > cap[-1]['y1'] + 5:
            break
    if cap:
        cut = max(l['y1'] for l in cap)
        note.append('caption: ' + ' / '.join(l['text'] for l in cap))
    # rows profile below the cut
    prof = [row_ink(px, W, y) for y in range(H)]
    y = cut
    # skip whitespace and thin full-width rules directly under the caption
    while y < H:
        if prof[y] == 0:
            y += 1; continue
        # thin rule? (wide ink, few rows, followed by white)
        if prof[y] > W * 0.6:
            t = y
            while t < H and prof[t] > W * 0.6 and t - y < 10:
                t += 1
            if t - y < 10 and t < H and prof[t] < W * 0.05:
                note.append('rule under caption at y=%d' % y); y = t; continue
        break
    top = y
    # outer border detection: columns near the edges dark over most of the remaining height
    def col_dark(x):
        return sum(1 for yy in range(top, H, 3) if px[x, yy] < INK) / max(1, len(range(top, H, 3)))
    left_b = next((x for x in range(0, min(40, W)) if col_dark(x) > 0.85), None)
    right_b = next((x for x in range(W - 1, max(W - 41, 0), -1) if col_dark(x) > 0.85), None)
    x0, x1 = 0, W
    if left_b is not None and right_b is not None:
        # move inside the border lines
        x0 = left_b
        while x0 < W // 4 and col_dark(x0) > 0.5:
            x0 += 1
        x1 = right_b
        while x1 > W * 3 // 4 and col_dark(x1) > 0.5:
            x1 -= 1
        note.append('outer border cropped (x %d..%d)' % (x0, x1))
    # bottom border row
    y1 = H - 1
    for yy in range(H - 1, max(H - 40, top), -1):
        if row_ink(px, W, yy, x0, x1) > (x1 - x0) * 0.85:
            y1 = yy - 1
            while y1 > top and row_ink(px, W, y1, x0, x1) > (x1 - x0) * 0.5:
                y1 -= 1
            note.append('bottom border cropped')
            break
    # ink bounding box inside [x0,x1) x [top,y1]
    bx0, bx1, by0, by1 = x1, x0, y1, top
    for yy in range(top, y1 + 1, 2):
        for xx in range(x0, x1, 2):
            if px[xx, yy] < INK:
                if xx < bx0: bx0 = xx
                if xx > bx1: bx1 = xx
                if yy < by0: by0 = yy
                if yy > by1: by1 = yy
    if bx1 <= bx0 or by1 <= by0:
        note.append('NO INK FOUND (blank image?)')
        bx0, bx1, by0, by1 = 0, W - 1, 0, H - 1
    bx0 = max(x0, bx0 - PAD); bx1 = min(x1, bx1 + PAD); by0 = max(top, by0 - PAD); by1 = min(y1, by1 + PAD)
    # text size of the figure body (median OCR line height below the cut) for legibility decisions
    hs = sorted(l['y1'] - l['y0'] for l in lines if l['y0'] > top and 8 < l['y1'] - l['y0'] < 80)
    med = hs[len(hs) // 2] if hs else 0
    box = {'W': W, 'H': H, 'top': by0 / H, 'left': bx0 / W, 'bottom': (by1 + 1) / H, 'right': (bx1 + 1) / W,
           'px_w': bx1 - bx0 + 1, 'px_h': by1 - by0 + 1, 'text_px': med, 'n_text_lines': len(hs)}
    return box, note


def main():
    cfg = json.load(open(sys.argv[1], encoding='utf-8'))
    figdir = sys.argv[2]
    prev = os.path.join(figdir, 'preview')
    os.makedirs(prev, exist_ok=True)
    res = {}
    for row in open(os.path.join(figdir, 'list.tsv'), encoding='utf-8'):
        f = row.rstrip('\n').split('\t')
        if len(f) < 3 or not f[0].startswith('fig'):
            continue
        key, img = f[0], f[2]
        path = os.path.join(figdir, img)
        if not os.path.isfile(path):
            print(key, img, 'IMAGE FILE MISSING')
            continue
        box, note = analyse(path, key[3:].replace('_', '.'), cfg['patterns']['ocrCaption'])
        res[key] = {'image': img, 'box': box, 'notes': note}
        print(key, ' | '.join(note))
        try:
            im = Image.open(path)
            W, H = im.size
            c = im.crop((int(box['left'] * W), int(box['top'] * H), int(box['right'] * W), int(box['bottom'] * H)))
            c.thumbnail((500, 500))
            c.save(os.path.join(prev, key + '.png'))
        except Exception as ex:
            print('  preview failed', key, ex)
    json.dump(res, open(os.path.join(figdir, 'crops.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()

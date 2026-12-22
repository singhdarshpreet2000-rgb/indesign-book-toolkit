#!/usr/bin/env python3
"""contact_sheet.py <out.png> <cols> page1.png page2.png ...  -> grid of pages with labels"""
import sys
from PIL import Image, ImageDraw
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = [Image.open(f).convert('RGB') for f in files]
w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (w + 10) + 10, rows * (h + 30) + 10), 'gray')
d = ImageDraw.Draw(sheet)
for k, (im, f) in enumerate(zip(ims, files)):
    x, y = 10 + (k % cols) * (w + 10), 10 + (k // cols) * (h + 30)
    sheet.paste(im, (x, y + 20)); d.text((x, y + 4), __import__('os').path.basename(f), fill='white')
sheet.save(out)
print(sheet.size)

#!/usr/bin/env python3
"""frontsheets.py (2026-11-29) -- blind sheets of the front matter (PDF 3 title, 5 second title, 6 verso, 7-8 Forord
III-IV, 9-10 Indholdsoversyn V-VI) for one whole reading at the image; the ink's bounding box of each page, cut into
strips of at most ~1450 px at 1560 px wide.  -> .render/aall-f-NN.png, .parts/sheets/f-key.tsv"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm
W = 1560; OUT = os.path.join(pm.BOOK, '.render'); KEYD = os.path.join(pm.PARTS, 'sheets')
try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
except Exception: FONT = ImageFont.load_default()
LAB = {3: 'title page', 5: 'second title page', 6: 'verso', 7: 'Forord (p. III)', 8: 'Forord (p. IV)', 9: 'Indholdsoversyn (p. V)', 10: 'Indholdsoversyn (p. VI)'}
key = []; k = 0
for n in sorted(LAB):
    im = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('RGB'); a = np.asarray(im.convert('L')) < 140
    a[:, :60] = False; a[:, -60:] = False; a[:60] = False; a[-60:] = False      # the scan's edges
    rows = np.where(a.sum(1) > 4)[0]; cols = np.where(a.sum(0) > 4)[0]
    y0, y1, x0, x1 = rows.min() - 30, rows.max() + 30, max(0, cols.min() - 40), min(im.width, cols.max() + 40)
    s = W / (x1 - x0); step = int(1450 / s); parts = []
    y = y0
    while y < y1:
        yb = min(y1, y + step)
        if yb < y1:                                       # cut at the whitest row near the end
            seg = a[yb - 120:yb, x0:x1].sum(1); yb = yb - 120 + int(np.argmin(seg))
        parts.append((y, yb)); y = yb
    for j, (ya, yb) in enumerate(parts):
        k += 1; sid = 'f-%02d' % k
        c = im.crop((x0, ya, x1, yb)).resize((W, int((yb - ya) * s)), Image.LANCZOS)
        hd = Image.new('RGB', (W, 32), (235, 235, 235))
        ImageDraw.Draw(hd).text((6, 4), '%s   %s%s' % (sid, LAB[n], ('   part %d of %d' % (j + 1, len(parts))) if len(parts) > 1 else ''), fill='black', font=FONT)
        o = Image.new('RGB', (W, c.height + 32), 'white'); o.paste(hd, (0, 0)); o.paste(c, (0, 32))
        o.save(os.path.join(OUT, 'aall-%s.png' % sid)); key.append('%s\t%d\t%s\t%d\t%d' % (sid, n, LAB[n], j + 1, len(parts)))
open(os.path.join(KEYD, 'f-key.tsv'), 'w').write('sid\tpdf\twhat\tpart\tparts\n' + '\n'.join(key) + '\n')
print('%d strips' % k)

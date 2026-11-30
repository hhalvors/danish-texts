#!/usr/bin/env python3
"""regocr.py (2026-11-29) -- a column-wise tesseract witness for the Register (PDF 374-388).  The page-wide tesseract
text (.parts/ocr) runs the two columns together on one line; here each column is cut at the gutter (the whitest
vertical band near the middle, found by ink) and read alone (tessdata_fast nor+dan, --psm 4).
Resumable; SECONDS caps one run (the Cowork shell allows 180 s).  -> .parts/register/ts/NNNN-{L,R}.txt
    python3 ebook-method/filosofien-i-norden/regocr.py [SECONDS]"""
import os, sys, time, subprocess, tempfile, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm
OUT = os.path.join(pm.PARTS, 'register', 'ts'); TD = os.environ.get('TESSDATA', os.path.join(os.path.dirname(pm.IMG), 'tdfast'))
os.makedirs(OUT, exist_ok=True); t0 = time.time(); lim = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9
for n in range(374, 389):                     # PDF 389-390 are blank
    if all(os.path.exists(os.path.join(OUT, '%04d-%s.tsv' % (n, s))) and open(os.path.join(OUT, '%04d-%s.tsv' % (n, s))).read().count('\t') > 50 for s in 'LR'): continue
    if time.time() - t0 > lim: print('stopped at', n); break
    im = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('L'); a = np.asarray(im) < 140
    a[:, :60] = a[:, -60:] = False; a[:60] = a[-60:] = False
    rows = np.where(a.sum(1) > 4)[0]; cols = np.where(a.sum(0) > 4)[0]
    y0, y1, x0, x1 = rows.min(), rows.max(), cols.min(), cols.max()
    head = y0 + 120                                           # below the running head and its rule (found by ink)
    r = a[y0:y0 + 400, x0:x1].sum(1); gaps = np.where(r[100:] == 0)[0]
    if len(gaps): head = y0 + 100 + gaps[0]
    prof = a[head:y1, x0:x1].sum(0); w = x1 - x0; mid = slice(int(w * .4), int(w * .6))
    g = int(np.argmin(np.convolve(prof[mid], np.ones(25), 'same'))) + int(w * .4) + x0
    for s, box in (('L', (x0 - 20, head, g, y1 + 20)), ('R', (g, head, x1 + 20, y1 + 20))):
        f = os.path.join(tempfile.gettempdir(), 'regocr-col.png'); im.crop(box).save(f)   # one scratch file, overwritten
        tf = os.path.join(OUT, '%04d-%s.txt' % (n, s))
        if not os.path.exists(tf):
            txt = subprocess.run(['tesseract', f, '-', '--tessdata-dir', TD, '-l', 'nor+dan', '--psm', '4'], capture_output=True, text=True).stdout
            open(tf, 'w').write(txt)
        tsv = subprocess.run(['tesseract', f, 'stdout', '--tessdata-dir', TD, '-l', 'nor+dan', '--psm', '4', '-c', 'tessedit_create_tsv=1'], capture_output=True, text=True).stdout
        open(os.path.join(OUT, '%04d-%s.tsv' % (n, s)), 'w').write('#box\t%d\t%d\t%d\t%d\n' % box + tsv)   # word boxes, for crops
    print(n, 'gutter at', g, 'of', x0, x1, flush=True)

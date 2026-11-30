#!/usr/bin/env python3
"""frontspots.py (2026-11-29) -- the spot sheet that goes with the Forord strips (frontsheets.py f-08..f-10) to one blind
reader: the series line of both title pages, both title pages whole at small scale, the top of PDF 326 (TOC: chapter 12
begins on p. 316; no witness shows a head), and two controls (body lines all three engines read alike).
-> .render/aall-f-spots.png, .parts/sheets/f-spots-key.tsv"""
import os, sys, re, random, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, draft
W = 1560; OUT = os.path.join(pm.BOOK, '.render'); KEYD = os.path.join(pm.PARTS, 'sheets')
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
def img(n): return Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('RGB')
def raw_lines(n):                                    # every ALTO line, running heads included
    import xml.etree.ElementTree as ET
    r = ET.parse(os.path.join(pm.PARTS, 'alto', '%04d.xml' % n)).getroot(); out = []
    for ln in r.iter():
        if draft.tg(ln) != 'TextLine': continue
        ws = [e for e in ln if draft.tg(e) == 'String' and (e.get('CONTENT') or '').strip()]
        if not ws: continue
        x, y, w, h = [float(ln.get(a)) * draft.K for a in ('HPOS', 'VPOS', 'WIDTH', 'HEIGHT')]
        out.append(dict(x0=x, y0=y, x1=x + w, y1=y + h, text=' '.join(e.get('CONTENT') for e in ws)))
    return out
def inkbox(im):
    a = np.asarray(im.convert('L')) < 140; a[:, :60] = a[:, -60:] = False; a[:60] = a[-60:] = False
    r = np.where(a.sum(1) > 4)[0]; c = np.where(a.sum(0) > 4)[0]
    return max(0, c.min() - 30), max(0, r.min() - 30), min(im.width, c.max() + 30), min(im.height, r.max() + 30)
items = []
for n in (3, 5):                                     # the series line
    L = [l for l in raw_lines(n) if re.search(r'(?i)skrif|skhif|klasse|1918', l['text'])]
    if not L: sys.exit('no series line on PDF %d' % n)
    l = L[0]; im = img(n); items.append(('series', n, 'one line', im.crop((int(l['x0']) - 40, int(l['y0']) - 25, int(l['x1']) + 40, int(l['y1']) + 25))))
pair = [img(n).crop(inkbox(img(n))) for n in (3, 5)]       # both title pages, side by side
h = 1100; pair = [p.resize((int(p.width * h / p.height), h), Image.LANCZOS) for p in pair]
both = Image.new('RGB', (pair[0].width + pair[1].width + 60, h), 'white'); both.paste(pair[0], (0, 0)); both.paste(pair[1], (pair[0].width + 60, 0))
items.append(('pair', 3, 'two whole pages, LEFT and RIGHT', both))
L = raw_lines(326); im = img(326)                         # PDF 326: the head of the page down to its 12th line
items.append(('top326', 326, 'the top of a page', im.crop((int(min(l['x0'] for l in L[:12])) - 40, int(L[0]['y0']) - 30, int(max(l['x1'] for l in L[:12])) + 40, int(L[11]['y1']) + 30))))
T = draft.tsv(os.path.join(draft.V, 'tokens4.tsv')); rng = random.Random(1129); byline = {}
for t in T:
    if t['zone'] == 'body': byline.setdefault((int(t['pdf']), t['line']), []).append(t)
keys = sorted(k for k in byline if 30 < k[0] < 360); rng.shuffle(keys); ctl = []
for k in keys:
    ts = byline[k]; txt = ' '.join(t['txt4'] for t in ts)
    if all(t['cls4'] == 'agree' for t in ts) and 45 < len(txt) < 75 and re.fullmatch(r"[A-Za-zÆØÅæøå ,.;]+", txt):
        NBL = draft.nb_lines(k[0]); m = [l for l in NBL if draft.nz(l['text']) == draft.nz(txt)]
        if len(m) == 1:
            l = m[0]; ctl.append(('control', k[0], 'one line', img(k[0]).crop((int(l['x0']) - 40, int(l['y0']) - 20, int(l['x1']) + 40, int(l['y1']) + 20)), txt))
    if len(ctl) == 2: break
order = [items[0], ctl[0], items[1], items[2], ctl[1], items[3]]
parts = []; key = []
for j, it in enumerate(order, 1):
    c = it[3]; s = min(1.0, (W - 20) / c.width); c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    hd = Image.new('RGB', (W, 30), (235, 235, 235)); ImageDraw.Draw(hd).text((6, 3), 'S%d   %s' % (j, it[2]), fill='black', font=FONT)
    parts += [hd, c]; key.append('S%d\t%s\t%d\t%s' % (j, it[0], it[1], it[4] if len(it) > 4 else ''))
sheets = [[]]; hh = 0                                  # two-part blocks (label, crop), packed <= 1500 px a sheet
for k in range(0, len(parts), 2):
    b = parts[k].height + parts[k + 1].height + 24
    if sheets[-1] and hh + b > 1500: sheets.append([]); hh = 0
    sheets[-1] += parts[k:k + 2]; hh += b
for j, sh in enumerate(sheets, 1):
    H = sum(p.height for p in sh) + 12 * len(sh); o = Image.new('RGB', (W, H), 'white'); y = 0
    for p in sh: o.paste(p, (0, y)); y += p.height + 12
    o.save(os.path.join(OUT, 'aall-f-spots%d.png' % j))
open(os.path.join(KEYD, 'f-spots-key.tsv'), 'w').write('item\tkind\tpdf\tknown\n' + '\n'.join(key) + '\n')
print('%d spot sheets (%s px high), %d items' % (len(sheets), ', '.join(str(sum(p.height for p in sh) + 12 * len(sh)) for sh in sheets), len(order)))

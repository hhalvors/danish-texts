#!/usr/bin/env python3
"""structsheets.py (2026-11-29) -- BLIND structure-check sheets for Aall, Filosofien i Norden, from draft.py's log:
every head and verse group, the paragraph starts NB's indent and Runeberg's gaps disagree on (par?), the petit runs,
and line crops for what a word read must settle: lines Runeberg had but the vote dropped (lost-line), reads that fit
nothing (dec-miss), accepted words a read contradicted (nbr-diff), OPEN body tokens, suspects, Greek.
    python3 ebook-method/filosofien-i-norden/structsheets.py [--tag t]
-> .render/aall-<tag>-NN.png and .parts/sheets/<tag>-key.tsv (sid, sheet, pdf, page, kind, ids, question)
Each crop: the line(s) concerned boxed in red with a line of context above and below, 1560 px wide (~310 dpi), and a
label that asks one question (see STRUCT-READER-BRIEF.md)."""
import os, sys, re, collections as C
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, draft
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
TAG = opt('--tag', 't'); W, MAXH = 1560, 1560
OUT = os.path.join(pm.BOOK, '.render'); KEYD = os.path.join(pm.PARTS, 'sheets')
try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
except Exception: FONT = ImageFont.load_default()
pages, _ = draft.build(); draft.body(pages); LOG = draft.LOG
IMS = {}
def image(n):
    if n not in IMS: IMS.clear(); IMS[n] = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('RGB')
    return IMS[n]
GEO = {}
def geo(n):
    if n not in GEO:
        NBL = draft.nb_lines(n); xs = [l for l in NBL if l['x1'] - l['x0'] > 400]
        GEO[n] = (NBL, min(l['x0'] for l in xs) - 40, max(l['x1'] for l in xs) + 40)
    return GEO[n]
def line_of(n, tid):
    P = pages[n]
    for i, l in enumerate(P['L']):
        if any(t['id'] == tid for t in l['toks']): return i, l
    return None, None
Q = {'head': 'HEAD: write the boxed line(s); ANSWER: how it is set (centred? bold? sans-serif? larger?)',
     'par': 'PARAGRAPH? ANSWER indented (a new paragraph) or flush; TEXT: the first three words',
     'petit': 'SMALL TYPE? ANSWER small or normal (against the text above); TEXT: the first three words',
     'line': 'write the WHOLE boxed line'}
items = []
def add(kind, n, i0, i1, ids, why):
    """RB lines i0..i1 of page n, boxed; NB geometry, or the paper between the mapped neighbours for an unmapped line"""
    P = pages[n]; NBL, X0, X1 = geo(n); L = P['L']
    ys = []
    for l in L[i0:i1 + 1]:
        if l['nb'] is not None: ys.append((NBL[l['nb']]['y0'], NBL[l['nb']]['y1']))
    if not ys:                                         # an unmapped line: between the mapped lines around it
        up = [NBL[l['nb']]['y1'] for l in L[:i0] if l['nb'] is not None]; dn = [NBL[l['nb']]['y0'] for l in L[i1 + 1:] if l['nb'] is not None]
        a = up[-1] + 4 if up else (dn[0] - 130 if dn else 300); b = dn[0] - 4 if dn else a + 130
        if b - a > 400: b = a + 130 if up else b; a = b - 130 if not up else a
        if b <= a + 40: b = a + 130
        ys = [(a, b)]
    y0, y1 = min(y[0] for y in ys), max(y[1] for y in ys)
    items.append(dict(kind=kind, n=n, box=(y0 - 6, y1 + 6), y0=y0 - 75, y1=y1 + 75, x0=X0, x1=X1, ids=ids, why=why))
seen = set()
for kind_, pdf, page, tid, what in LOG:
    n = int(pdf)
    if n not in pages: continue
    if kind_ in ('head', 'verse'):
        i, l = line_of(n, tid)
        if i is None or (n, i) in seen: continue
        j = i
        while j + 1 < len(pages[n]['L']) and pages[n]['L'][j + 1].get('head'): j += 1
        for k in range(i, j + 1): seen.add((n, k))
        add('head', n, i, j, tid, kind_ + ': ' + what[:80])
    elif kind_ == 'par?':
        i, l = line_of(n, tid)
        if i is not None and (n, i, 'p') not in seen: seen.add((n, i, 'p')); add('par', n, i, i, tid, what[:80])
    elif kind_ == 'petit':
        i, l = line_of(n, tid)
        if i is not None: add('petit', n, i, i, tid, what[:80])
    elif kind_ in ('lost-line', 'dec-miss', 'nbr-diff', 'open', 'suspect', 'suspect-ä', 'join?', 'residue'):
        if kind_ == 'open' and any(x[3] == tid for x in LOG if x[0] == 'note-open'): continue
        t0 = tid.split(',')[0]; i, l = line_of(n, t0)
        if i is None or l['zone'] != 'body' or (n, i, 'l') in seen: continue
        seen.add((n, i, 'l')); add('line', n, i, i, tid, kind_ + ': ' + what[:80])
for n in (44,):                                        # the Greek on p. 34
    for t0 in ('0044-277',):
        i, l = line_of(n, t0)
        if i is not None and (n, i, 'l') not in seen: seen.add((n, i, 'l')); add('line', n, i, i, t0, 'greek')
import random                                      # CONTROLS: lines where NB's indent and RB's gap agree (3 new
rng = random.Random(1129); ctl = []                # paragraphs, 3 not): their answer is known
for n in rng.sample(sorted(pages), 80):
    L = pages[n]['L']
    for i in range(1, len(L) - 1):
        l = L[i]
        if l['zone'] != 'body' or l.get('head') or l['nb'] is None or L[i - 1]['zone'] != 'body' or l.get('petit'): continue
        gap = l['rb'] - L[i - 1]['rb']; ind = l.get('ind') or 0
        if l.get('par') and gap >= 3 and 90 < ind < 140 and sum(c[1] for c in ctl) < 3: ctl.append((n, 1, i)); break
        if not l.get('par') and gap == 2 and abs(ind) < 15 and sum(1 - c[1] for c in ctl) < 3 and i % 7 == 3: ctl.append((n, 0, i)); break
    if len(ctl) >= 6: break
for n, yes, i in ctl: add('par', n, i, i, L_id := pages[n]['L'][i]['toks'][0]['id'], 'control ' + ('indented' if yes else 'flush'))
def strip(it, lab):
    im = image(it['n']); c = im.crop((int(it['x0']), int(max(0, it['y0'])), int(it['x1']), int(min(im.height, it['y1']))))
    s = W / c.width; c = c.resize((W, int(c.height * s)), Image.LANCZOS); d = ImageDraw.Draw(c)
    d.rectangle((3, (it['box'][0] - it['y0']) * s, W - 3, (it['box'][1] - it['y0']) * s), outline=(220, 0, 0), width=3)
    hd = Image.new('RGB', (W, 32), (235, 235, 235)); ImageDraw.Draw(hd).text((6, 4), lab, fill='black', font=FONT)
    o = Image.new('RGB', (W, c.height + 32), 'white'); o.paste(hd, (0, 0)); o.paste(c, (0, 32)); return o
items.sort(key=lambda it: (it['kind'], it['n']))
sheets = []; cur = []; h = 0
for it in items:
    hh = (it['y1'] - it['y0']) * W / (it['x1'] - it['x0']) + 42
    if cur and (h + hh > MAXH or cur[-1]['kind'] != it['kind']): sheets.append(cur); cur = []; h = 0
    cur.append(it); h += hh
if cur: sheets.append(cur)
key = []
for k, sh in enumerate(sheets):
    name = '%s-%02d' % (TAG, k + 1); ims = []
    for j, it in enumerate(sh):
        sid = '%s-%02d' % (name, j + 1)
        ims.append(strip(it, '%s   p. %d   %s' % (sid, it['n'] - 10, Q[it['kind']])))
        key.append('\t'.join([sid, 'aall-%s.png' % name, str(it['n']), str(it['n'] - 10), it['kind'], it['ids'], it['why'].replace('\t', ' ')]))
    H = sum(x.height + 10 for x in ims); S = Image.new('RGB', (W, H), (160, 160, 160)); y = 0
    for x in ims: S.paste(x, (0, y)); y += x.height + 10
    S.save(os.path.join(OUT, 'aall-%s.png' % name))
open(os.path.join(KEYD, '%s-key.tsv' % TAG), 'w', encoding='utf-8').write('sid\tsheet\tpdf\tpage\tkind\tids\twhy\n' + '\n'.join(key) + '\n')
print('%d crops (%s) on %d sheets (%s-NN)' % (len(items), ', '.join('%s %d' % kv for kv in C.Counter(it['kind'] for it in items).most_common()), len(sheets), TAG))

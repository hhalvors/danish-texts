#!/usr/bin/env python3
"""notesheets.py (2026-11-29) -- BLIND sheets for reading every footnote of Aall, Filosofien i Norden WHOLE at the image
(CLAUDE.md: both OCRs share the small type's faults), and for finding the note marks draft.py could not place.

    python3 ebook-method/filosofien-i-norden/notesheets.py [--tag n] [--seed 1129] [--marks]
-> .render/aall-<tag>-NN.png (sheets, ~1560 px square at most: the image reader's limit) and
   .parts/sheets/<tag>-key.tsv: sid, sheet, pdf, page, kind, extra   (NEVER shown to a reader)
Kinds:
  notes    the page's note block (draft.py's note zone, NB line geometry), from just above its first line to below its
           last; a block taller than one strip is cut at a line boundary into parts (the next part opens with 'cont')
  mark     the BODY text of a page where draft.py found no mark for a note (MARK NOT FOUND) or guessed one
           (mark-guess), in strips of <= ~14 lines: the reader lists every raised note numeral and the word before it
  control  one body line whose words all three engines read alike (extra = its known text): two per reader batch
Scale: the text block is set to 1560 px wide (400 dpi scan, ~2000 px text: x0.78, about 310 dpi for the small type).
Batches: --per 8 sheets a reader (the measured cost is per sheet); the key records the batch in the sid's prefix."""
import os, sys, re, random, collections as C
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, draft
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
TAG = opt('--tag', 'n'); SEED = int(opt('--seed', 1129)); PER = int(opt('--per', 8))
OUT = os.path.join(pm.BOOK, '.render'); KEYD = os.path.join(pm.PARTS, 'sheets'); os.makedirs(OUT, exist_ok=True)
W, MAXH = 1560, 1560
try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
except Exception: FONT = ImageFont.load_default()
if '--second' in sys.argv: draft.USE_NDEC = False          # second reads are cropped against the unread draft
pages, _ = draft.build()
draft.body(pages)                     # the mark-missing / mark-guess entries come from body()
LOG = draft.LOG
IMS = {}
def image(n):
    if n not in IMS: IMS.clear(); IMS[n] = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('RGB')
    return IMS[n]
def strip(n, y0, y1, x0, x1, lab):
    im = image(n); c = im.crop((max(0, int(x0)), max(0, int(y0)), min(im.width, int(x1)), min(im.height, int(y1))))
    s = W / c.width; c = c.resize((W, max(1, int(c.height * s))), Image.LANCZOS)
    hd = Image.new('RGB', (W, 34), (235, 235, 235)); ImageDraw.Draw(hd).text((8, 4), lab, fill='black', font=FONT)
    o = Image.new('RGB', (W, c.height + 34), 'white'); o.paste(hd, (0, 0)); o.paste(c, (0, 34)); return o
def lines_of(n):
    NBL = draft.nb_lines(n); P = pages[n]
    xs = [l for l in NBL if l['x1'] - l['x0'] > 400]
    X0 = min(l['x0'] for l in xs) - 30; X1 = max(l['x1'] for l in xs) + 30
    return NBL, P, X0, X1
items = []
if '--second' in sys.argv:
    # ---- SECOND reads: each disputed spot of notes-second.tsv as its printed line, boxed, to be transcribed whole ----
    import csv as _csv
    rows = list(_csv.DictReader(open(os.path.join(KEYD, 'notes-second.tsv'), encoding='utf-8'), delimiter='\t', quoting=_csv.QUOTE_NONE))
    seen = set(); seq = []
    for r in rows:
        n = int(r['pdf']); P = pages[n]; NBL, _, X0, X1 = lines_of(n)
        tid = r['ids'].replace('after:', '').split(',')[0]
        line = next((l for l in P['L'] if any(t['id'] == tid for t in l['toks'])), None)
        if line is None:
            line = next((l for l in P['L'] if l['zone'] == 'note'), None)
        i = line['nb'] if line and line['nb'] is not None else None
        if i is None:                         # no NB line: the nearest mapped note line below it
            k = P['L'].index(line) if line else 0
            i = next((l['nb'] for l in P['L'][k:] + P['L'][::-1] if l['nb'] is not None), len(NBL) - 1)
        if (n, i) in seen: continue
        seen.add((n, i)); a = NBL[i]
        pre = NBL[i - 1]['y1'] if i > 0 else a['y0'] - 60; post = NBL[i + 1]['y0'] if i + 1 < len(NBL) else a['y1'] + 60
        seq.append(dict(kind='second', n=n, y0=max(pre - 6, a['y0'] - 60), y1=min(post + 6, a['y1'] + 60), x0=X0, x1=X1,
                        box=(a['y0'] - 6, a['y1'] + 6), extra=r['ids']))
    rp = os.path.join(KEYD, 'notes-redo.tsv')
    for n in ([int(x) for x in open(rp).read().split()] if os.path.exists(rp) else []):
        NBL, P, X0, X1 = lines_of(n)               # the whole note block again, down to the paper's foot (a strip cut it)
        z = [l for l in P['L'] if l['zone'] == 'note' and l['nb'] is not None]
        bm = [l['nb'] for l in P['L'] if l['zone'] == 'body' and l['nb'] is not None]
        top = NBL[z[0]['nb']]['y0'] - 18 if z else (NBL[max(bm)]['y1'] + 10 if bm else 300)
        if bm: top = max(top, NBL[max(bm)]['y1'] + 4)
        import numpy as _np
        ink = _np.asarray(image(n).convert('L').crop((int(X0), 0, int(X1), image(n).height))) < 140
        rows_ = _np.where(ink.sum(1) > 3)[0]; bot = int(rows_[rows_ < ink.shape[0] - 60].max()) + 20 if len(rows_) else image(n).height - 60
        y = top
        while y < bot:                             # parts that fit a sheet
            h_ = min(bot - y, int((MAXH - 140) * (X1 - X0) / W))
            seq.append(dict(kind='notes', n=n, y0=y, y1=y + h_, x0=X0, x1=X1, box=None, extra='second round: the whole note block'))
            if y + h_ >= bot: break
            y += h_ - 30                           # parts overlap by a little: the reader marks a repeated line
    TAG = opt('--tag', 's'); sheets = []; cur = []; h = 0
    for it in seq:
        hh = (it['y1'] - it['y0']) * W / (it['x1'] - it['x0']) + 44
        if cur and h + hh > MAXH: sheets.append(cur); cur = []; h = 0
        cur.append(it); h += hh
    if cur: sheets.append(cur)
    key = []
    for k, sh in enumerate(sheets):
        name = '%s-%02d' % (TAG, k + 1); ims = []
        for j, it in enumerate(sh):
            sid = '%s-%02d' % (name, j + 1)
            if it['kind'] == 'notes':
                im = strip(it['n'], it['y0'], it['y1'], it['x0'], it['x1'], '%s   p. %d   NOTES' % (sid, it['n'] - 10))
            else:
                im = strip(it['n'], it['y0'], it['y1'], it['x0'], it['x1'], '%s   p. %d   write the WHOLE line in the red box' % (sid, it['n'] - 10))
                sc_ = W / (it['x1'] - it['x0']); d = ImageDraw.Draw(im)
                d.rectangle((4, 34 + (it['box'][0] - it['y0']) * sc_, W - 4, 34 + (it['box'][1] - it['y0']) * sc_), outline=(220, 0, 0), width=3)
            ims.append(im); key.append('\t'.join([sid, 'aall-%s.png' % name, str(it['n']), str(it['n'] - 10), it['kind'] if it['kind'] == 'notes' else 'second', it['extra']]))
        H = sum(x.height + 10 for x in ims); S_ = Image.new('RGB', (W, H), (160, 160, 160)); y = 0
        for x in ims: S_.paste(x, (0, y)); y += x.height + 10
        S_.save(os.path.join(OUT, 'aall-%s.png' % name))
    open(os.path.join(KEYD, '%s-key.tsv' % TAG), 'w', encoding='utf-8').write('sid\tsheet\tpdf\tpage\tkind\textra\n' + '\n'.join(key) + '\n')
    print('%d disputed spots -> %d line crops on %d sheets (%s-NN)' % (len(rows), len(seq), len(sheets), TAG)); sys.exit()
# ---- note blocks ----
for n in sorted(pages):
    NBL, P, X0, X1 = lines_of(n)
    z = [l for l in P['L'] if l['zone'] == 'note']
    if not z: continue
    idx = sorted(set(l['nb'] for l in z if l['nb'] is not None))
    if idx: first = idx[0]
    else:                                     # only unmapped note lines (NB lost them): from below the last body line
        bm = [l['nb'] for l in P['L'] if l['zone'] == 'body' and l['nb'] is not None]; first = (max(bm) + 1) if bm else len(NBL)
    rows = NBL[first:]                        # every NB line from the first note line to the page's foot
    if not rows:                              # the note is in no NB line at all (p. 8): below the last NB line
        y0 = NBL[-1]['y1'] + 22; rows = [dict(y0=y0, y1=y0 + 160)]
    if z[-1]['nb'] is None and rows[-1]['y1'] < image(n).height - 200:   # a last note line NB lost: take more paper
        rows = rows + [dict(y0=rows[-1]['y1'] + 4, y1=rows[-1]['y1'] + 75)]
    s = W / (X1 - X0); parts = [[]]; h = 0
    for r in rows:                            # cut at line boundaries so that a strip fits a sheet
        hh = (r['y1'] - r['y0'] + 14) * s
        if parts[-1] and h + hh > MAXH - 120: parts.append([]); h = 0
        parts[-1].append(r); h += hh
    above = NBL[first - 1]['y1'] if 0 < first <= len(NBL) and rows and 'fs' in rows[0] else None
    for k, pr in enumerate(parts):
        y0 = pr[0]['y0'] - 18 if k == 0 else (parts[k - 1][-1]['y1'] + pr[0]['y0']) / 2     # internal cuts: midway
        y1 = pr[-1]['y1'] + 16 if k == len(parts) - 1 else (pr[-1]['y1'] + parts[k + 1][0]['y0']) / 2
        if k == 0 and above is not None: y0 = max(y0, above + 4)                          # never into the body above
        if k == len(parts) - 1:                   # the foot: go down until a white band (a line NB lost is below)
            import numpy as _np
            ink = _np.asarray(image(n).convert('L').crop((int(X0), 0, int(X1), image(n).height))) < 140
            yy = int(y1)
            while yy < ink.shape[0] - 4 and yy < y1 + 220 and ink[yy - 2:yy + 2].sum() > 0.004 * ink[yy - 2:yy + 2].size: yy += 4
            y1 = yy + 6
        items.append(dict(kind='notes', n=n, y0=y0, y1=y1, x0=X0, x1=X1,
                          extra='part %d of %d' % (k + 1, len(parts)) if len(parts) > 1 else ''))
if '--marks' in sys.argv:
    # ---- MARK sheets: where draft.py found no mark for a note (the body lines between its neighbours' marks) or guessed
    # one (its line, the guess boxed); plus note lines NB lost (p. 169).  The reader lists every raised numeral. ----
    seq = []
    def body_rows(n):
        NBL, P, X0, X1 = lines_of(n); B = [l for l in P['L'] if l['zone'] == 'body' and l['nb'] is not None]
        return NBL, P, X0, X1, B
    for kind, pdf, page, tid, what in [x for x in LOG if x[0] in ('mark-missing', 'mark-guess')]:
        n = int(pdf); NBL, P, X0, X1, B = body_rows(n); marks, nn = draft.MARKS.get(n, ({}, 0))
        line_of = {t['id']: i for i, l in enumerate(B) for t in l['toks']}
        if kind == 'mark-guess':
            i = line_of.get(tid)
            if i is None: continue
            a = NBL[B[i]['nb']]; seq.append(dict(kind='mark', n=n, y0=a['y0'] - 50, y1=a['y1'] + 50, x0=X0, x1=X1, box=(a['y0'] - 6, a['y1'] + 6),
                                                 extra='guess %s: %s' % (tid, what[:60]))); continue
        k = int(re.search(r'note (\d+)', what).group(1))
        lo = max([line_of[t] for t, (kk, _, _) in marks.items() if kk < k and t in line_of], default=0)
        hi = min([line_of[t] for t, (kk, _, _) in marks.items() if kk > k and t in line_of], default=len(B) - 1)
        rows = [NBL[l['nb']] for l in B[lo:hi + 1]]
        for q in range(0, len(rows), 20):
            pr = rows[q:q + 20]
            seq.append(dict(kind='mark', n=n, y0=pr[0]['y0'] - 22, y1=pr[-1]['y1'] + 14, x0=X0, x1=X1, box=None, w=1200,
                            extra='missing note %d, body lines %d-%d of %d' % (k, lo + q + 1, lo + q + len(pr), len(B))))
    for n in (179,):                         # p. 169: the note's first line, which NB's ALTO lost (both note strips began below it)
        NBL, P, X0, X1, B = body_rows(n); z = [l for l in P['L'] if l['zone'] == 'note' and l['nb'] is not None]
        y0 = NBL[B[-1]['nb']]['y1'] + 4; y1 = NBL[z[-1]['nb']]['y1'] + 16 if z else y0 + 200
        seq.append(dict(kind='notes', n=n, y0=y0, y1=y1, x0=X0, x1=X1, box=None, extra='the whole note block'))
    TAG = opt('--tag', 'm'); sheets = []; cur = []; h = 0
    seq.sort(key=lambda it: it.get('w', W))          # the reduced body strips together, then the full-size lines
    for it in seq:
        hh = (it['y1'] - it['y0']) * it.get('w', W) / (it['x1'] - it['x0']) + 44
        if cur and (h + hh > MAXH or cur[-1].get('w', W) != it.get('w', W)): sheets.append(cur); cur = []; h = 0
        cur.append(it); h += hh
    if cur: sheets.append(cur)
    key = []
    for k, sh in enumerate(sheets):
        name = '%s-%02d' % (TAG, k + 1); ims = []
        for j, it in enumerate(sh):
            sid = '%s-%02d' % (name, j + 1)
            lab = {'mark': 'BODY TEXT: list every raised note numeral', 'notes': 'NOTES'}[it['kind']]
            if it.get('w'):
                W0 = W; W = it['w']; im = strip(it['n'], it['y0'], it['y1'], it['x0'], it['x1'], '%s   p. %d   %s' % (sid, it['n'] - 10, lab)); W = W0
            else: im = strip(it['n'], it['y0'], it['y1'], it['x0'], it['x1'], '%s   p. %d   %s' % (sid, it['n'] - 10, lab))
            if it.get('box'):
                sc_ = W / (it['x1'] - it['x0']); d = ImageDraw.Draw(im)
                d.rectangle((4, 34 + (it['box'][0] - it['y0']) * sc_, W - 4, 34 + (it['box'][1] - it['y0']) * sc_), outline=(220, 0, 0), width=3)
            ims.append(im); key.append('\t'.join([sid, 'aall-%s.png' % name, str(it['n']), str(it['n'] - 10), it['kind'], it['extra']]))
        H = sum(x.height + 10 for x in ims); S_ = Image.new('RGB', (max(x.width for x in ims), H), (160, 160, 160)); y = 0
        for x in ims: S_.paste(x, (0, y)); y += x.height + 10
        S_.save(os.path.join(OUT, 'aall-%s.png' % name))
    open(os.path.join(KEYD, '%s-key.tsv' % TAG), 'w', encoding='utf-8').write('sid\tsheet\tpdf\tpage\tkind\textra\n' + '\n'.join(key) + '\n')
    print('%d mark crops -> %d sheets (%s-NN)' % (len(seq), len(sheets), TAG)); sys.exit()
# ---- mark strips: pages with an unplaced or guessed mark ----
mp = sorted(set(int(x[1]) for x in LOG if x[0] in ('mark-missing', 'mark-guess'))) if '--marks' in sys.argv else []
for n in mp:
    NBL, P, X0, X1 = lines_of(n)
    body = [l for l in P['L'] if l['zone'] == 'body' and l['nb'] is not None]
    if not body: continue
    rows = NBL[min(l['nb'] for l in body):max(l['nb'] for l in body) + 1]
    for k in range(0, len(rows), 14):
        pr = rows[k:k + 14]
        items.append(dict(kind='mark', n=n, y0=pr[0]['y0'] - 22, y1=pr[-1]['y1'] + 14, x0=X0, x1=X1,
                          extra='lines %d-%d of the body' % (k + 1, k + len(pr))))
# ---- controls: unanimous body lines ----
rng = random.Random(SEED); pool = []
for n in rng.sample(sorted(pages), 120):
    NBL, P, X0, X1 = lines_of(n)
    for l in P['L'][4:14]:
        if l['zone'] != 'body' or l['nb'] is None: continue
        ts = l['toks']; txt = ' '.join(t['txt4'] for t in ts)
        if all(t['cls4'] == 'agree' for t in ts) and len(txt) > 45 and re.fullmatch(r"[A-Za-zÆØÅæøå ,.;]+", txt):
            a = NBL[l['nb']]; pool.append(dict(kind='control', n=n, y0=a['y0'] - 14, y1=a['y1'] + 14, x0=X0, x1=X1, extra=txt)); break
# ---- sheets, PER to a batch, two controls a batch ----
notes = [x for x in items if x['kind'] == 'notes']; marks = [x for x in items if x['kind'] == 'mark']
def pack(seq):
    sheets = []; cur = []; h = 0
    for it in seq:
        hh = (it['y1'] - it['y0']) * W / (it['x1'] - it['x0']) + 42
        if cur and h + hh > MAXH - 140: sheets.append(cur); cur = []; h = 0     # room for a control
        cur.append(it); h += hh
    if cur: sheets.append(cur)
    return sheets
sheets = pack(notes) + pack(marks)
key = []; nb = 0
for b in range(0, len(sheets), PER):
    nb += 1; grp = sheets[b:b + PER]
    for c in (0, len(grp) // 2):              # two controls a batch, in two different sheets, at random positions
        if pool: it = pool.pop(); grp[min(c, len(grp) - 1)].insert(rng.randrange(len(grp[min(c, len(grp) - 1)]) + 1), it)
    for k, sh in enumerate(grp):
        name = '%s%d-%02d' % (TAG, nb, k + 1); ims = []
        for j, it in enumerate(sh):
            sid = '%s-%02d' % (name, j + 1)
            what = {'notes': 'NOTES', 'mark': 'BODY TEXT: list the note marks', 'control': 'one line'}[it['kind']]
            lab = '%s   p. %d   %s%s' % (sid, it['n'] - 10, what, ('   (' + it['extra'] + ')') if it['kind'] != 'control' and it['extra'] else '')
            ims.append(strip(it['n'], it['y0'], it['y1'], it['x0'], it['x1'], lab))
            key.append('\t'.join([sid, 'aall-%s.png' % name, str(it['n']), str(it['n'] - 10), it['kind'], it['extra']]))
        H = sum(x.height + 10 for x in ims); S = Image.new('RGB', (W, H), (160, 160, 160)); y = 0
        for x in ims: S.paste(x, (0, y)); y += x.height + 10
        S.save(os.path.join(OUT, 'aall-%s.png' % name))
open(os.path.join(KEYD, '%s-key.tsv' % TAG), 'w', encoding='utf-8').write('sid\tsheet\tpdf\tpage\tkind\textra\n' + '\n'.join(key) + '\n')
cnt = C.Counter(k.split('\t')[4] for k in key)
print('%d note strips (%d pages), %d mark strips (%d pages), %d controls; %d sheets in %d batches of <= %d'
      % (cnt['notes'], len(set(x['n'] for x in notes)), cnt['mark'], len(mp), cnt['control'], len(sheets), nb, PER))

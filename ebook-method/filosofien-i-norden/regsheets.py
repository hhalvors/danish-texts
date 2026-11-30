#!/usr/bin/env python3
"""regsheets.py (2026-11-29) -- blind crops of the Register entries register.py could not settle: any reference OPEN
(Runeberg and tesseract differ and the body bears out neither), any head the two read differently (unless one is
the other plus garble), and the entries one witness has and the other lacks.  Each crop is the entry's lines as
tesseract boxed them, enlarged 1.4x; two control entries (all agreed, all found) per reader batch.
-> .render/aall-g-NN.png, .parts/sheets/g-key.tsv          python3 ebook-method/filosofien-i-norden/regsheets.py"""
import os, sys, random, difflib
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, register as R
W = 1560; MAXH = 1450; SC = 1.2; OUT = os.path.join(pm.BOOK, '.render'); KEYD = os.path.join(pm.PARTS, 'sheets')
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
V, st, lone = R.vote()
def need(h):
    return any(z.startswith('OPEN') for _, z in h['refs']) or h['hs'] == 'OPEN' or not h['paired'] or h['spaced']
ORDER = '--order' in sys.argv          # the second job: entries whose references fall (register.py, order-open.tsv)
if ORDER:
    OO = {(int(l.split('\t')[0]), l.split('\t')[1]): l.split('\t')[2].split() for l in open(os.path.join(R.OUT, 'order-open.tsv'), encoding='utf-8').read().split('\n')[1:] if l}
    need = lambda h: (h['pdf'], h['rb']) in OO
pick = [dict(h, why='rb') for h in V if need(h)] + ([] if ORDER else [dict(pdf=f['pdf'], head=f['head'], rb='', ts=f['head'], boxes=f['boxes'], lines=f['lines'], refs=[], why='ts-only') for f in lone
        if len(R.re.sub(r'[^A-Za-zÆØÅæøåäöü]', '', f['head'])) >= 3 and not R.re.search(r'NAVN|SAKREG|AKREG|NORDEN|^No\.|^mars|^Trykt', f['head']) and f['lines']])
TL = {n: R.ts_lines(n, 'L') + R.ts_lines(n, 'R') for n in R.PAGES}
for h in pick:                                   # an entry tesseract did not pair: the TS line most like its first line
    if not h.get('lines'):
        c = max(TL[h['pdf']], key=lambda l: difflib.SequenceMatcher(None, l[0], h['rb']).ratio())
        h['lines'] = [c]; h['located'] = 'guess %.2f' % difflib.SequenceMatcher(None, c[0], h['rb']).ratio()
def chosen_order(h):
    """--order: the line where the references fall, and the line before it (context lines come from the padding)"""
    L = h['lines']; sel = set()
    for b in OO[(h['pdf'], h['rb'])]:
        hit = [i for i, (t, _) in enumerate(L) if R.re.search(r'(?<!\d)%s(?!\d)' % b, t.translate(R.DIG))]
        for i in hit[:1]: sel |= {max(0, i - 1), i}
    return sorted(sel) or list(range(min(4, len(L))))
def chosen(h):
    """the entry's lines worth reading: its head line if the head is in doubt, and the lines that hold a disputed figure
    (either reading of it); all its lines (at most 6) when a disputed figure is in no line"""
    L = h['lines']; sel = set()
    if h.get('why') == 'ts-only' or h.get('hs') == 'OPEN' or not h.get('paired', True) or h.get('located'): sel.add(0)
    for r, z in h['refs']:
        if not z.startswith('OPEN'): continue
        alts = {str(r[0])} | set(R.re.findall(r'\d+', z))
        hit = [i for i, (t, _) in enumerate(L) if any(R.re.search(r'(?<!\d)%s(?!\d)' % a, t.translate(R.DIG)) for a in alts)]
        sel |= set(hit) if hit else set(range(min(6, len(L))))
    return sorted(sel) or [0]
img = {}
def piece(lines):
    n = lines[0][1][4]
    if n not in img: img[n] = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('RGB')
    b = [l[1] for l in lines]; pad = 75 if ORDER else 12          # --order: a line of context above and below
    box = (min(x[0] for x in b) - 25, min(x[1] for x in b) - pad, max(x[2] for x in b) + 25, max(x[3] for x in b) + pad)
    c = img[n].crop(box); return c.resize((int(c.width * SC), int(c.height * SC)), Image.LANCZOS)
def crop(h, every=False):
    L = h['lines']; idx = list(range(len(L))) if every else chosen_order(h) if ORDER else chosen(h); runs = []
    for i in idx:                                 # contiguous runs on one page and in one column
        if runs and i == runs[-1][-1] + 1 and L[i][1][4] == L[i - 1][1][4] and abs(L[i][1][0] - L[i - 1][1][0]) < 300: runs[-1].append(i)
        else: runs.append([i])
    P = [piece([L[i] for i in r]) for r in runs]
    if len(P) == 1: return P[0]
    H = sum(p.height for p in P) + 18 * (len(P) - 1); o = Image.new('RGB', (max(p.width for p in P), H), 'white'); y = 0
    for p in P: o.paste(p, (0, y)); ImageDraw.Draw(o).line((0, y + p.height + 8, 60, y + p.height + 8), fill=(200, 0, 0), width=3); y += p.height + 18
    return o
rng = random.Random(1129)
good = [h for h in V if h['hs'] == 'agree' and h['refs'] and all(z == 'agree' for _, z in h['refs']) and len(h['lines']) == 1]
ctl = rng.sample(good, 8)
items = [('e', h) for h in pick]
PFX = 'h' if ORDER else 'g'; sheets = []; cur = []; hh = 0; k = 0
for kind, h in items:
    c = crop(h)
    if cur and hh + c.height + 40 > MAXH - 120: sheets.append(cur); cur = []; hh = 0
    cur.append((kind, h, c)); hh += c.height + 40
if cur: sheets.append(cur)
key = []
for j, sh in enumerate(sheets, 1):
    if j % 2 == 1 or j == len(sheets):          # a control on every other sheet, at a random place
        h = ctl[(j // 2) % len(ctl)]; sh.insert(rng.randrange(len(sh) + 1), ('c', h, crop(h, every=True)))
    H = sum(c.height + 40 for _, _, c in sh); o = Image.new('RGB', (W, H), 'white'); y = 0
    for i, (kind, h, c) in enumerate(sh, 1):
        sid = '%s%02d-%02d' % (PFX, j, i)
        hd = Image.new('RGB', (W, 30), (235, 235, 235)); ImageDraw.Draw(hd).text((6, 3), '%s   %s' % (sid, ('Register lines: transcribe every line' if ORDER else 'one Register entry') if kind == 'c' or ORDER or len(h['lines']) == len(chosen(h)) else 'lines of one Register entry (a red stroke: lines left out)'), fill='black', font=FONT)
        o.paste(hd, (0, y)); o.paste(c, (0, y + 32)); y += c.height + 40
        if kind == 'e': h['sel'] = chosen(h)
        known = (h['head'] + ' ' + ' '.join(R.rs(r) + '.' if r[1] == 0 else R.rs(r) for r, _ in h['refs'])) if kind == 'c' else ''
        key.append('\t'.join([sid, kind, str(h['pdf']), h.get('why', 'ctl'), h.get('rb', ''), h.get('ts', ''), ' '.join('%s[%s]' % (R.rs(r), z) for r, z in h['refs']), h.get('located', ''), known, ' '.join(map(str, h.get('sel', [])))]))
    o.save(os.path.join(OUT, 'aall-%s-%02d.png' % (PFX, j)))
open(os.path.join(KEYD, '%s-key.tsv' % PFX), 'w').write('sid\tkind\tpdf\twhy\trb\tts\trefs\tlocated\tknown\tlines\n' + '\n'.join(key) + '\n')
print('%d entries (%d from Runeberg, %d tesseract-only), %d controls, %d sheets; %d located by guess'
      % (len(pick), sum(h['why'] == 'rb' for h in pick), sum(h['why'] == 'ts-only' for h in pick), sum(1 for x in key if '\tc\t' in x), len(sheets), sum('located' in h for h in pick)))

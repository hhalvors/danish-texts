#!/usr/bin/env python3
"""pcspots.py (2026-11-30) -- the spot sheets that go with the sampled page check: single questions settled at the image.
Body spots are cut round a token's box (tokens4.tsv) or a gap NB's lines leave (a printed rule); Register spots round an
entry's lines (register.py's tesseract boxes).  -> .render/aall-ps-NN.png, .parts/pagecheck/spots-key.tsv
    python3 ebook-method/filosofien-i-norden/pcspots.py"""
import os, sys, re, random, difflib
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, draft, register as R
W = 1560; MAXH = 1440; OUT = os.path.join(pm.BOOK, '.render'); PC = os.path.join(pm.PARTS, 'pagecheck')
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
T = [l.rstrip('\n').split('\t') for l in open(os.path.join(draft.V, 'tokens4.tsv'), encoding='utf-8')][1:]
def find(pdf, words):
    seq = [t for t in T if t[1] == str(pdf)]
    for i in range(len(seq) - len(words) + 1):
        if all((seq[i + k][17] or seq[i + k][4]) == w for k, w in enumerate(words)): return seq[i]
    sys.exit('not found: %d %r' % (pdf, words))
def band(pdf, y0, y1):
    L = draft.nb_lines(pdf); x0 = min(l['x0'] for l in L) - 40; x1 = max(l['x1'] for l in L) + 40
    im = Image.open(os.path.join(pm.IMG, '%04d.jpg' % pdf)).convert('RGB'); c = im.crop((int(x0), int(y0), int(x1), int(y1)))
    s = min(1.0, (W - 20) / c.width) * 0.95; return c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
def tok_band(pdf, words, above=1, below=1):
    t = find(pdf, words); x0, y0, x1, y1 = [int(v) for v in t[8].split(',')]
    return band(pdf, y0 - 25 - 80 * above, y1 + 25 + 80 * below)
def gap_band(pdf):                               # the widest gap between two body lines that is not a note's
    L = draft.nb_lines(pdf); g = max(zip(L, L[1:]), key=lambda ab: ab[1]['y0'] - ab[0]['y1'])
    return band(pdf, g[0]['y0'] - 20, g[1]['y1'] + 20)
items = [
    ('341-mark', 'one line or two', 'write the lines exactly; a raised figure as ^2', tok_band(351, ['edshjælpere'], 1, 0)),
    ('6-rule', 'a gap between two parts of a page', 'write the lines; is there a printed rule (a short line) in the gap? where, how long?', gap_band(16)),
    ('216-rule', 'a gap between two parts of a page', 'write the lines; is there a printed rule (a short line) in the gap? where, how long?', gap_band(226)),
    ('298-en', 'two lines', 'write the lines exactly; letterspaced words as <sp>word</sp>', tok_band(308, ['Folkefiende.'], 1, 0)),
]
for pdf, words, tag in ((209, ['sorg', 'o.', '1.'], 'ol-1'), (66, ['analyse', 'o.', '1.'], 'ol-2')):     # „o. 1.“ 8 times, „o. l.“ twice
    try: items.append((tag, 'one line or two', 'write the lines exactly; after „o.“: the letter l or the figure 1?', tok_band(pdf, words, 0, 0)))
    except SystemExit as e: print(e)
V, st, lone = R.vote()
# the Register's open entries, and ten heads both OCRs agreed on (random): lines from tesseract's boxes
RO = [l for l in open(os.path.join(HERE, 'register.texfrag'), encoding='utf-8') if '% OPEN' in l and l.startswith('\\rentry')]
openheads = [re.match(r'\\rentry\{(?:\\emph\{)?(.*?)\}?\}', l).group(1) for l in RO]
rng = random.Random(1130); agree = [h for h in V if h['hs'] == 'agree' and h['lines'] and len(h['lines']) <= 3]
pick = [h for h in V if h['head'] in openheads and h['lines']] + rng.sample(agree, 10)
def entry_crop(h):
    L = h['lines']; byp = {}
    for t, b in L: byp.setdefault(b[4], []).append(b)
    parts = []
    for n, bs in byp.items():
        im = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('RGB')
        c = im.crop((min(b[0] for b in bs) - 25, min(b[1] for b in bs) - 12, max(b[2] for b in bs) + 25, max(b[3] for b in bs) + 12))
        parts.append(c.resize((int(c.width * 1.2), int(c.height * 1.2)), Image.LANCZOS))
    H = sum(p.height for p in parts) + 14 * (len(parts) - 1); o = Image.new('RGB', (max(p.width for p in parts), H), 'white'); y = 0
    for p in parts: o.paste(p, (0, y)); y += p.height + 14
    return o
for h in pick: items.append(('reg:%d:%s' % (h['pdf'], h['rb']), 'one Register entry', 'write the entry exactly (head and every figure, fg./ff., stops)', entry_crop(h)))
sheets = [[]]; hh = 0
for it in items:
    if sheets[-1] and hh + it[3].height + 44 > MAXH: sheets.append([]); hh = 0
    sheets[-1].append(it); hh += it[3].height + 44
key = []
for j, sh in enumerate(sheets, 1):
    H = sum(i[3].height + 44 for i in sh); o = Image.new('RGB', (W, H), 'white'); y = 0
    for k, (tag, what, q, c) in enumerate(sh, 1):
        sid = 'ps%02d-%02d' % (j, k); hd = Image.new('RGB', (W, 30), (235, 235, 235))
        ImageDraw.Draw(hd).text((6, 3), '%s   %s' % (sid, what), fill='black', font=FONT); o.paste(hd, (0, y)); o.paste(c, (0, y + 32)); y += c.height + 44
        key.append('%s\t%s\t%s' % (sid, tag, q))
    o.save(os.path.join(OUT, 'aall-ps-%02d.png' % j))
open(os.path.join(PC, 'spots-key.tsv'), 'w', encoding='utf-8').write('sid\ttag\tquestion\n' + '\n'.join(key) + '\n')
print('%d spots on %d sheets' % (len(items), len(sheets)))

#!/usr/bin/env python3
"""sheets.py (2026-11-29; v2 the same day) -- blind crop sheets for Aall, Filosofien i Norden, from
.parts/vote/tokens4.tsv (vote.py, then line4.py + vote4.py).  Images: pagemap.IMG (/tmp/aall/img; ocr.sh makes them).

    python3 ebook-method/filosofien-i-norden/sheets.py plan [SEED]
        divide the work into READER BATCHES (.parts/sheets/plan.tsv): every OPEN token of the BODY (notes are read whole
        later, so their open tokens wait for that), adjacent open tokens on a line as ONE crop; an AUDIT share of every
        accepting rule (AUDIT below); two CONTROLS a batch (unanimous words of >= 7 letters).  ~80 crops a batch.
    python3 ebook-method/filosofien-i-norden/sheets.py batch K
        render batch K: .render/aall-bK-NN.png (8 crops a sheet; each crop = the printed line(s), the spot boxed in red,
        both parts of a word divided at a line end boxed, labelled "ID  p. N") and .parts/sheets/bK-key.tsv (the machine
        readings: NEVER shown to a reader)
    python3 ebook-method/filosofien-i-norden/sheets.py emph [SEED]
        STYLE grids for the emphasis detectors: every small-capitals and letterspacing candidate, plus RECALL probes (words
        no detector flagged: capitalised words, and the neighbours of letterspaced runs), 24 word crops a sheet with their
        context: .render/aall-eNN.png, .parts/sheets/e-key.tsv
    python3 ebook-method/filosofien-i-norden/sheets.py second [TAG]
        a SECOND reader's sheets (score.py writes .parts/sheets/second.tsv): see second()
    (v1's pilot p1 is kept in sheets.py.bak.20261129-p1)"""
import os, sys, csv, random, re, collections as C
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import pagemap as pm
SRC = os.path.join(pm.PARTS, 'vote', 'tokens4.tsv')
R = list(csv.DictReader(open(SRC, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
CL = 'cls4' if 'cls4' in R[0] else 'class'
OUT = os.path.join(pm.BOOK, '.render'); KEYD = os.path.join(pm.PARTS, 'sheets'); os.makedirs(OUT, exist_ok=True); os.makedirs(KEYD, exist_ok=True)
L = lambda s: re.sub(r'[^\wæøåäöüéÆØÅÄÖÜ]', '', s)
try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
except Exception: FONT = ImageFont.load_default()
OPEN = ('split', 'two-against', 'alone', 'notemark', 'pieces')
# audit share of each accepting rule: (fraction, minimum over the whole book); maj-ts/agree only lightly
AUDIT = {'t4-rb': (.10, 12), 't4-two': (.15, 8), 't4-ts': (.25, 6), 't4-mark': (.10, 6), 't4-equiv': (.25, 3),
         'division2': (.10, 6), 'q-low': (.15, 6), 'sc-case': (.10, 4), 'sv-ts': (.10, 6), 'junk': (.67, 2),
         'old1': (.15, 4), 'maj-nb': (.01, 12), 'maj-ts': (.0004, 8), 'sv-shared': (.06, 4), 'division': (.015, 6),
         'mark': (.06, 4), 'equiv': (.04, 4), 'turn': (.25, 2)}
EXT = {}
def textblock(n):                                       # the page's text block, x extent, from the aligned NB boxes
    if n not in EXT:
        xs = [tuple(map(int, r['box'].split(','))) for r in R if int(r['pdf']) == n and r['boxkind'] == 'exact']
        EXT[n] = (min(b[0] for b in xs) - 20, max(b[2] for b in xs) + 20) if xs else (150, 2330)
    return EXT[n]
IMS = {}
def image(n):
    if n not in IMS: IMS.clear(); IMS[n] = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('RGB')
    return IMS[n]
def boxes(r):
    b = [tuple(map(int, r['box'].split(',')))]
    if r.get('box2'): b.append(tuple(map(int, r['box2'].split(','))))
    return b
def crop(r, W=1400):
    n = int(r['pdf']); bs = r['_boxes'] if '_boxes' in r else boxes(r)
    im = image(n); a, b = textblock(n)
    if r.get('_zoom'):                                  # a narrower window: the letters about twice as large
        a, b = max(a, min(x[0] for x in bs) - 420), min(b, max(x[2] for x in bs) + 420)
    y0, y1 = min(x[1] for x in bs), max(x[3] for x in bs); h = max(40, min(x[3] - x[1] for x in bs))
    top, bot = max(0, y0 - int(0.9 * h)), min(im.height, y1 + int(0.9 * h))
    c = im.crop((a, top, b, bot)); d = ImageDraw.Draw(c)
    for x0, yy0, x1, yy1 in bs:                       # padded by ~0.4 x-height: a „ before or a note mark after the
        p = int(0.4 * (yy1 - yy0))                     # word fell just outside the box in wave 1 (b1, b6)
        d.rectangle((x0 - a - 6 - p, yy0 - top - 6, x1 - a + 6 + p, yy1 - top + 6), outline=(220, 0, 0), width=4)
    s = W / c.width; c = c.resize((W, int(c.height * s)), Image.LANCZOS)
    extra = '   (divided word: both parts boxed)' if r.get('box2') and '_boxes' not in r else ''
    if r.get('_all'): extra = '   ALL WORDS IN THE BOX, line by line ( / between lines)'
    lab = Image.new('RGB', (W, 40), 'white'); ImageDraw.Draw(lab).text((8, 6), '%s   p. %d%s' % (r['sid'], pm.printed(n), extra),
                                                                         fill='black', font=FONT)
    out = Image.new('RGB', (W, 40 + c.height), 'white'); out.paste(lab, (0, 0)); out.paste(c, (0, 40)); return out
def sheet(rows, tag):
    for k in range(0, len(rows), 8):
        part = rows[k:k + 8]
        for j, r in enumerate(part): r['sid'] = '%s-%02d-%02d' % (tag, k // 8 + 1, j + 1)
        for r in part: r['_im'] = crop(r)
        H = sum(r['_im'].height + 16 for r in part)
        sh = Image.new('RGB', (1400, H), 'white'); y = 0
        for r in part: sh.paste(r['_im'], (0, y)); y += r['_im'].height + 16; del r['_im']
        sh.save(os.path.join(OUT, 'aall-%s-%02d.png' % (tag, k // 8 + 1)))
def spot(n, tag):
    im = image(n); m = im.height // 2
    for half, box in (('a', (0, 0, im.width, m + 60)), ('b', (0, m - 60, im.width, im.height))):
        c = im.crop(box); c = c.resize((1600, int(c.height * 1600 / c.width)), Image.LANCZOS)
        c.save(os.path.join(OUT, 'aall-%s-spot-%s.png' % (tag, half)))
KEYCOLS = ['sid', 'id', 'pdf', 'page', 'zone', 'why', 'class', 'rb', 'nb', 'ts', 't4', 'txt', 'sc', 'ls', 'n']
def plan(seed):
    random.seed(seed); idx = {r['id']: k for k, r in enumerate(R)}
    body = [r for r in R if r['zone'] == 'body']
    groups = []; prev = None
    for r in body:
        if r[CL] not in OPEN: prev = None; continue
        k = idx[r['id']]
        if prev is not None and k == prev + 1 and R[prev]['line'] == r['line'] and R[prev]['pdf'] == r['pdf']:
            groups[-1].append(r)
        else: groups.append([r])
        prev = k
    items = [('open-' + g[0][CL], g) for g in groups]
    for cl, (f, mn) in AUDIT.items():
        pool = [r for r in body if r[CL] == cl]
        if cl == 'maj-ts': pool = [r for r in pool if r['nb'] and L(r['nb']) != L(r['rb'])]
        k = min(len(pool), max(mn, round(f * len(pool))))
        items += [('audit-' + cl, [r]) for r in random.sample(pool, k)]
    random.shuffle(items)
    nb = max(1, round(len(items) / 78)); per = -(-len(items) // nb)
    ctrl = [r for r in body if r[CL] == 'agree' and len(L(r['rb'])) >= 7]
    with open(os.path.join(KEYD, 'plan.tsv'), 'w', encoding='utf-8') as f:
        f.write('batch\twhy\tids\n')
        for b in range(nb):
            part = items[b * per:(b + 1) * per] + [('control', [r]) for r in random.sample(ctrl, 2)]
            random.shuffle(part)
            for why, g in part: f.write('%d\t%s\t%s\n' % (b + 1, why, ','.join(r['id'] for r in g)))
    c = C.Counter(w.split('-')[0] for w, g in items)
    print('%d crops in %d batches (%d a batch + 2 controls): open %d, audit %d' % (len(items) + 2 * nb, nb, per,
          c['open'], c['audit']))
def batch(K):
    byid = {r['id']: r for r in R}; tag = 'b%d' % K; S = []
    for l in open(os.path.join(KEYD, 'plan.tsv'), encoding='utf-8').read().splitlines()[1:]:
        b, why, ids = l.split('\t')
        if int(b) != K: continue
        g = [byid[i] for i in ids.split(',')]; r = dict(g[0]); r['why'] = why; r['n'] = str(len(g))
        if len(g) > 1:
            r['_boxes'] = [x for y in g for x in boxes(y)]
            for k in ('rb', 'nb', 'ts', 't4', 'txt'): r[k] = ' '.join(y.get(k, '') for y in g)
            r['id'] = ','.join(y['id'] for y in g)
        S.append(r)
    S.sort(key=lambda r: (int(r['pdf']), r['id']))       # page order: one image open at a time when rendering
    order = list(range(len(S))); random.seed(K); random.shuffle(order); S = [S[i] for i in order]
    sheet(S, tag)
    with open(os.path.join(KEYD, tag + '-key.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(KEYCOLS) + '\n')
        for r in S:
            r['page'] = str(pm.printed(int(r['pdf']))); r['class'] = r[CL]
            f.write('\t'.join(r.get(k, '') for k in KEYCOLS) + '\n')
    print(len(S), 'crops on', (len(S) + 7) // 8, 'sheets:', 'aall-%s-01..%02d.png;' % (tag, (len(S) + 7) // 8), tag + '-key.tsv')
def second(tag='c'):
    """a SECOND reading: the first reader's unsure crops (enlarged), its '?' crops (the whole printed line(s) boxed, to be
    transcribed whole), and OPEN tokens added after the plan (vote4's nb-diac, pieces) -> .render/aall-c-NN.png, c-key"""
    import vote
    byid = {r['id']: r for r in R}; S = []; seen = set()
    for l in list(csv.DictReader(open(os.path.join(KEYD, 'second.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)):
        if l['id'] in seen: continue
        seen.add(l['id']); g = [byid[i] for i in l['id'].split(',')]; r = dict(g[0]); r['id'] = l['id']
        r['_boxes'] = [x for y in g for x in boxes(y)]
        for k in ('rb', 'nb', 'ts', 't4', 'txt'): r[k] = ' '.join(y.get(k, '') for y in g)
        if l['read'].strip() == '?':
            r['why'] = 'second-?'; r['_all'] = 1
            if g[0]['boxkind'] == 'exact':              # the whole NB line(s) the box sits on
                NBL = vote.nb_tokens(int(r['pdf']))[1]; nb = []
                for b in r['_boxes']:
                    bl = max(NBL, key=lambda q: min(b[3], max(x[3] for x in q)) - max(b[1], min(x[1] for x in q)))
                    nb.append((min(x[0] for x in bl), min(x[1] for x in bl), max(x[2] for x in bl), max(x[3] for x in bl)))
                r['_boxes'] = sorted(set(nb), key=lambda x: x[1])
        else: r['why'] = 'second-' + ('control' if l['why'] == 'control' else 'unsure'); r['_zoom'] = 1
        S.append(r)
    planned = {i for l in open(os.path.join(KEYD, 'plan.tsv'), encoding='utf-8').read().splitlines()[1:] for i in l.split('\t')[2].split(',')}
    for r in R:
        if r['zone'] == 'body' and r[CL] in OPEN + ('nb-diac',) and r['id'] not in planned:
            S.append(dict(r, why='open-' + r[CL]))
    random.seed(7); random.shuffle(S); sheet(S, tag)
    with open(os.path.join(KEYD, tag + '-key.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(KEYCOLS) + '\n')
        for r in S:
            r['page'] = str(pm.printed(int(r['pdf']))); r['class'] = r[CL]; f.write('\t'.join(r.get(k, '') for k in KEYCOLS) + '\n')
    print(len(S), 'crops on', (len(S) + 7) // 8, 'sheets', C.Counter(r['why'] for r in S))
def wcrop(r, W=680, H=96):
    """a word with ~one word of context either side, the word boxed: for STYLE only"""
    n = int(r['pdf']); x0, y0, x1, y1 = boxes(r)[0]; im = image(n); h = y1 - y0
    a, b = textblock(n); cx0, cx1 = max(a, x0 - 260), min(b, x1 + 260)
    c = im.crop((cx0, max(0, y0 - int(.45 * h)), cx1, y1 + int(.45 * h))); d = ImageDraw.Draw(c)
    d.rectangle((x0 - cx0 - 5, int(.45 * h) - 5, x1 - cx0 + 5, int(.45 * h) + h + 5), outline=(220, 0, 0), width=3)
    s = min((W - 10) / c.width, (H - 30) / c.height); c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    out = Image.new('RGB', (W, H), 'white'); ImageDraw.Draw(out).text((6, 2), r['sid'], fill='black', font=ImageFont.truetype(
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') else FONT)
    out.paste(c, (5, 28)); return out
def emph(seed):
    random.seed(seed); body = [r for r in R if r['zone'] == 'body' and r['boxkind'] == 'exact']
    S = [dict(r, why='sc%s' % r['sc']) for r in body if r['sc'] != '0']
    S += [dict(r, why='ls%s' % r['ls']) for r in body if r['ls'] != '0' and r['sc'] == '0']
    caps = [r for r in body if r['sc'] == '0' and r['ls'] == '0' and re.fullmatch(r'\W*[A-ZÆØÅÄÖ][a-zæøåäöüé]{3,}\W*', r['rb'])]
    S += [dict(r, why='recall-sc') for r in random.sample(caps, 120)]
    idx = {r['id']: k for k, r in enumerate(R)}; nbr = set()
    for r in body:
        if r['ls'] != '0':
            k = idx[r['id']]
            for j in (k - 2, k - 1, k + 1, k + 2):
                if 0 <= j < len(R) and R[j]['ls'] == '0' and R[j]['zone'] == 'body' and R[j]['boxkind'] == 'exact' and R[j]['pdf'] == r['pdf']: nbr.add(j)
    S += [dict(R[j], why='recall-ls') for j in random.sample(sorted(nbr), min(80, len(nbr)))]
    S.sort(key=lambda r: (int(r['pdf']), r['id'])); random.shuffle(S)
    for k in range(0, len(S), 24):
        part = S[k:k + 24]
        for j, r in enumerate(part): r['sid'] = 'e-%02d-%02d' % (k // 24 + 1, j + 1)
        ims = [wcrop(r) for r in part]; sh = Image.new('RGB', (2 * 690, 12 * 100), 'white')
        for j, im in enumerate(ims): sh.paste(im, ((j % 2) * 690, (j // 2) * 100))
        sh.save(os.path.join(OUT, 'aall-e%02d.png' % (k // 24 + 1)))
    with open(os.path.join(KEYD, 'e-key.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(KEYCOLS) + '\n')
        for r in S:
            r['page'] = str(pm.printed(int(r['pdf']))); r['class'] = r[CL]; f.write('\t'.join(r.get(k, '') for k in KEYCOLS) + '\n')
    print(len(S), 'word crops on', (len(S) + 23) // 24, 'style sheets', C.Counter(r['why'] for r in S))
if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'plan': plan(int(sys.argv[2]) if len(sys.argv) > 2 else 29)
    elif cmd == 'batch': batch(int(sys.argv[2]))
    elif cmd == 'second': second(sys.argv[2] if len(sys.argv) > 2 else 'c')
    elif cmd == 'emph': emph(int(sys.argv[2]) if len(sys.argv) > 2 else 29)
    elif cmd == 'pilot': sys.exit('the v1 pilot (p1) is in sheets.py.bak.20261129-p1')

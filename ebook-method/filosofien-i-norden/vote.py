#!/usr/bin/env python3
"""vote.py (2026-11-29; v2 the same day, after pilot p1) -- three-way word vote for Aall, Filosofien i Norden: Project
Runeberg's OCR (RB, the base text), Nasjonalbiblioteket's ALTO (NB, with word boxes) and tesseract nor+dan (TS, ocr.sh).
All three are machine readings of the SAME NB images by three different engines.  Nothing here reads the print: it
decides what a reader must look at.

    python3 ebook-method/filosofien-i-norden/vote.py [FIRST LAST]      PDF pages (default 11-373: the body text)
      -> .parts/vote/tokens.tsv   every RB token: id, pdf, zone, line, rb, nb, ts, class, box, boxkind, sc, box2, ls, txt
         .parts/vote/summary.txt  counts by class
    Needs the page images in pagemap.IMG (/tmp/aall/img; ocr.sh extracts them) for the letterspacing and small-capitals
    measurements; without them those two columns are 0.

Classes (a token is ACCEPTED only in ACCEPT; `txt` is the accepted reading, = RB except where a rule says otherwise):
  agree        RB = NB = TS (exactly, case and attached punctuation included)
  maj-ts / maj-nb  RB = TS or RB = NB exactly (the other reading differs)
  sv-shared    RB has ä/ö/Ä/Ö/ü where NB and TS have å/ø/a/o/u/ii and are otherwise equal: the Danish/Norwegian language
               models' shared fault (Swedish quotations: ä→å, ö→ø; German ü→ii, pilot p1 „vorziiglich“); RB kept
  old1         the OLD-STYLE figure 1, which RB and NB read as i („iste“ for „1ste“, „(i791“; pilot p1): a token that is
               „iste“, or that becomes all figures when i→1 (and g→9) and so equals NB or TS; txt = the figure reading
  equiv, division, mark, turn   as in v1 (glyph-equivalence; a line-end division RB keeps with its hyphen; RB's glued
               note mark against TS's ! 1 l ) * or NB's dropped mark; a division over the page turn)
  OPEN classes (to the image):  pieces  RB pieces joined to match TS that do NOT measure as letterspaced;  two-against  NB = TS ≠ RB (pilot: only 4/6 right: NOT a rule);  split  all three differ;
               alone  neither NB nor TS has an aligned token;  notemark  RB's token ends in a digit glued to a word
               (a note mark?) and the others differ
Pieces: where RB breaks a word into pieces that TS reads whole (a LETTERSPACED word: „Det erm in er in gstan ken“ for
„Determineringstanken“), the pieces are joined into one token first (rb = the pieces joined; NOTE: the draft must use
txt/rb, not the Runeberg line).

Boxes.  A token aligned to an NB word has that word's box ('exact').  Otherwise it is placed by NB GEOMETRY, never by
counting words (v1's fault, pilot p1: RB and NB disagree on the number of lines on 75 of 363 pages, and a letterspaced
word is several words to RB): its Runeberg line is mapped to the NB line its aligned neighbours sit in, and the box is the
gap between the nearest aligned neighbours on that line ('gap'), or that line's free end ('gap-end'); 'interp' only where
the line has no aligned word.  A word divided at a line end has a SECOND box (box2): Runeberg puts the whole word at the start of
the second line, so box2 is the first part, at the end of the line before (pilot p1: two crops showed only one half).  A note-mark token's box is widened to take in the superscript.

ls (letterspacing): the token's NB box(es) measured in the page image: the median white gap between letters, against the
page's median letter gap (pilot: 2-6 px normal, 10-14 px letterspaced at 400 dpi).  sc (small capitals), a bit set: 1 where TS sets
capitals of two sizes or all capitals (LunDBOrG; v1's test, 3/3 in pilot p1), 4 where NB has all capitals, 2 where the
GEOMETRIC test fires (the letters after
the second have no ascenders although the word has b d f h k l there (t is too short to tell): small capitals reach only about the x-height), 3 both.
Running heads and bare folios are dropped from all three by pagemap.HEAD.  Zone 'note' = Runeberg lines from the first
line that opens "N<TAB>" (a footnote) to the page end."""
import os, re, sys, difflib, statistics, collections as C, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, runeberg
try:
    import numpy as np; from PIL import Image
except ImportError: np = None
K = pm.DPI / 254
def low(w): return re.sub(r'[^\wæøåäöüé]', '', w.lower())
SIG = r'(?i)vid\.?\s*-?\s*sel[sk]|^\W*[\dIilO°]*\W*h\.?\s*-?\s*f\.?\s*k[l1i]\.?\W*$|^\W*[°\dIilOoS]{1,3}\W+[I1l][9g°]\S{1,3}\W*$'
def headline(s, i, n):
    """a running head or bare folio (pagemap.HEAD), the even pages' „H.-F. Kl.“ that Runeberg may set as a line of its
    own, or the printer's SIGNATURE at the foot of every 16th page („Vid.-Selsk. Skrifter. II. H.-F. Kl. 1918. No. 1.  1“,
    garbled by NB as „°S I9°3•“): none of them text"""
    return (i < 3 or i >= n - 2) and (re.match(pm.HEAD, s.strip()) or re.search(SIG, s.strip()))
def rb_tokens(n):
    L = [l for l in runeberg.text(n).split('\n')]
    ne = [i for i, l in enumerate(L) if l.strip()]
    out, zone, lo = [], 'body', 0
    for k, i in enumerate(ne):
        l = L[i]
        if headline(l, k, len(ne)): continue
        if re.match(r'^\s*(\d{1,2}|\*)\t', l): zone = 'note'
        ws = l.replace('\t', ' ').split()
        for j, w in enumerate(ws): out.append(dict(w=w, line=i, zone=zone, lo=lo, wo=j, nw=len(ws), pieces=1))
        lo += 1
    return out
def nb_tokens(n):
    """NB's words, a word divided at a line end joined (div = letters before the turn, box2 = the second part's box);
    also NB lines: a list of [box,...] per printed line, and each line's extent."""
    r = ET.parse(os.path.join(pm.PARTS, 'alto', '%04d.xml' % n)).getroot(); lines = []
    for ln in r.iter():
        if not ln.tag.endswith('TextLine'): continue
        ws = [e for e in ln if e.tag.endswith('String') and (e.get('CONTENT') or '').strip()]
        if ws: lines.append((ws, any(x.tag.endswith('HYP') for x in ln)))
    out = []; carry = None; NBL = []
    for k, (ws, hyp) in enumerate(lines):
        if headline(' '.join(e.get('CONTENT') for e in ws), k, len(lines)): continue
        bl = []; li = len(NBL)
        for j, e in enumerate(ws):
            b = [float(e.get(a)) * K for a in ('HPOS', 'VPOS', 'WIDTH', 'HEIGHT')]
            box = (b[0], b[1], b[0] + b[2], b[1] + b[3]); bl.append(box)
            t = dict(w=e.get('CONTENT'), box=box, ln=li)
            if carry is not None and j == 0:                  # second half of a word divided at the line end
                carry['div'] = len(carry['w']); carry['w'] += t['w']; carry['box2'] = box; carry = None; continue
            out.append(t)
            if hyp and j == len(ws) - 1:
                if t['w'].endswith('-'): t['w'] = t['w'][:-1]
                carry = t
        NBL.append(bl)
    return out, NBL
def ts_tokens(n):
    f = os.path.join(pm.PARTS, 'ocr', '%04d.txt' % n)
    if not os.path.exists(f): return []
    L = [l for l in open(f, encoding='utf-8').read().split('\n') if l.strip()]
    s = '\n'.join(l for k, l in enumerate(L) if not headline(l, k, len(L)))
    s = re.sub(r'(\w)[-¬]\s*\n\s*(\w)', r'\1\2', s)          # tesseract keeps line-end divisions: join them
    return [dict(w=w) for w in s.split() if w != '|']
def align(a, b):
    m = {}
    for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [low(x['w']) for x in a], [low(x['w']) for x in b],
                                                     autojunk=False).get_opcodes():
        if t == 'equal' or (t == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): m[i1 + k] = j1 + k
    return m
LEX = None
def lexicon():
    """words all three readings agree on, over the body (built once from tokens-lex.tsv, cached by vote.py)"""
    global LEX
    if LEX is None:
        f = os.path.join(pm.PARTS, 'vote', 'lexicon.txt')
        LEX = set(open(f, encoding='utf-8').read().split()) if os.path.exists(f) else set()
    return LEX
def join_pieces(R, T):
    """RB breaks a letterspaced word into pieces: where 2+ RB tokens on one line join to what 1 TS token reads, make them
    one token.  Three cases:
      A  RB spelt the word out letter by letter („i d e n t i t e t s 1 æ r e.“, „D e t“, „fø r t“): >= 3 pieces, 60 %
         of them single letters, no piece an abbreviation („S. K. s“) or a number, the join within 80 % of TS's word
         (the best such run); ls is set (letterspaced).  Two-piece cases („forfatte r“) are left to the readers
      B  pieces of letters whose join equals TS's word exactly, where some piece is no word (not in the lexicon of
         unanimous readings): TS also GLUES words („attiltvinge“, „frahegelianisme“), and those must stay apart
      C  a range RB sets with spaces round the dash („1878 — 79“) that TS reads without („1878—79“)"""
    out = []; i = 0; sm = difflib.SequenceMatcher(None, [low(x['w']) for x in R], [low(x['w']) for x in T], autojunk=False)
    merge = {}; how = {}
    for t, i1, i2, j1, j2 in sm.get_opcodes():
        if t not in ('replace', 'delete') or i2 - i1 < 2: continue
        J = range(max(0, j1 - 1), min(len(T), j2 + 1))
        for a in range(i1, i2 - 1):
            if a in merge: continue
            best = None
            for b in range(a + 1, min(i2, a + 25)):
                if R[b]['line'] != R[a]['line'] or b in merge: break
                ps = [R[k]['w'] for k in range(a, b + 1)]; s = ''.join(low(p) for p in ps); raw = ''.join(ps)
                for j in J:
                    tw = low(T[j]['w'])
                    if len(tw) < 3: continue
                    one = sum(len(low(p)) == 1 for p in ps)
                    plain = all(re.fullmatch(r'(?:[^\W\d_]|1)+' + (r'\W*' if k == len(ps) - 1 else ''), p)
                                for k, p in enumerate(ps))              # letters (1 for l); punctuation only at the end
                    if len(ps) >= 3 and one >= 0.6 * len(ps) and plain and re.search(r'[^\W\d_]', s):
                        q = difflib.SequenceMatcher(None, s, tw).ratio()
                        if q >= 0.8 and abs(len(s) - len(tw)) <= 2 and (best is None or q > best[0]): best = (q, b, 'A')
                    elif s == tw and plain and any(low(p) not in lexicon() for p in ps):
                        if best is None or best[0] < 1: best = (1.0, b, 'B')
                    elif re.fullmatch(r'\(?\d+—\d+\W*', raw) and raw == T[j]['w']:
                        best = (1.0, b, 'C')
            if best:
                for k in range(a, best[1] + 1): merge[k] = a
                how[a] = best[2]
    while i < len(R):
        if i in merge and merge[i] == i:
            k = i
            while k + 1 < len(R) and merge.get(k + 1) == i: k += 1
            x = dict(R[i]); x['w'] = ''.join(R[q]['w'] for q in range(i, k + 1)); x['pieces'] = k - i + 1
            x['spelt'] = how[i] == 'A'; x['range'] = how[i] == 'C'; out.append(x); i = k + 1
        else: out.append(R[i]); i += 1
    return out
SV = [str.maketrans({'ä': 'å', 'ö': 'ø', 'Ä': 'Å', 'Ö': 'Ø', 'ü': 'u'}), str.maketrans({'ä': 'a', 'ö': 'o', 'Ä': 'A', 'Ö': 'O', 'ü': 'u'}),
      str.maketrans({'ä': 'å', 'ö': 'ø', 'Ä': 'Å', 'Ö': 'Ø', 'ü': 'ii'}), str.maketrans({'ä': 'a', 'ö': 'o', 'Ä': 'A', 'Ö': 'O', 'ü': 'ii'})]
QQ = str.maketrans({'’': "'", '‘': "'", '`': "'", '”': '"', '“': '"', '″': '"'})
def key(w, who):
    """what a reading's glyph choices can be trusted for: RB's curly apostrophe = a straight one; TS sets < > for « »;
    NB's guillemet DIRECTION is unreliable (it reads the opening » as «), so NB guillemets match either direction"""
    if w is None: return None
    w = w.translate(QQ)
    if who == 'ts': w = w.replace('<', '«').replace('>', '»')
    if who == 'nb': w = w.replace('»', '«')
    return w
def old1(r, a, t):
    """the old-style figure 1 read as i (and 9 as g): return the figure reading, or None"""
    if re.fullmatch(r'\W*iste\W*', r): return r.replace('iste', '1ste')
    if re.search(r'\d', r) and re.search(r'[ig]', r) and re.fullmatch(r'\W*[\dig]+\W*', r):
        f = re.sub(r'[ig]', lambda m: '1' if m.group() == 'i' else '9', r)
        if f in (a, t) or re.sub(r'\W', '', f) in (re.sub(r'\W', '', a or '#'), re.sub(r'\W', '', t or '#')): return f
    return None
def classify(r, a, t, adiv=None):
    """-> (class, accepted reading or None)"""
    f = old1(r, a, t)
    if f: return 'old1', f
    if a == r and t == r: return 'agree', r
    if t == r: return 'maj-ts', r
    if a == r: return 'maj-nb', r
    if re.search('[äöÄÖü]', r) and a is not None and a == t and a in [r.translate(x) for x in SV]: return 'sv-shared', r
    if re.search(r'[^\W\d_]{2,}\d$', r) and (a is None or not re.search(r'\d$', a)): return 'notemark', None
    kr, ka, kt = key(r, 'rb'), key(a, 'nb'), key(t, 'ts')
    if kt == kr or (ka is not None and ka == key(r, 'rb').replace('»', '«')): return 'equiv', r
    if adiv and '-' in r and a and '-' not in a:
        h = r.index('-')
        if h == adiv and r.replace('-', '', 1) in (a, t): return 'division', r
    m = re.fullmatch(r'(.*[^\W\d_])(\d)([^\w]*)', r)
    if m and ((t and re.fullmatch(re.escape(m.group(1)) + r'[!1l)*\'"]?' + re.escape(m.group(3)), t)) or
              (a and a == m.group(1) + m.group(3))): return 'mark', r
    if a is not None and a == t: return 'two-against', None
    if a is None and t is None: return 'alone', None
    return 'split', None
# ---- image measurements ----
IMC = {}
def image(n):
    if np is None: return None
    if n not in IMC:
        f = os.path.join(pm.IMG, '%04d.jpg' % n)
        IMC.clear(); IMC[n] = (np.asarray(Image.open(f).convert('L')) < 140) if os.path.exists(f) else None
    return IMC[n]
def gaps(ink, box):
    x0, y0, x1, y1 = [int(v) for v in box]
    a = ink[max(0, y0):y1, max(0, x0):x1]
    if a.size == 0: return []
    col = a.sum(0) > 0; idx = np.where(col)[0]
    if len(idx) < 2: return []
    out = []; r = 0
    for v in col[idx[0]:idx[-1] + 1]:
        if not v: r += 1
        elif r: out.append(r); r = 0
    return out
def smallcaps_geom(ink, box, w):
    """letters after the first reach only ~x-height though the word has an ascender letter there: small capitals?"""
    s = re.sub(r'[^\w]', '', w)
    if len(s) < 4 or not s[0].isupper() or not re.search('[bdfhkl]', s[2:]) or re.search(r'\d', s): return False
    x0, y0, x1, y1 = [int(v) for v in box]; a = ink[max(0, y0):y1, max(0, x0):x1]
    if a.size == 0 or a.shape[0] < 20 or a.sum() == 0: return False
    rows = a.sum(1); base = max(i for i, v in enumerate(rows) if v >= 0.3 * rows.max())   # baseline
    top = min(i for i, v in enumerate(rows) if v > 0)                                     # top of the capital/ascenders
    lead = int(a.shape[1] * 1.0 / len(s)) + 2                                             # skip the first letter
    rest = a[:, lead:]; rr = rest.sum(1); rtop = min((i for i, v in enumerate(rr) if v > 1), default=top)
    H = base - top
    return H > 15 and (base - rtop) < 0.80 * H
def page(n):
    R, (A, NBL), T = rb_tokens(n), nb_tokens(n), ts_tokens(n)
    R = join_pieces(R, T)
    ma, mt = align(R, A), align(R, T); rows = []
    ink = image(n)
    # page's normal letter gap, for the letterspacing test
    G = []
    if ink is not None:
        for x in A[::3]:
            if len(re.findall(r'[^\W\d_]', x['w'])) >= 4: G += gaps(ink, x['box'])
    g0 = statistics.median(G) if G else 4
    # Runeberg line -> NB line, by the aligned words in it
    vote = C.defaultdict(C.Counter)
    for i, j in ma.items(): vote[R[i]['lo']][A[j]['ln']] += 1
    lmap = {lo: c.most_common(1)[0][0] for lo, c in vote.items()}
    def lext(li):
        bl = NBL[li]; return (min(b[0] for b in bl), min(b[1] for b in bl), max(b[2] for b in bl), max(b[3] for b in bl))
    idx = sorted(ma)
    for i, x in enumerate(R):
        a = A[ma[i]]['w'] if i in ma else None; t = T[mt[i]]['w'] if i in mt else None
        cls, txt = classify(x['w'], a, t, A[ma[i]].get('div') if i in ma else None)
        box2 = None
        if i in ma and (A[ma[i]]['ln'] == lmap.get(x['lo']) or (A[ma[i]].get('div') and A[ma[i]]['ln'] + 1 == lmap.get(x['lo']))):
            box, kind = A[ma[i]]['box'], 'exact'; box2 = A[ma[i]].get('box2')
        elif x['lo'] in lmap:
            li = lmap[x['lo']]; ex = lext(li)
            same = [k for k in idx if R[k]['lo'] == x['lo'] and A[ma[k]]['ln'] == li]
            p = max([k for k in same if k < i], default=None); q = min([k for k in same if k > i], default=None)
            bx0 = A[ma[p]]['box'][2] + 4 if p is not None else ex[0] - 4
            bx1 = A[ma[q]]['box'][0] - 4 if q is not None else ex[2] + 4
            kind = 'gap' if p is not None and q is not None else 'gap-end'
            if bx1 - bx0 < 40:                               # too thin: take in the neighbours
                bx0 = A[ma[p]]['box'][0] if p is not None else ex[0]; bx1 = A[ma[q]]['box'][2] if q is not None else ex[2]
                kind += '-wide'
            box = (bx0, ex[1], bx1, ex[3])
            if '-' in x['w'].strip('-') and x['wo'] == 0 and li > 0:
                box2 = NBL[li - 1][-1]       # divided at a line end: RB moves the whole word to the SECOND line (with its
                                             # hyphen), so the first part is the last word of the line before
        else:
            p = max([k for k in idx if k < i], default=None); q = min([k for k in idx if k > i], default=None)
            bp = A[ma[p]]['box'] if p is not None else None; bq = A[ma[q]]['box'] if q is not None else None
            if bp and bq: box = (min(bp[0], bq[0]), min(bp[1], bq[1]), max(bp[2], bq[2]), max(bp[3], bq[3]))
            else: box = bp or bq or (0, 0, 0, 0)
            kind = 'interp'
        if cls in ('notemark', 'mark') or re.search(r'[^\W\d_]\d', x['w']):
            h = box[3] - box[1]; box = (box[0], box[1] - int(0.3 * h), box[2] + int(0.6 * h), box[3])
        ls = 0; sc = 0
        if ink is not None and kind != 'interp' and box[2] > box[0]:
            nl = len(re.findall(r'[^\W\d_]', x['w']))
            gg = gaps(ink, box) if kind == 'exact' or x['pieces'] > 1 else []
            if nl >= 2 and len(gg) >= min(2, nl - 1) and statistics.median(gg) >= max(7, 2.2 * g0): ls = 1
            if kind == 'exact' and smallcaps_geom(ink, box, x['w']): sc |= 2
        if x.get('spelt'): ls = 1
        rl, tl = re.sub(r'[\W\d_]', '', x['w']), re.sub(r'[\W\d_]', '', t or '')
        if len(rl) > 2 and tl.lower() == rl.lower() and rl[0].isupper() and sum(c.isupper() for c in tl[1:]) >= 2 and not rl.isupper():
            sc |= 1
        al = re.sub(r'[\W\d_]', '', a or '')
        if len(rl) > 2 and al.isupper() and al.lower() == rl.lower() and not rl.isupper(): sc |= 4
        rows.append(dict(id='%04d-%03d' % (n, i), pdf=n, zone=x['zone'], line=x['line'], rb=x['w'], nb=a or '', ts=t or '',
                         cls=cls, box=','.join('%d' % v for v in box), kind=kind, sc=sc,
                         box2=','.join('%d' % v for v in box2) if box2 else '', ls=ls, txt=txt if txt is not None else '',
                         pieces=x['pieces'], range=x.get('range', False)))
    for r in rows:                                     # pieces that do not measure as letterspaced: TS glued words?
        if r['pieces'] > 1 and not r['ls'] and not r['range'] and r['cls'] in ACCEPT: r['cls'], r['txt'] = 'pieces', ''
    for k in range(1, len(rows) - 1):                 # a one-letter word between two letterspaced words
        if not rows[k]['ls'] and rows[k - 1]['ls'] and rows[k + 1]['ls'] and len(low(rows[k]['rb'])) <= 2: rows[k]['ls'] = 2
    body = [r for r in rows if r['zone'] == 'body']
    if body and body[-1]['rb'].endswith('-') and body[-1]['cls'] not in ('agree', 'maj-ts', 'maj-nb'):
        body[-1]['cls'] = 'turn'; body[-1]['txt'] = body[-1]['rb']   # a word divided over the page turn: the draft joins it
    return rows
ACCEPT = ('agree', 'maj-ts', 'maj-nb', 'sv-shared', 'old1', 'equiv', 'division', 'mark', 'turn')
COLS = ('id', 'pdf', 'zone', 'line', 'rb', 'nb', 'ts', 'cls', 'box', 'kind', 'sc', 'box2', 'ls', 'txt', 'pieces')
HEAD = 'id\tpdf\tzone\tline\trb\tnb\tts\tclass\tbox\tboxkind\tsc\tbox2\tls\ttxt\tpieces\n'
if __name__ == '__main__':
    a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (11, 373)
    lf = os.path.join(pm.PARTS, 'vote', 'lexicon.txt')
    if not os.path.exists(lf):                         # the lexicon: unanimous words, from a first pass without it
        W = C.Counter()
        for n in range(11, 374):
            R, (A, _), T = rb_tokens(n), nb_tokens(n), ts_tokens(n); ma, mt = align(R, A), align(R, T)
            for i, x in enumerate(R):
                if i in ma and i in mt and A[ma[i]]['w'] == x['w'] == T[mt[i]]['w']: W[low(x['w'])] += 1
        open(lf, 'w', encoding='utf-8').write('\n'.join(sorted(w for w, c in W.items() if w)) + '\n')
    out = os.path.join(pm.PARTS, 'vote'); os.makedirs(out, exist_ok=True); cnt = C.Counter(); zc = C.Counter(); N = 0
    SC = C.Counter(); LS = 0; KIND = C.Counter()
    with open(os.path.join(out, 'tokens.tsv'), 'w', encoding='utf-8') as f:
        f.write(HEAD)
        for n in range(a, b + 1):
            for r in page(n):
                N += 1; SC[r['sc']] += 1; LS += r['ls'] > 0; cnt[r['cls']] += 1; zc[(r['zone'], r['cls'] in ACCEPT)] += 1
                if r['cls'] not in ACCEPT: KIND[r['kind'].split('-')[0]] += 1
                f.write('\t'.join(str(r[k]) for k in COLS) + '\n')
    s = ['%d tokens, PDF %d-%d' % (N, a, b)] + ['  %-12s %7d  %5.2f %%' % (k, v, 100 * v / N) for k, v in cnt.most_common()]
    s += ['  small capitals (any signal): %d; TS %d, NB %d, geometry %d' % (sum(v for k, v in SC.items() if k),
          sum(v for k, v in SC.items() if k & 1), sum(v for k, v in SC.items() if k & 4), sum(v for k, v in SC.items() if k & 2)),
          '  letterspaced: %d' % LS]
    s += ['  zone %-5s %s: %d' % (z, 'accepted' if ok else 'OPEN', v) for (z, ok), v in sorted(zc.items())]
    s += ['  OPEN tokens by box kind: ' + ', '.join('%s %d' % kv for kv in KIND.most_common())]
    open(os.path.join(out, 'summary.txt'), 'w').write('\n'.join(s) + '\n'); print('\n'.join(s))

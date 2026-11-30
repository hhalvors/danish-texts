#!/usr/bin/env python3
"""line4.py (2026-11-29) -- a FOURTH machine reading, of only the lines that hold an OPEN token of vote.py, for Aall,
Filosofien i Norden: tesseract tessdata_BEST (LSTM) on a crop of the printed line (two lines where the word is divided
at a line end), with Swedish and German models beside Norwegian and Danish (TS, the third reading, is tessdata_fast
nor+dan on the whole page: its language models turn ä into å and ü into ii).  Not independent of TS (the same engine
family), so every rule that rests on it is AUDITED at the image before it is trusted (sheets.py).

    python3 ebook-method/filosofien-i-norden/line4.py run [SECONDS]   read lines not yet read (resumable; stops starting
                                                                       new lines after SECONDS; the Cowork shell allows 180)
    python3 ebook-method/filosofien-i-norden/line4.py status
  -> .parts/ocr4/NNNN-Y0-Y1.txt    the crop's text, keyed by page and crop band (so tokens in the same line share one
                                    reading, and a re-run of vote.py, which may renumber tokens, does not orphan them)
Language data: $TD4 (default /tmp/aall4/tdbest: nor dan swe deu from github.com/tesseract-ocr/tessdata_best).
Measured on the 40 pilot p1 crops: nor+dan = nor+dan+swe+deu (16/40 right; swe/deu do NOT cure ü→ii, ä→å) and 2x
slower; whole line beats a window (16 vs 14).  ~1.4 s a line on 4 cores."""
import os, sys, csv, time, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, vote
from PIL import Image
TD = os.environ.get('TD4', '/tmp/aall4/tdbest'); OUT = os.path.join(pm.PARTS, 'ocr4')
SCALE = float(os.environ.get('SCALE4', '1')); LANGS = os.environ.get('LANGS4', 'nor+dan'); WIN = float(os.environ.get('WIN4', '1e9'))
def rows():
    return list(csv.DictReader(open(os.path.join(pm.PARTS, 'vote', 'tokens.tsv'), encoding='utf-8'), delimiter='\t',
                               quoting=csv.QUOTE_NONE))
def band(r, NBL):
    """the crop: the NB line(s) the token's box (and box2) sit in, the whole text block wide"""
    boxes = [tuple(map(float, r['box'].split(',')))] + ([tuple(map(float, r['box2'].split(',')))] if r['box2'] else [])
    ys = []
    for b in boxes:
        best = max(NBL, key=lambda bl: min(b[3], max(x[3] for x in bl)) - max(b[1], min(x[1] for x in bl)))
        ys += [min(x[1] for x in best), max(x[3] for x in best)]
    xs = [x for bl in NBL for b in bl for x in (b[0], b[2])]; X0, X1 = min(xs) - 30, max(xs) + 30
    if len(boxes) == 1:                     # WIN4=450 reads a window of ~3 words either side: 1.5x faster, but worse (p1: 14 vs 16 of 40)
        X0, X1 = max(X0, boxes[0][0] - WIN), min(X1, boxes[0][2] + WIN)
    return int(X0), int(min(ys)) - 14, int(X1), int(max(ys)) + 14, len(boxes)
def fname(n, b): return os.path.join(OUT, '%04d-%d-%d.txt' % (n, b[1], b[3]))
def read(job):
    r, crop, nl, out = job
    with tempfile.TemporaryDirectory(dir=os.environ.get('TMP4', '/tmp/aall4')) as d:
        f = os.path.join(d, 'l.png'); crop.save(f)
        p = subprocess.run(['tesseract', f, 'stdout', '-l', LANGS, '--psm', '7' if nl == 1 else '6'],
                           capture_output=True, text=True, env=dict(os.environ, TESSDATA_PREFIX=TD, OMP_THREAD_LIMIT='1'))
    open(out + '.part', 'w', encoding='utf-8').write(p.stdout); os.replace(out + '.part', out)
def run(lim, ids=None):
    os.makedirs(OUT, exist_ok=True); T0 = time.time(); R = rows()
    todo = [r for r in R if (r['class'] not in vote.ACCEPT if ids is None else r['id'] in ids)]
    bypage = {}
    for r in todo: bypage.setdefault(int(r['pdf']), []).append(r)
    done = 0
    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        for n, rs in sorted(bypage.items()):
            if time.time() - T0 > lim: break
            _, NBL = vote.nb_tokens(n); im = None; jobs = []; seen = set()
            for r in rs:
                x0, y0, x1, y1, nl = b = band(r, NBL); f = fname(n, b)
                if f in seen or os.path.exists(f): continue
                seen.add(f)
                if im is None: im = Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('L')
                c = im.crop((max(0, x0), max(0, y0), x1, y1))
                if SCALE != 1: c = c.resize((int(c.width * SCALE), int(c.height * SCALE)), Image.LANCZOS)
                jobs.append((r, c, nl, f))
            list(ex.map(read, jobs)); done += len(jobs)
    print('%d crops read this call; %s' % (done, 'all done' if time.time() - T0 <= lim else 'time up: run again'))
NBC = {}
def path4(r):
    n = int(r['pdf'])
    if n not in NBC: NBC.clear(); NBC[n] = vote.nb_tokens(n)[1]
    return fname(n, band(r, NBC[n]))
def token4(r, page_rows, text):
    """the fourth reading of token r: align the crop's words with the Runeberg tokens of r's line (and the next line,
    for a divided word) and take the word aligned with r"""
    ln = int(r['line']); lines = sorted(set(int(x['line']) for x in page_rows))
    nxt = [l for l in lines if l > ln][:1]
    rs = [x for x in page_rows if int(x['line']) == ln or (r['box2'] and int(x['line']) in nxt)]
    import re as _re
    s = _re.sub(r'(\w)[-¬]\s*\n\s*(\w)', r'\1\2', text.strip())
    T = [dict(w=w) for w in s.split() if w != '|']
    m = vote.align([dict(w=x['rb']) for x in rs], T)
    k = [i for i, x in enumerate(rs) if x['id'] == r['id']]
    return T[m[k[0]]]['w'] if k and k[0] in m else ''

if __name__ == '__main__':
    if sys.argv[1] == 'run': run(float(sys.argv[2]) if len(sys.argv) > 2 else 1e9)
    elif sys.argv[1] == 'status':
        R = rows(); o = [r for r in R if r['class'] not in vote.ACCEPT]
        print(len(o), 'open tokens;', sum(os.path.exists(path4(r)) for r in o), 'read')

#!/usr/bin/env python3
"""ebook-method/filosofien-i-norden/pagecheck.py (2026-11-30; adapted from ebook-method/formel-logik/pagecheck.py) -- the
SAMPLED PAGE CHECK of Aall, Filosofien i Norden: whole printed pages, chosen at random (seeded) and three pages chosen for
their open marks (139, 155, 325), are transcribed BLIND at the image by readers who see no transcription
(PAGECHECK-BRIEF.md); the readings are compared word by word with transcription.tex, every difference decided by hand
(column 1 of diffs.tsv: T reader slip, E word error, P punctuation, M emphasis/markup, C planted control), and the random
pages give the error rate with a 95 % upper bound.  Images: NB's 400-dpi canvases (pagemap.IMG), cut at NB's ALTO lines.
    python3 ebook-method/filosofien-i-norden/pagecheck.py sample      -> .parts/pagecheck/sample.tsv (4 random + 139 155 325)
    python3 ebook-method/filosofien-i-norden/pagecheck.py sheets      -> .render/aall-pc-NN.png + sheets.tsv
    python3 ebook-method/filosofien-i-norden/pagecheck.py selftest    the transcription read back gives 0 differences, and
                                                                       injected faults all show
    python3 ebook-method/filosofien-i-norden/pagecheck.py compare READING...  -> .parts/pagecheck/diffs.tsv
    python3 ebook-method/filosofien-i-norden/pagecheck.py rate        -> the error rate (random pages only)
READINGS: one printed line per line, each page opened by `=== p. N`.  Footnotes: the transcription's \\footnote[k]{X} is
compared as the mark ⁎ at its word and „⁎ X“ at the page foot; the reader writes `^1` at the word and `NOTE ^1 ...`."""
import os, re, sys, random, subprocess, difflib, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as C
B = C.BOOK; PC = os.path.join(B, '.parts', 'pagecheck'); OUT = os.path.join(B, '.render'); os.makedirs(PC, exist_ok=True)
TEXF = os.path.join(B, 'transcription.tex'); TITLE_PDF = None
STRATA = [(1, 120), (121, 240), (241, 363)]; EXCLUDE = {6, 139, 155, 216, 316, 325}; CHOSEN = [139, 155, 325]
RANDOM_N = 4
cmd = sys.argv[1] if len(sys.argv) > 1 else ''
SUF = ''; PCTAG = 'pc'
def pdf_of(p): return TITLE_PDF if p == 0 else C.pdfpage(p)

def sample(n=RANDOM_N, seed=20261130):
    rnd = random.Random(seed); per = [n // len(STRATA) + (1 if i < n % len(STRATA) else 0) for i in range(len(STRATA))]
    pages = []
    for (a, b), k in zip(STRATA, per): pages += sorted(rnd.sample([p for p in range(a, b + 1) if p not in EXCLUDE], k))
    pages = pages + CHOSEN                          # aall: three pages chosen for their marks, not counted in the rate
    with open(os.path.join(PC, f'sample{SUF}.tsv'), 'w') as fh:
        fh.write(f'# seed {seed}, {n} pages stratified over {STRATA} + the chosen pages {CHOSEN} (not in the rate)\n')
        for p in pages: fh.write(f'{p}\n')
    return pages
def read_sample(): return [int(l) for l in open(os.path.join(PC, f'sample{SUF}.tsv')) if l.strip() and not l.startswith('#')]

def alto_lines(pdf):
    import xml.etree.ElementTree as ET
    r = ET.parse(os.path.join(C.PARTS, 'alto', '%04d.xml' % pdf)).getroot(); K = C.DPI / 254; L = []
    tg = lambda e: e.tag.rsplit('}', 1)[-1]
    for ln in r.iter():
        if tg(ln) == 'TextLine' and any(tg(e) == 'String' for e in ln):
            x, y, w, h = [float(ln.get(k)) * K for k in ('HPOS', 'VPOS', 'WIDTH', 'HEIGHT')]; L.append((x, y, x + w, y + h))
    return sorted(L, key=lambda b: b[1])
def sheets():
    from PIL import Image, ImageDraw, ImageFont
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    except OSError: font = ImageFont.load_default()
    W = 1560; MAXH = 1440; rows = []; k_ = 0
    for p in read_sample():
        pdf = C.pdfpage(p); L = alto_lines(pdf); im = Image.open(os.path.join(C.IMG, '%04d.jpg' % pdf)).convert('RGB')
        xs = sorted(b[0] for b in L); xe = sorted(b[2] for b in L)
        x0 = max(0, xs[len(xs) // 20] - 40); x1 = min(im.width, xe[-len(xe) // 20 - 1] + 40); sc = W / (x1 - x0)
        lim = MAXH / sc; cuts = [max(0, L[0][1] - 25)]; start = L[0][1]
        for i in range(1, len(L)):
            if L[i][3] + 20 - cuts[-1] > lim: cuts.append((L[i - 1][3] + L[i][1]) / 2)
        cuts.append(min(im.height, L[-1][3] + 25))
        for k, (y0, y1) in enumerate(zip(cuts, cuts[1:]), 1):
            c = im.crop((int(x0), int(y0), int(x1), int(y1))); c = c.resize((W, int(c.height * sc)), Image.LANCZOS)
            lab = Image.new('RGB', (W, 30), (235, 235, 235)); ImageDraw.Draw(lab).text((6, 3), f'p. {p}   strip {k} of {len(cuts) - 1}', fill=(0, 0, 0), font=font)
            sh = Image.new('RGB', (W, c.height + 32), 'white'); sh.paste(lab, (0, 0)); sh.paste(c, (0, 32))
            k_ += 1; name = f'aall-{PCTAG}-{k_:02d}.png'; sh.save(os.path.join(OUT, name)); rows.append(f'{name}\t{p}\t{k}')
    open(os.path.join(PC, f'sheets{SUF}.tsv'), 'w').write('\n'.join(rows) + '\n')
    print(k_, 'strips (one a sheet) in', OUT)

# ---------- comparison ----------
def tex_page(p):
    T = open(TEXF, encoding='utf-8').read()
    a = T.index(f'% --- p. {p} ---'); b = T.find(f'% --- p. {p + 1} ---')
    if b < 0: b = T.index('\\backmatter', a) if '\\backmatter' in T[a:] else T.index('\\end{document}', a)
    return plant(p, T[a:b])
PLANTED = os.path.join(PC, f'planted{SUF}.tsv')
def plant(p, t):
    """formel-logik (2026-10-29): TWO PLANTED CONTROL ERRORS per reader, put into the transcription copy that is compared
    (never into the file): a changed letter on p. 13, a dropped word on p. 44 (seeded).  A reader who reads the print shows
    both as differences; compare() marks them CONTROL.  PLANT=0 (environment) switches them off (selftest does)."""
    R_ = read_sample()[:RANDOM_N]; P1, P2 = R_[0], R_[2]     # aall: one planted error on a page of each reader
    if os.environ.get('PLANT', '1') == '0' or p not in (P1, P2): return t
    ws = [m for m in re.finditer(r'(?<![\\\w])[a-zæøå]{6,}(?![\w}])', t)]
    m = ws[len(ws) // 3]; w = m.group(0)
    if p == P1: new = w[:-1] + ('e' if w[-1] != 'e' else 'a'); kind = 'letter'
    else: new = ''; kind = 'word'
    with open(PLANTED, 'a' if os.path.exists(PLANTED) and p != P1 else 'w', encoding='utf-8') as fh: fh.write(f'{p}\t{kind}\t{w}\t{new}\n')
    return t[:m.start()] + new + t[m.end():]
def brace(s, i):
    d = 0
    for j in range(i, len(s)):
        d += {'{': 1, '}': -1}.get(s[j], 0)
        if d == 0: return j + 1
    return len(s)
def unwrap(x, cmd, f):                              # \cmd{...} (nested braces allowed) -> f(inner)
    while '\\' + cmd + '{' in x:
        i = x.index('\\' + cmd + '{'); j = brace(x, i + len(cmd) + 1)
        x = x[:i] + f(x[i + len(cmd) + 2:j - 1]) + x[j:]
    return x
def tex_to_stream(s):
    notes = []                                       # round 1: footnotes to the page foot, the mark at the word
    while '\\footnote[' in s:
        i = s.index('\\footnote['); k = int(s[i + 10]); j = brace(s, s.index('{', i))
        notes.append('⁎ ' + s[s.index('{', i) + 1:j - 1]); s = s[:i] + '⁎' + s[j:]
    if notes: s = s.rstrip('\n') + '\n' + '\n'.join(notes) + '\n'
    s = re.sub(r'\\(addcontentsline|markboth)\{[^{}]*\}\{[^{}]*\}(\{[^{}]*\})?', ' ', s)   # ledende-tanker: heading furniture
    s = re.sub(r'\\chapter\*\{([^{}]*)\}', r' \1 ', s); s = re.sub(r'\\(grouphead|chapterhead|chapterheadb)\{([^{}]*)\}\{([^{}]*)\}', r' \2 \3 ', s)
    s = re.sub(r'\\sectionhead\{([^{}]*)\}', r' \1 ', s); s = re.sub(r'\\textsuperscript\{(\d+)\}', r'^\1', s)
    # formel-logik: heads.py's heads, notatex.py's notation (math -> the readers' plain convention)
    for h_ in ('parthead', 'chaphead', 'sechead'): s = unwrap(s, h_, lambda x: ' ' + x + ' ')
    s = re.sub(r'\\begin\{petit\}|\\end\{petit\}|\\rule\{[^}]*\}\{[^}]*\}|\\noindent|\\medskip|\\bigskip|\\par\b', ' ', s)
    s = unwrap(s, 'spaced', lambda x: ' '.join('_' + w + '_' for w in x.split())); s = unwrap(s, 'textbf', lambda x: ' ' + x + ' ')
    s = s.replace('\\sim', '~').replace('\\div', '÷').replace('\\udel', '·|·').replace('$', ' ')
    s = re.sub(r'\\opage\{\w+\}', ' ', s); s = re.sub(r'\\begin\{(array|tabular)\}\{(?:[^{}]|\{[^{}]*\})*\}|\\end\{(array|tabular)\}|\\\[|\\\]|\\hline|\\cdashline\{[^{}]*\}|&', ' ', s)
    s = re.sub(r'(?m)^% --- p\. \d+ ---$', '', s); s = re.sub(r'\\setcounter\{footnote\}\{0\}%?', '', s); s = re.sub(r'\\opage\{\d+\}', '', s)
    s = re.sub(r'(?<!\\)%[^\n]*\n', lambda m: ' ' if 'PRINTED' in m.group(0) or 'Greek' in m.group(0) else '', s)   # a line-end % joins the word
    s = re.sub(r'(?<!\\)%[^\n]*$', '', s)
    s = s.replace(',{},', ',,')
    s = re.sub(r'\\anthsection\{([^{}]*)\}\s*\{([^{}]*)\}', r' \1 \2 ', s)
    s = unwrap(s, 'excerpthead', lambda x: ' ' + x.replace('\\\\', ' ') + ' ')
    s = re.sub(r'\\sectionrule|\\begin\{intro\}|\\end\{intro\}|\\begin\{quote\}|\\end\{quote\}|\\begin\{smallquote\}|\\end\{smallquote\}|\\clearpage|\\begin\{titlepage\}|\\begin\{center\}|\\end\{center\}|\\vspace\*?\{[^}]*\}|\\quad|\\,', ' ', s)
    s = re.sub(r'\\\\(\[[^\]]*\])?', ' ', s)
    s = unwrap(s, 'textsc', lambda x: ' '.join('<' + w + '>' for w in x.split()))
    s = unwrap(s, 'emph', lambda x: ' '.join('_' + w + '_' for w in x.split()))
    s = unwrap(s, 'textit', lambda x: ' '.join('*' + w.strip('_') + '*' if not w.startswith('_') else '_*' + w.strip('_') + '*_' for w in x.split()))
    s = re.sub(r'\{\\(Huge|huge|LARGE|Large|large|small|footnotesize)\s', '{', s)
    s = s.replace('\\dots{}', '...').replace('---', '—').replace('\\&', '&')
    s = re.sub(r'\\[a-zA-Z]+', ' ', s).replace('{', '').replace('}', '')
    return s
def tokens(x, emph=True):
    x = re.sub(r'\^\d{1,2}\)?', '⁎', x)                  # aall: a note mark ^1 (the reader's) = ⁎ (the transcription's)
    x = re.sub(r'<sc>(.*?)</sc>', lambda m: ' '.join('<' + w + '>' for w in m.group(1).split()), x, flags=re.S)
    x = re.sub(r'_=\s*\n\s*_', '', x)                # round 3: a letterspaced run closed and reopened at each line (`Sand_=` / `_heden`):
    x = re.sub(r'_\s*\n\s*_', ' ', x)                #   one run, the divided word joined (\w matches _, so the next line used to glue „Sand__heden“)
    x = re.sub(r'(\w)=\s*\n\s*', r'\1', x)            # a word divided at the line end (the reader writes =)
    x = re.sub(r'(?<![\w*])\*([^*\n]+?)\*(?![\w*])', lambda m: ' '.join('*' + w + '*' for w in m.group(1).split()), x)
    x = re.sub(r'(?<![\w_])_([^_\n]+?)_(?![\w_])', lambda m: ' '.join('_' + w + '_' for w in m.group(1).split()), x)
    x = x.replace('„', ' „ ').replace('“', ' “ ')
    toks = re.findall(r'⁎|<[^<>\s]+>|_\*[^\s]+?\*_|\*[^*\s]+\*|_[^_\s]+_|[\wæøåÆØÅéöüäÄÖÜßœ·\u0370-\u03ff\u1f00-\u1fff-]+|[^\s\w]', x)
    out = []
    for t in toks:
        flag = ''
        if t == '⁎': out.append((t, '')); continue
        if t.startswith('<'): t, flag = t[1:-1], 'c'
        if t.startswith('_*'): t, flag = t[2:-2], 'si'
        elif t.startswith('*') and len(t) > 2: t, flag = t[1:-1], 'i'
        elif t.startswith('_') and len(t) > 2: t, flag = t[1:-1], 's'
        for sub in re.findall(r'[\wæøåÆØÅéöüäÄÖÜßœ·\u0370-\u03ff\u1f00-\u1fff-]+|[^\s\w]', t) or [t]:
            out.append((sub.upper() if flag == 'c' else sub, flag if emph and re.match(r'\w', sub) else ''))
    return out
def read_stream(txt):
    txt = txt.replace('[?]', '')                       # formel-logik: the reader's uncertainty marks (decided at the image)
    L = [re.sub(r'^\s*NOTE\s+\^\d+\)?\s*', '⁎ ', l.rstrip()) for l in txt.split('\n') if l.strip() and not re.match(r'\s*(FOLIO|SIG|HEAD|RULE)\b', l)]
    out, open_ = [], False                             # formel-logik: an *italic run* written over several lines: closed and reopened per line
    for l in L:
        l = ('*' if open_ else '') + l
        n = len(re.findall(r'(?<!\S)\*|\*(?!\S)|\*', l))
        open_ = l.count('*') % 2 == 1
        out.append(l + ('*' if open_ else ''))
    x = '\n'.join(out)
    return re.sub(r'=\*\s*\n\s*\*', '', x)               # a divided word inside an italic run: joined
def witness_ctx(p, word):
    f = os.path.join(C.PARTS, 'ocr', '%04d.txt' % C.pdfpage(p))
    if not os.path.exists(f): return '-'
    txt = ' '.join(open(f, encoding='utf-8').read().split()); key = re.sub(r'\W', '', word.lower())[:6]
    i = txt.lower().find(key) if key else -1
    return 'tesseract: ' + (txt[max(0, i - 30):i + 40] if i >= 0 else '-')
def diff_page(p, reading):
    A, Bt = tokens(tex_to_stream(tex_page(p))), tokens(read_stream(reading)); rows = []
    sm = difflib.SequenceMatcher(None, [w.replace('-', '').upper() if f == 'c' else w.replace('-', '') for w, f in A],
                                 [w.replace('-', '').upper() if f == 'c' else w.replace('-', '') for w, f in Bt], autojunk=False)
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op == 'equal':
            for (w1, f1), (w2, f2) in zip(A[a0:a1], Bt[b0:b1]):
                if f1 != f2: rows.append(['?', str(p), 'EMPH', f'{w1}[{f1 or "-"}]', f'{w2}[{f2 or "-"}]', ''])
            continue
        ta = ' '.join(w for w, _ in A[a0:a1]); tb_ = ' '.join(w for w, _ in Bt[b0:b1])
        if ta.replace('-', '').replace(' ', '') == tb_.replace('-', '').replace(' ', '') or {ta, tb_} <= {'—', '-', ''}: continue
        ctx = ' '.join(w for w, _ in A[max(0, a0 - 5):a0]) + ' [' + ta + '] ' + ' '.join(w for w, _ in A[a1:a1 + 5])
        kind = 'PUNCT' if not re.search(r'\w', ta + tb_) else 'WORD'
        if os.path.exists(PLANTED) and any(q == str(p) and ((nw_ and nw_ == ta and ow == tb_) or (not nw_ and ta == '' and ow == tb_)) for q, k_, ow, nw_ in ((l.rstrip('\n').split('\t') + ['', '', '', ''])[:4] for l in open(PLANTED, encoding='utf-8') if l.strip())): kind = 'CONTROL'   # formel-logik: a planted error, found
        rows.append(['C' if kind == 'CONTROL' else '?', str(p), kind, ta, tb_, ctx + '  ||  ' + witness_ctx(p, (ta or tb_).split(' ')[0])])
    return rows, sum(1 for w, _ in Bt if re.match(r'\w', w))
def compare(*readfiles):
    R = '\n'.join(open(f, encoding='utf-8').read() for f in readfiles); pages = re.split(r'(?m)^=== p\. (\d+)\s*$', R)
    rows = []; stats = []
    for i in range(1, len(pages), 2):
        p = int(pages[i]); r_, n = diff_page(p, pages[i + 1]); rows += r_; stats.append((p, n))
    with open(os.path.join(PC, f'diffs{SUF}.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('#decision\tpage\tkind\ttranscription\treading\tcontext || OCR witness\n')
        for r in rows: fh.write('\t'.join(r) + '\n')
    open(os.path.join(PC, f'words{SUF}.tsv'), 'w').write(''.join(f'{p}\t{n}\n' for p, n in stats))
    from collections import Counter
    print(f'{len(stats)} pages, {sum(n for _, n in stats)} words read; differences:', dict(Counter(r[2] for r in rows)))
def as_reading(p):                                 # the transcription written back in the reader's notation
    s = tex_to_stream(tex_page(p))
    s = re.sub(r'<([^<>\s]+)>', r'<sc>\1</sc>', s)
    return s
def selftest():
    os.environ['PLANT'] = '0'; ok = True
    for p in read_sample():
        r_, n = diff_page(p, as_reading(p))
        print(f'p. {p}: read back {n} words, {len(r_)} differences' + ('' if not r_ else ' ' + str(r_[:3]))); ok &= not r_
    p = read_sample()[0]; t = as_reading(p); ws = t.split(); faults = 0
    i = next(k for k, w in enumerate(ws) if re.fullmatch(r'[a-zæøå]{5,}', w)); ws[i] = ws[i][:-1] + ('x' if ws[i][-1] != 'x' else 'y'); faults += 1   # a letter
    j = next(k for k, w in enumerate(ws) if k > i + 5 and re.fullmatch(r'[a-zæøå]{4,}', w)); del ws[j]; faults += 1                          # a word
    k = next(k for k, w in enumerate(ws) if k > j + 5 and w.endswith(',') and len(w) > 2); ws[k] = ws[k][:-1]; faults += 1                  # a comma
    it = [k for k, w in enumerate(ws) if w.startswith('*') and w.endswith('*')]
    if it: ws[it[0]] = ws[it[0]].strip('*'); faults += 1                                                                                    # an italic
    sp = [k for k, w in enumerate(ws) if k > k and re.fullmatch(r'[a-zæøå]{4,}', w)]
    m = next(k_ for k_, w in enumerate(ws) if k_ > k + 5 and re.fullmatch(r'[a-zæøå]{4,}', w)); ws[m] = '_' + ws[m] + '_'; faults += 1     # a letterspacing
    r_, n = diff_page(p, ' '.join(ws))
    print(f'injected {faults} faults on p. {p}: {len(r_)} differences found:'); [print('   ', r[2:5]) for r in r_]
    ok &= len(r_) == faults
    print('SELFTEST', 'PASSED' if ok else 'FAILED')
def rate():
    RP = {str(p) for p in read_sample()[:RANDOM_N]}           # aall: the rate from the random pages only
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(PC, f'diffs{SUF}.tsv'), encoding='utf-8') if not l.startswith('#')]
    allrows = rows; rows = [r for r in rows if r[1] in RP]
    words = sum(int(l.split('\t')[1]) for l in open(os.path.join(PC, f'words{SUF}.tsv')) if l.split('\t')[0] in RP)
    from collections import Counter
    c = Counter(r[0] for r in rows)
    def upper(k):
        lo, hi = 0.0, 50.0 + 3 * k
        for _ in range(60):
            mid = (lo + hi) / 2; cdf = sum(math.exp(-mid) * mid ** j / math.factorial(j) for j in range(k + 1))
            lo, hi = (mid, hi) if cdf > 0.05 else (lo, mid)
        return hi
    print(f'words read {words}; decisions {dict(c)}')
    for lab, k in (('word errors (E)', c.get('E', 0)), ('punctuation (P)', c.get('P', 0)), ('emphasis/markup (M)', c.get('M', 0))):
        print(f'  {lab}: {k} = {1000 * k / words:.2f} per 1000 words (95 % upper {1000 * upper(k) / words:.2f})')
    if c.get('?'): print('  UNDECIDED:', c['?'])
    print(f"  planted control errors found: {c.get('C', 0)} of 2 (formel-logik: a reader who misses one has not read that page closely)")
if cmd == 'sample-fixed-unused':                          # formel-logik (2026-10-29): four pages chosen by the main session
    open(os.path.join(PC, f'sample{SUF}.tsv'), 'w').write('# fixed 2026-10-29: the Forord (0 = PDF 10), a prose page (13), a page of notation (38), the Tillæg (44)\n0\n13\n38\n44\n'); print('sample: 0 13 38 44')
elif cmd == 'sample': print('sample:', sample(*(int(x) for x in sys.argv[2:4])))
elif cmd == 'sheets': sheets()
elif cmd == 'selftest': selftest()
elif cmd == 'compare': compare(*sys.argv[2:])
elif cmd == 'rate': rate()
else: print(__doc__)

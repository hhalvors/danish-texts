#!/usr/bin/env python3
"""register.py (2026-11-29) -- the Navn- og sakregister (pp. 364-380, PDF 374-390).  Runeberg's text there was never
proofread; rather than read 17 pages of two-column small type at the image, the Register is built from Runeberg and
every page reference is CHECKED against the body: does the entry's word occur on that page of transcription.tex?
Steps: clean Runeberg (wiki diff marks, running heads, page numbers glued to the next head word), split entries,
normalise the old-style figures OCR misreads, verify each reference, and list the failures (-> .parts/register/).
    python3 ebook-method/filosofien-i-norden/register.py            # vote + verify -> .parts/register/vote.tsv, and
                                                                    # register.texfrag beside this script (draft.py puts it
                                                                    # at %%REGISTER%%); READS (regscore.py) are applied last
"""
import os, re, sys, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, runeberg
OUT = os.path.join(pm.PARTS, 'register'); TEX = os.path.join(pm.BOOK, 'transcription.tex')
PAGES = range(374, 389)                      # pp. 364-378; PDF 389-390 are blank, the colophon ends PDF 388
HEAD = re.compile(r'^(\d{3}|anathon aall\.?|H\.-F\. Kl\.|1918\. No\. \S+|f\S*osofien i norden\.?|NAVN- OG SAKREGISTER\.|\*|Vid\.-Selsk\. Skrifter\..*|1918\. No\..*|.*FILOSOFIEN I NORDEN.*|I NORDEN\.?\s*\d*)$', re.I)
DIGR = None   # set below: DIG and a -> 2 (Runeberg reads the old-style 2 as a: „aoa.“ 202, „aog fg.“ 209 fg.), for figures only
RBFIX = {   # Runeberg lines no rule reads, set right from the image (sheet h03-03): (line as Runeberg has it) -> reading
    'örfg.78. 81 fg. 93. 103. 108. in. 144 fg.': '61 fg. 78. 81 fg. 93. 103. 108. 111. 144 fg.'}
AS_PRINTED = {('Analogi', 258)}   # a fall in the references that is the print's own (read at the image, h01-02)
DIG = str.maketrans({'I': '1', 'l': '1', 'i': '1', 'O': '0', 'o': '0', 'Q': '9', 'g': '9', '°': '0', 'S': '5', 'B': '8', 't': '1', 'T': '1', 'r': '1', '\\': '1', '!': '1', 'J': '1'})
def clean(n):
    t = runeberg.text(n)
    t = re.sub(r'\[-.*?-\]', '', t, flags=re.S); t = re.sub(r'\{\+(.*?)\+\}', r'\1', t, flags=re.S)
    L = [l.strip() for l in t.split('\n') if l.strip()]
    out = []
    for k, l in enumerate(L):
        if k < 5 and HEAD.match(l): continue                       # running head and folio
        if HEAD.match(l) and l not in ('*',) and not re.match(r'^\d{3}$', l): continue
        l = RBFIX.get(l, l)
        m = re.match(r'^([\dIlOoQg°SBi!]{1,3}|fg|ff|ft)[\-.]([A-ZÆØÅÄÖÜ„»«].*)$', l)   # „337-Absolut“, „fg-Erindring“: the
        if m:                                                          # last line's page glued to the next head
            if out: out[-1] += ' %s.' % m.group(1)
            l = m.group(2)
        out.append(l)
    return out
NUM = re.compile(r'^[\dIlOoQg°SBtTrJ\\!]{1,3}[.,\-:•]?$|^[\dIlOoQg°SB]{1,3}[\-][\dIlOoQg°SB]{1,3}[.,]?$')
SUFF = re.compile(r'^(fg|ff|f&|fl|ft|fe|fø|f9)[.\-’\']*$')
DIGR = dict(DIG); DIGR[ord('a')] = ord('2')
def refs_of(words):
    """[(page, extent, raw)], extent 0, 1 (fg.) or 3 (ff.); raw kept for the log"""
    R = []
    for w in words:
        if SUFF.match(w):
            if R: R[-1] = (R[-1][0], 1 if w.startswith(('fg', 'f&')) else 3, R[-1][2] + ' ' + w)
            continue
        g = re.fullmatch(r'([\dIlOoQg°SBtTrJ]{1,3})[0o]?\.?(fg|ff|f9|fø|ft|f&)[.\-]?', w.strip(',;'))   # „18fg.“, „8ff.“, „J7ofg.“, „2090fg.“
        if g and re.search(r'\d', g.group(1)) and g.group(1).translate(DIG).isdigit():
            R.append((int(g.group(1).translate(DIG)), 3 if g.group(2) == 'ff' else 1, w)); continue
        for part in re.split(r'[\-]', w.strip('.,;’\'^')):
            if not part: continue
            d = part.translate(DIGR)
            if d.isdigit() and 1 <= int(d) <= 364: R.append((int(d), 0, w))     # p. 364 is the Register's own first page
    return R
SPACED = re.compile(r'^((?:[A-ZÆØÅa-zæøåäöü] ){2,}[A-ZÆØÅa-zæøåäöü])\b')     # „J a c o b i“: a letterspaced head
def iscont(w):
    if not w: return False
    x = w[0].translate(DIG)              # a token of figures, OCR'd letters allowed only beside a real digit or alone short:
    if not (re.search(r'\d', w[0]) or len(w[0].strip('.,-•%°:')) <= 3): x = 'x'   # „Biologi“, „Troen“ are words, not 810...
    return bool(re.fullmatch(r'\d{1,3}([.,\-•%°:]+(\d{1,3}[.,]?)?)?', x) or re.fullmatch(r'\d{1,3}\.?(fg|ff|f9|fø|ft)[.\-]?', x)
                or SUFF.match(w[0]) or re.match(r'^(fg|ft|ff)-\d', w[0]))
def parse(lines, pdf, E):
    for l in lines:
        box = None
        if isinstance(l, tuple): l, box = l
        if re.match(r'^Trykt \d', l): continue                      # the colophon
        m = SPACED.match(l)
        if m: l = m.group(1).replace(' ', '') + l[m.end():]; spaced = True
        else: spaced = False
        w = l.split()
        if w and re.match(r'^([a-zæøå]|-[a-zæøå])', w[0]) and E and not E[-1]['refs'] and not re.search(r'\bse\b', E[-1]['head']):
            E[-1]['head'] = E[-1]['head'].rstrip(', ') + ', '     # „Værdi, -begrep, værdsætning, / vurderingsfilo-sofi 23 fg.“:
            E[-1]['raw'] += ' ' + l; l2 = l                     # the head runs on to the next line
            fn = next((i for i, x in enumerate(w) if NUM.match(x) and any(c.isdigit() for c in x)), None)
            hd, rest = (l2, []) if fn is None else (' '.join(w[:fn]), w[fn:])
            E[-1]['head'] += re.sub(r'(\w)-(\w)', r'\1\2', hd); E[-1]['refs'] += refs_of(rest)
            if box: E[-1]['boxes'].append(box); E[-1]['lines'].append((l, box))
            continue
        if iscont(w) and E:
            E[-1]['raw'] += ' ' + l; E[-1]['refs'] += refs_of(w)
            if box: E[-1]['boxes'].append(box); E[-1]['lines'].append((l, box))
            continue
        first_num = next((i for i, x in enumerate(w) if i and (NUM.match(x) and any(c.isdigit() for c in x))), None)
        head, rest = (l, []) if first_num is None else (' '.join(w[:first_num]), w[first_num:])
        hw = head.split()
        while len(hw) > 1 and not hw[-2].endswith(',') and not re.fullmatch(r'[A-ZÆØÅ]\.', hw[-1]) and \
                re.fullmatch(r'\d{1,3}', re.sub(r'[’\'.,^%]', '', hw[-1]).translate(DIG)):      # „Malthus ior.“: garbled figures
            rest = [hw.pop()] + rest
        head = ' '.join(hw)
        E.append(dict(pdf=pdf, head=head.rstrip(','), raw=l, refs=refs_of(rest), spaced=spaced, boxes=[box] if box else [], lines=[(l, box)] if box else []))
    return E
def entries():
    E = []
    for n in PAGES: parse(clean(n), n, E)
    return E
TSD = os.path.join(OUT, 'ts')
def ts_lines(n, s):
    """the column's lines from tesseract's word boxes: [(text, (x0, y0, x1, y1) on the page)]"""
    R = open(os.path.join(TSD, '%04d-%s.tsv' % (n, s)), encoding='utf-8').read().split('\n')
    ox, oy = [int(v) for v in R[0].split('\t')[1:3]]; G = C.OrderedDict()
    for r in R[2:]:
        f = r.split('\t')
        if len(f) < 12 or f[0] != '5' or not f[11].strip(): continue
        k = (f[2], f[3], f[4]); x, y, w, h = [int(v) for v in f[6:10]]
        g = G.setdefault(k, [[], [1e9, 1e9, 0, 0]]); g[0].append(f[11])
        b = g[1]; b[0] = min(b[0], x + ox); b[1] = min(b[1], y + oy); b[2] = max(b[2], x + w + ox); b[3] = max(b[3], y + h + oy)
    return [(' '.join(w), tuple(b) + (n,)) for w, b in G.values()]
def ts_entries():
    E = []
    for n in PAGES:
        for s in 'LR': parse([l for l in ts_lines(n, s) if not HEAD.match(l[0])], n, E)
    return E
def body_pages():
    """printed page -> its text, notes included, markup and comments out, lower case"""
    t = open(TEX, encoding='utf-8').read(); t = t[t.index('\\mainmatter'):]
    t = re.sub(r'(?<!\\)%[^\n]*', '', t).replace('\\opage{', '\x00')
    t = re.sub(r'\\[a-zA-Z]+(\[\d+\])?', ' ', t).replace('{', ' ').replace('}', ' ')
    P = {}; cur = 1
    for k, seg in enumerate(t.split('\x00')):
        if k:
            m = re.match(r'(\d+) ', seg); cur = int(m.group(1)); seg = seg[m.end():]
        P[cur] = P.get(cur, '') + ' ' + seg.lower()
    return P
def keys_of(head):
    h = re.sub(r'\(.*?\)', '', head); h = re.split(r'\bse\b', h)[0]
    parts = [p.strip(' .') for p in h.split(',') if p.strip(' .')]
    ks = []
    for i, p in enumerate(parts):
        p = p.replace(' ', ' ')
        if re.fullmatch(r'([A-ZÆØÅ]\.\s*-?)+([A-ZÆØÅ]\.)?|[A-ZÆØÅ]\.\s*[A-ZÆØÅ]\.', p): continue    # initials
        if p.startswith('-'):
            if ks: ks.append(ks[0][:max(4, len(ks[0]) - 1)])
            continue
        w = p.split()[0] if i else p.split()[0]
        w = re.sub(r'[^\wæøåäöüé-]', '', w.lower())
        if len(w) >= 3: ks.append(w)
    return ks or [re.sub(r'\W', '', head.lower())[:6]]
def stem(k): return k[:max(4, len(k) - 2)] if len(k) > 5 else k
def hk(h): return re.sub(r'[^a-zæøåäöü]', '', h.lower())[:10]
def rs(r): return '%d%s' % (r[0], {0: '', 1: ' fg.', 3: ' ff.'}[r[1]])
def found(P, ks, r): return any(any(k in P.get(q, '') for k in ks) for q in range(r[0], r[0] + 1 + r[1]))
def anywhere(P, ks): return any(any(k in v for k in ks) for v in P.values())
def tsnorm(t, rb):
    """tesseract's habits here, undone where Runeberg reads otherwise: Å. for the initial A., ii or i for ü, a stray quote or
    dash at either end, „J:“ for „J.“ at the end, a hyphen dropped after a comma (", filosofi" for ", -filosofi")"""
    t = re.sub(r'\bÅ\.', 'A.', t); t = re.sub(r'^[\-–—\'’”"\s]+|[’”"]+$', '', t); t = re.sub(r':$', '.', t)
    if 'ü' in rb: t = t.replace('ii', 'ü')
    if re.search(r', -', rb): t = re.sub(r', (?=[a-zæøå])', ', -', t)
    return t
def quotes(h): return re.sub(r'[^„“”"»«]', '', h)
def hscore(h, WORDS):
    """+1 for each word of the head the body has whole, -1 for each it lacks, -1 for each garbage character"""
    sc = 0
    for w in h.split():
        if re.search(r'[^\wæøåÆØÅäöüÄÖÜéÉèàáß.,\-()’\'„“”"»«:;!?]', w) or re.search(r'\d', w): sc -= 1
        x = re.sub(r'[^a-zæøåäöüéèàáíóúß]', '', w.lower())
        if len(x) >= 3: sc += 1 if x in WORDS else -1
    if re.match(r'^[A-ZÆØÅ][a-zæøåäöü\-]+\. [A-ZÆØÅ]\.', h): sc -= 1               # „Daa. L. Kr.“: a stop for the comma
    return sc
def vote():
    """RB and the column-wise TS entry by entry: a head or a reference both read alike is taken; where they differ the
    one the body bears out (the entry's word on that page) is taken; else it is OPEN, for the image."""
    A, B, P = entries(), ts_entries(), body_pages()
    WORDS = set(re.findall(r'[a-zæøåäöüéèàáíóúß]+', ' '.join(P.values())))
    sm = __import__('difflib').SequenceMatcher(None, [hk(e['head']) for e in A], [hk(e['head']) for e in B], autojunk=False)
    pair = {}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): pair[i1 + k] = j1 + k
    out = []; st = C.Counter()
    for i, e in enumerate(A):
        f = B[pair[i]] if i in pair else None
        if f:                                    # one head runs on into garbled figures („Absolut 10fg. 12fg.“): cut it at
            wa, wb = e['head'].split(), f['head'].split()          # the other's length and read the rest as references
            na, nb_ = [hk(x) for x in wa], [hk(x) for x in wb]
            if len(wa) > len(wb) and na[:len(wb)] == nb_:
                e = dict(e, head=f['head'], refs=refs_of(wa[len(wb):]) + e['refs'])
            elif len(wb) > len(wa) and nb_[:len(wa)] == na:
                f = dict(f, head=e['head'], refs=refs_of(wb[len(wa):]) + f['refs'])
        ks = [stem(k) for k in keys_of(e['head'])]
        h = dict(rb=e['head'], ts=f['head'] if f else '', pdf=e['pdf'], spaced=e['spaced'], boxes=f['boxes'] if f else [], lines=f['lines'] if f else [], paired=bool(f))
        if f and re.sub(r'\s', '', f['head']) == re.sub(r'\s', '', e['head']):      # alike but for spaces: the one with fewer
            h['head'], h['hs'] = min((e['head'], f['head']), key=lambda x: x.count(' ')), 'agree'   # (Runeberg splits a spaced word)
        elif f and re.sub(r'\s', '', tsnorm(f['head'], e['head'])) == re.sub(r'\s', '', e['head']):
            h['head'], h['hs'] = e['head'], 'agree-norm'     # they differ only by tesseract's own habits (Å. for A., ii for ü)
        elif f:                                  # two readings of the head: the one whose words the body has, whole
            sa, sb = hscore(e['head'], WORDS), hscore(f['head'], WORDS)
            if max(sa, sb) < len([w for w in (e['head'] if sa >= sb else f['head']).split() if len(re.sub(r'[^a-zæøåäöüéèàáíóúß]', '', w.lower())) >= 3]):
                sa = sb = 0                                   # the better reading still has a word the body lacks: the image
            if quotes(e['head']) != quotes(f['head']) and re.sub(r'[„“”"»«]', '', e['head']) == re.sub(r'[„“”"»«]', '', f['head']):
                h['head'], h['hs'] = e['head'], 'OPEN'                      # only the quotation marks differ: the image
            elif sa > sb: h['head'], h['hs'] = e['head'], 'rb-body'
            elif sb > sa: h['head'], h['hs'] = f['head'], 'ts-body'
            else: h['head'], h['hs'] = e['head'], 'OPEN'
        elif anywhere(P, ks): h['head'], h['hs'] = e['head'], 'rb-only-body'
        else: h['head'], h['hs'] = e['head'], 'OPEN'
        if h['hs'] != 'OPEN' and re.search(r' (?!(v|da|de|af|la|le|og)\.?$)[a-zæøå0-9]\S?\.?$', h['head']):
            h['hs'] = 'OPEN'                                    # „Rothe, Tyge or fø.“: a head that ends in a scrap
        st['head ' + h['hs']] += 1
        ks = [stem(k) for k in keys_of(h['head'])]
        ra, rb_ = e['refs'], (f['refs'] if f else [])
        R = []
        m2 = __import__('difflib').SequenceMatcher(None, [rs(r) for r in ra], [rs(r) for r in rb_], autojunk=False)
        for op, i1, i2, j1, j2 in m2.get_opcodes():
            if op == 'equal':
                for r in ra[i1:i2]: R.append((r, 'agree' if found(P, ks, r) else 'agree-unfound'))
                continue
            xa, xb = ra[i1:i2], rb_[j1:j2]
            for k in range(max(len(xa), len(xb))):
                x, y = (xa[k] if k < len(xa) else None), (xb[k] if k < len(xb) else None)
                fx, fy = x is not None and found(P, ks, x), y is not None and found(P, ks, y)
                if x and y and fx and not fy: R.append((x, 'rb-body'))
                elif x and y and fy and not fx: R.append((y, 'ts-body'))
                elif x and not y: R.append((x, 'rb-only-body' if fx else 'OPEN rb-only'))
                elif y and not x: R.append((y, 'ts-only-body' if fy else 'OPEN ts-only'))
                else: R.append((x, 'OPEN %s/%s' % (rs(x), rs(y))))
        for i_, (r, z) in enumerate(R):          # two readings, neither on the page: the one that keeps the figures ascending
            m_ = re.match(r'OPEN (\d+)(?: f[fg]\.)?/(\d+)', z)
            if not m_ or m_.group(1) == m_.group(2): continue
            lo = max([q[0] for q, w in R[:i_] if not w.startswith('OPEN')] or [0]); hi = min([q[0] for q, w in R[i_ + 1:] if not w.startswith('OPEN')] or [999])
            fit = [int(v) for v in m_.groups() if lo <= int(v) <= hi]
            if len(fit) == 1:
                alt = [q for q in (ra + rb_) if q[0] == fit[0]]
                R[i_] = (alt[0] if alt else (fit[0], r[1], ''), 'order')
        for r, z in R: st[z.split()[0] if z.startswith('OPEN') else z] += 1
        h['refs'] = R; out.append(h)
    used = set(pair.values())
    lone = [f for j, f in enumerate(B) if j not in used]
    return out, st, lone
REFSEP = ' '
READS = os.path.join(OUT, 'reads.tsv')       # entry readings made at the image (regscore.py): pdf, rb head, head, refs
def texesc(t): return t.replace('\\', '\\textbackslash{}').replace('^', '\\textasciicircum{}').replace('&', '\\&').replace('%', '\\%').replace('#', '\\#').replace('—', '---').replace('"', '“')
def emit(V):
    R_ = C.defaultdict(list)
    if os.path.exists(READS):
        for l in open(READS, encoding='utf-8').read().split('\n')[1:]:
            f = l.split('\t')
            if len(f) >= 5: R_[(int(f[0]), f[1])].append(f)
    o = ['% NAVN- OG SAKREGISTER, pp. 364-378 (PDF 374-388), made by register.py: Runeberg (never proofread) and a',
         '% column-wise tesseract voted entry by entry; where they differ, the reading whose word the body has on that page',
         '% is taken; what neither settles was read at the image (reads.tsv) or is marked % OPEN at the entry.', '']
    cur = None; nopen = 0; seen = set(); nbrk = [0]; ORD = []
    for h in V:                                  # the first entry under each letter is letterspaced in the print (read at the
        m = re.search(r'[A-Za-zÆØÅæøåÄÖÜ]', h['head'])        # image for A, B, G, I, J, L, N, P: reader g1, 2026-11-30)
        if m and m.group(0).upper() not in seen: seen.add(m.group(0).upper()); h['first'] = True
    for h in V:
        n = h['pdf']
        if n != cur:
            o.append('%% --- p. %d ---' % (n - 10)); o.append('\\opage{%d}%%' % (n - 10)); cur = n
        rows = R_.get((n, h['rb'])) or [None]
        for f in rows:
            if f:
                head = f[2]; refs = ' '.join(x + ('' if x.endswith('.') else '.') for x in re.findall(r'\d+(?: f[fg]\.)?', f[3]))
                spaced = f[4] == 'spaced' or h.get('first'); note = ''
                if 'OPEN-left' in f[5]:
                    note = '  % OPEN: ' + f[5].split('OPEN-left: ')[1] + ' -- not shown by the image crop (' + f[5].split()[0] + ')'
                    nopen += 1
            else:
                kept = []
                for r, z in h['refs']:                    # a figure one OCR alone has, unconfirmed, that falls: a scrap
                    if z in ('OPEN rb-only', 'OPEN ts-only', 'rb-only-body', 'ts-only-body') and kept and r[0] < kept[-1][0][0]: continue
                    kept.append((r, z))
                h = dict(h, refs=kept)
                head, refs = h['head'], ' '.join('%d%s' % (r[0], {0: '.', 1: ' fg.', 3: ' ff.'}[r[1]]) for r, _ in h['refs'])
                op = [rs(r) + ' (' + z[5:] + ')' for r, z in h['refs'] if z.startswith('OPEN')] + (['head (RB „%s“, TS „%s“)' % (h['rb'], h['ts'])] if h['hs'] == 'OPEN' else [])
                note = ('  % OPEN: ' + '; '.join(op)) if op else ''; nopen += bool(op); spaced = h.get('first')
            nums = [int(x) for x in re.findall(r'\d+', refs)]
            brk = [b for a, b in zip(nums, nums[1:]) if b < a and (head, b) not in AS_PRINTED]
            if any((head, b) in AS_PRINTED for a, b in zip(nums, nums[1:]) if b < a): note += '  % the references fall here as printed (read at the image)'
            if brk:                                  # a Register's references ascend: a fall marks a lost head or a merge
                note += '  % OPEN: references fall at ' + ', '.join(map(str, brk)) + ' (a head lost, or two entries run together)'; nopen += 1; nbrk[0] += 1; ORD.append('%d\t%s\t%s' % (n, h['rb'], ' '.join(map(str, brk))))
            hd = texesc(head)
            if spaced: hd = '\\emph{%s}' % hd
            o.append('\\rentry{%s}{%s}%s' % (hd, texesc(refs), note))
        for f in R_.get((n, '+after:' + h['rb']), []):      # an entry Runeberg lacks, read at the image (tesseract had it)
            refs = ' '.join(x + ('' if x.endswith('.') else '.') for x in re.findall(r'\d+(?: f[fg]\.)?', f[3]))
            o.append('\\rentry{%s}{%s}  %% an entry the vote lacks (Runeberg, and mostly tesseract, merged or lost it), read at the image (%s)' % (texesc(f[2]), texesc(refs), f[5]))
    open(os.path.join(HERE, 'register.texfrag'), 'w', encoding='utf-8').write('\n'.join(o) + '\n')
    open(os.path.join(OUT, 'order-open.tsv'), 'w', encoding='utf-8').write('pdf\trb_head\tfalls\n' + ''.join(x + '\n' for x in ORD))
    print('register.texfrag: %d entries, %d with something OPEN (%d of them out of order)' % (len(V), nopen, nbrk[0]))
def main():
    os.makedirs(OUT, exist_ok=True); V, st, lone = vote()
    with open(os.path.join(OUT, 'vote.tsv'), 'w', encoding='utf-8') as fo:
        fo.write('pdf\thead\thead_status\trb_head\tts_head\trefs\n')
        for h in V: fo.write('%d\t%s\t%s\t%s\t%s\t%s\n' % (h['pdf'], h['head'], h['hs'], h['rb'], h['ts'], ' | '.join('%s [%s]' % (rs(r), z) for r, z in h['refs'])))
    emit(V)
    print('%d entries; %s; %d tesseract entries unpaired' % (len(V), ', '.join('%s %d' % kv for kv in sorted(st.items())), len(lone)))
if __name__ == '__main__': main()

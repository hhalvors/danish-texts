#!/usr/bin/env python3
"""frontdiff.py (2026-11-29) -- the front matter (PDF 3-10; Runeberg PROOFREAD) by the e-book method: Runeberg's words
aligned against the NB layer and the tesseract page text; every RB word that a witness reads otherwise is listed,
graded 2 (both witnesses differ) or 1 (one).  -> .parts/front/diff.tsv"""
import os, re, sys, difflib, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, runeberg
PAGES = [3, 4, 5, 6, 7, 8, 9, 10]
def tg(e): return e.tag.rsplit('}', 1)[-1]
def norm(w): return re.sub(r'[^\wæøåÆØÅäöüÄÖÜß]', '', w).lower()
def nbw(n):
    r = ET.parse(os.path.join(pm.PARTS, 'alto', '%04d.xml' % n)).getroot()
    return [e.get('CONTENT') for e in r.iter() if tg(e) == 'String' and (e.get('CONTENT') or '').strip()]
def tsw(n):
    p = os.path.join(pm.PARTS, 'ocr', '%04d.txt' % n)
    return open(p).read().split() if os.path.exists(p) else []
def toks(ws):                     # join a word divided at a line end
    out = []
    for w in ws:
        if out and out[-1].endswith('-') and len(out[-1]) > 2 and w[:1].islower(): out[-1] = out[-1][:-1] + w
        else: out.append(w)
    return [w for w in out if norm(w)]
def against(rb, wit):
    a = [norm(w) for w in rb]; b = [norm(w) for w in wit]; d = {}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal': continue
        for i in range(i1, i2): d[i] = ' '.join(wit[j1:j2])[:40] or '∅'
    return d
os.makedirs(os.path.join(pm.PARTS, 'front'), exist_ok=True)
rows = []; tot = 0
for n in PAGES:
    rb = toks(runeberg.text(n).split()); tot += len(rb)
    dn, dt = against(rb, toks(nbw(n))), against(rb, toks(tsw(n)))
    for i, w in enumerate(rb):
        if i in dn or i in dt:
            g = 2 if (i in dn and i in dt) else 1
            rows.append((n, i, g, ' '.join(rb[max(0, i - 2):i]), w, ' '.join(rb[i + 1:i + 3]), dn.get(i, '='), dt.get(i, '=')))
open(os.path.join(pm.PARTS, 'front', 'diff.tsv'), 'w').write('pdf\ti\tgrade\tbefore\trb\tafter\tnb\tts\n' + ''.join('\t'.join(map(str, r)) + '\n' for r in rows))
print('%d RB words; %d differ in a witness, %d in both' % (tot, len(rows), sum(r[2] == 2 for r in rows)))
for n in PAGES: print(n, sum(r[0] == n and r[2] == 2 for r in rows), sum(r[0] == n for r in rows))

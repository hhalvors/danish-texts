#!/usr/bin/env python3
"""witnesses.py (2026-11-29) -- how far the three machine readings of Aall, Filosofien i Norden agree, word by word.

    python3 ebook-method/filosofien-i-norden/witnesses.py [FIRST LAST]     PDF pages, default the body 11-374

RB = Project Runeberg's OCR (runeberg.py), NB = Nasjonalbiblioteket's ALTO (.parts/alto/, also the scan's layer),
TS = tesseract nor+dan (ocr.sh).  Words are compared lower-cased, with line-end hyphens joined; each RB word is put in
one class.  This is a SURVEY for the cost estimate, not a collation: it settles nothing.  Measured 2026-11-29 on the
first 92 body pages: all three agree 83 %; RB + one other 15 %; NB+TS against RB 1.8/page (often a shared fault: both
read Swedish ä as å, and the folio); three-way split 2.5/page; RB alone where TS has no aligned word 4.3/page (mostly a
word RB divides at the page end)."""
import os, re, sys, difflib, collections as C, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import runeberg
P = os.path.join(ROOT, 'texts', 'aall', 'filosofien-i-norden', '.parts')
def nb(n):
    r = ET.parse(os.path.join(P, 'alto', '%04d.xml' % n)).getroot(); out = []
    for ln in r.iter():
        if ln.tag.endswith('TextLine'):
            out.append(' '.join(e.get('CONTENT') for e in ln if e.tag.endswith('String') and e.get('CONTENT'))
                       + ('-' if any(x.tag.endswith('HYP') for x in ln) else ''))
    return '\n'.join(out)
def ts(n):
    f = os.path.join(P, 'ocr', '%04d.txt' % n); return open(f, encoding='utf-8').read() if os.path.exists(f) else None
def norm(t): return re.findall(r"[\wæøåÆØÅäöÄÖüé]+", re.sub(r'-\s*\n\s*', '', t).lower())
def align(x, y):
    m = {}
    for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
        if t == 'equal' or (t == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): m[i1 + k] = y[j1 + k]
    return m
if __name__ == '__main__':
    a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (11, 374)
    K = C.Counter(); words = pages = 0
    for n in range(a, b + 1):
        t = ts(n)
        if t is None: continue
        r = norm(runeberg.text(n)); ma = align(r, norm(nb(n))); mt = align(r, norm(t)); words += len(r); pages += 1
        for i, w in enumerate(r):
            A, T = ma.get(i), mt.get(i)
            K['all three agree' if A == w and T == w else 'RB + one other' if w in (A, T) else
              'NB+TS against RB' if A is not None and A == T else 'three-way split' if T is not None else
              'RB alone (TS unaligned)'] += 1
    print(pages, 'pages with all three readings,', words, 'RB words')
    for k, v in K.most_common(): print(f'  {k:26s} {v:7d}  {100 * v / words:5.2f} %  {v / pages:6.1f}/page')

#!/usr/bin/env python3
"""supmark.py (2026-11-29) -- find RAISED note numerals in the body by their ink, for the notes draft.py could not mark.
A superscript numeral is a small blob in the upper ~55 % of the line, at the end of a word (inside NB's word box or just
after it), with no ink below it at the baseline.  Used to narrow the mark sheets (notesheets.py --marks) to candidate
lines; measured against the marks draft.py did place (recall on known marks).
RESULT 2026-11-29: NOT USED.  Recall 13 of 111 known marks with 26k false candidates: in this antiqua the ends of r, e,
s look like raised blobs.  The mark sheets crop the body between the neighbouring marks instead.
    python3 ebook-method/filosofien-i-norden/supmark.py test       recall/precision on placed marks
"""
import os, sys, re, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, draft
from PIL import Image
INK = {}
def ink(n):
    if n not in INK: INK.clear(); INK[n] = np.asarray(Image.open(os.path.join(pm.IMG, '%04d.jpg' % n)).convert('L')) < 140
    return INK[n]
def nbwords(n):
    """NB word boxes per NB line (px), heads and signatures dropped as in vote.nb_tokens"""
    import xml.etree.ElementTree as ET
    r = ET.parse(os.path.join(pm.PARTS, 'alto', '%04d.xml' % n)).getroot(); out = []
    lines = []
    for ln in r.iter():
        if not ln.tag.endswith('TextLine'): continue
        ws = [e for e in ln if e.tag.endswith('String') and (e.get('CONTENT') or '').strip()]
        if ws: lines.append(ws)
    for k, ws in enumerate(lines):
        if draft.vote.headline(' '.join(e.get('CONTENT') for e in ws), k, len(lines)): continue
        out.append([tuple(float(e.get(a)) * draft.K for a in ('HPOS', 'VPOS', 'WIDTH', 'HEIGHT')) + (e.get('CONTENT'),) for e in ws])
    return out
def candidates(n, line):
    """-> [(word index, columns)] in one NB line: at a word's right end (inside its box or just after it), a run of >= 3
    ink columns whose ink lies only above 55 % of the line's height (a raised figure), before any column that reaches
    the baseline zone"""
    a = ink(n); out = []
    ys = [w[1] for w in line]; hs = [w[3] for w in line]
    top = int(np.percentile(ys, 20)); H = int(np.median(hs)); base = top + H
    for i, (x, y, w, h, txt) in enumerate(line):
        x1 = int(x + w); nx = int(line[i + 1][0]) - 3 if i + 1 < len(line) else x1 + 40
        xa, xb = max(int(x), x1 - 30), min(nx, x1 + 30)
        if xb <= xa: continue
        up = a[top - 6:top + int(0.55 * H), xa:xb].sum(0); lo = a[top + int(0.6 * H):base + 2, xa:xb].sum(0)
        cols = list(range(min(len(up), len(lo))))
        ink_cols = [c for c in cols if up[c] + lo[c] > 0]
        if not ink_cols: continue
        c = ink_cols[-1]
        while c >= 0 and (up[c] == 0 or a[top - 6:top + int(0.3 * H), xa + c].sum() == 0) and lo[c] > 0: c -= 1   # a stop, a comma
        while c >= 0 and up[c] == 0 and lo[c] == 0: c -= 1
        run = 0
        while c >= 0 and lo[c] == 0:
            if up[c] > 0: run += 1
            c -= 1
        if run >= 3 and c >= 0: out.append((i, run))
    return out
if __name__ == '__main__' and sys.argv[1:2] == ['test']:
    pages, _ = draft.build(); draft.body(pages)
    hit = miss = fp = 0; tot = 0
    for n, (marks, nn) in sorted(draft.MARKS.items()):
        if not marks: continue
        P = pages[n]; NBL = draft.nb_lines(n); W = nbwords(n)
        # NB line index -> marked tokens' boxes
        mk = {}
        for l in P['L']:
            if l['zone'] != 'body' or l['nb'] is None: continue
            for t in l['toks']:
                if t['id'] in marks and t['boxkind'] == 'exact': mk.setdefault(l['nb'], []).append([float(v) for v in t['box'].split(',')])
        for li, ws in enumerate(W):
            if li >= len(NBL): break
            c = candidates(n, ws); tot += len(c)
            got = set()
            for i, sc in c:
                x1 = ws[i][0] + ws[i][2]
                if any(abs(b[2] - x1) < 40 or (b[0] < x1 < b[2] + 40) for b in mk.get(li, [])): got.add(i)
                else: fp += 1
            for b in mk.get(li, []):
                if any(b[0] - 5 < ws[i][0] + ws[i][2] < b[2] + 40 for i in got): hit += 1
                else: miss += 1
    print('known marks found %d, missed %d; other candidates %d (of %d)' % (hit, miss, fp, tot))

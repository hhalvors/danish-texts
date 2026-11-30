#!/usr/bin/env python3
"""runeberg.py (2026-11-29) -- fetch and cache Project Runeberg's text of Aall, Filosofien i Norden (1919),
https://runeberg.org/filnord/NNNN.html.  NNNN = NB canvas = PDF page of the scan (printed page = NNNN - 10).

Runeberg copied NB's page images in 2017 and gave them a NEW OCR (its own, not NB's ALTO): every page sampled on
2026-11-29 says "This page has never been proofread".  So it is a machine witness, not an e-book: the best of the three
readings here, but never proofread, and with no italics or letterspacing (plain lines, one printed line per <br>).

    python3 ebook-method/filosofien-i-norden/runeberg.py          fetch what is not cached; print the proof-status count
Cache: texts/aall/filosofien-i-norden/.parts/runeberg/NNNN.html (git-ignored).  text(n) gives a page's text."""
import os, re, sys, html, urllib.request, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(ROOT, 'texts', 'aall', 'filosofien-i-norden', '.parts', 'runeberg')
UA = {'User-Agent': 'danish-texts collation (hhalvors on github)'}
def path(n): return os.path.join(CACHE, '%04d.html' % n)
def text(n):
    """the page's lines as Runeberg gives them (HTML between the mode marker and the end-of-page marker)"""
    s = open(path(n), encoding='utf-8', errors='replace').read()
    i = s.find('<!-- mode=normal -->'); j = s.find('<!-- NEWIMAGE2 -->')
    if i < 0 or j < i: return ''
    t = re.sub(r'<br>\s*', '\n', s[i + 20:j]); return html.unescape(re.sub(r'<[^>]+>', '', t)).strip()
def status(n):
    s = open(path(n), encoding='utf-8', errors='replace').read()
    return 'never proofread' if 'has <b>never</b>' in s else ('proofread' if 'has been proofread' in s else '?')
if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    for n in range(1, 392):
        if not os.path.exists(path(n)) or os.path.getsize(path(n)) == 0:
            with urllib.request.urlopen(urllib.request.Request('https://runeberg.org/filnord/%04d.html' % n, headers=UA),
                                        timeout=30) as r: open(path(n), 'wb').write(r.read())
    print(collections.Counter(status(n) for n in range(1, 392)))

#!/usr/bin/env python3
"""front.py (2026-11-29) -- the front matter, PDF 3-10, by the e-book method: Runeberg's PROOFREAD pages 3-10, with
every reading settled against the layer, tesseract or the image listed in FIX (frontdiff.py lists the candidates).
Writes front.texfrag beside this script; draft.py --emit puts it at %%FRONT%% in template.tex.
    python3 ebook-method/filosofien-i-norden/front.py"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import runeberg
# (pdf page, Runeberg's reading, the reading adopted, why).  Applied once each; a miss is an error.
FIX = [
    (7, 'sammenbseng', 'sammenhæng', 'Runeberg „sammenbseng“ is no word; tesseract reads „sammenhæng“'),
    (7, 'Mens jag i', 'Mens jeg i', 'Runeberg „jag“; layer, tesseract and the image (reader f1) read „jeg“'),
    (7, 'tysk tidskrift', 'tysk tidsskrift', 'Runeberg „tidskrift“; layer, tesseract and the image (reader f1) read „tidsskrift“'),
    (7, 'at filoso' + 'ferne skulde', 'at \\emph{filosoferne} skulde', 'letterspaced (reader f1)'),
    (7, 'hvorledes andre gjør', 'hvorledes \\emph{andre} gjør', 'letterspaced (reader f1)'),
    (7, 'videnskapen alene pleier', 'videnskapen \\emph{alene} pleier', 'letterspaced (reader f1)'),
    (8, 'frem at skildre', 'frem at \\emph{skildre}', 'letterspaced (reader f1)'),
    (3, 'Skrifter. II. Hist.-filos. Klasse 1918. No. I', 'Skrifter. II. Hist.-filos. Klasse 1918. No.~1', 'old-style figure 1, not I (reader f1)'),
    (5, 'Skrifter. I, Hist.-filos. Klasse 1918. No. I', 'Skrifter. I. Hist.-filos. Klasse 1918. No.~1',
     'the image (reader f1): „I.“, where PDF 3 has „II.“ (the class is II); as printed; Runeberg „I,“; old-style 1'),
    (9, 'opiysningsfilosofer.', 'oplysningsfilosofer.', 'Runeberg „opiysningsfilosofer“; layer and tesseract read „oplysningsfilosofer“'),
]
OPEN = []   # readings put to the image and not yet settled: (pdf, Runeberg's reading, the question)
def lines(n): return [x.strip() for x in runeberg.text(n).split('\n') if x.strip()]
def fixed(n, s, used):
    for k, (p, a, b, why) in enumerate(FIX):
        if p == n and a in s: s = s.replace(a, b, 1); used.add(k); s += '%%%% FIX: %s' % why if False else ''
    return s
def tex(s): return s.replace(' — ', ' --- ').replace('—', '---').replace('&', '\\&')
def main():
    used = set(); o = []
    T = [fixed(3, l, used) for l in lines(3)]
    o += ['% --- title page (PDF 3) ---', '\\begin{titlepage}\\centering', '{\\LARGE\\bfseries %s}\\par\\bigskip' % T[0],
          '%s\\par' % '\\\\\n'.join(T[1:4]), '\\vfill', '%s\\par\\medskip' % T[4], '{\\Large %s}\\par' % T[5], '\\vfill',
          '(\\textsc{%s})\\par\\bigskip' % T[6].strip('()'), '%s\\par' % T[7], '\\vfill', '%s\\\\' % T[8], '%s\\\\' % T[9], '%s\\par' % T[10],
          '\\end{titlepage}', '']
    T5 = [fixed(5, l, used) for l in lines(5)]
    o += ['% --- second title page (PDF 5): ' + 'the same setting as PDF 3 but for „I.“ in the series line (reader f1, S4); PDF 3, without the library stamp, is likely the wrapper' + ' ---',
          '\\begin{titlepage}\\centering'] + [('(\\textsc{%s})\\par' % x.strip('()')) if 'Skrifter' in x else '%s\\par' % x for x in T5] + ['\\end{titlepage}', '']
    V = lines(6)
    o += ['% --- verso of the title page (PDF 6) ---', '\\thispagestyle{empty}\\null\\vfill', '\\noindent %s\\par\\vfill' % V[0],
          '\\begin{center}\\small %s\\end{center}' % V[1].replace('&', '\\&'), '\\clearpage', '']
    # Forord, PDF 7-8 (pp. III-IV): the print's lines kept, as in the body; p. III's last paragraph runs on to p. IV
    o += ['% --- p. III ---', '\\opage{III}\\parthead{FORORD.}', '']
    note = ''
    for n in (7, 8):
        raw = runeberg.text(n)
        if n == 7: raw, _, note = raw.partition('[1] ')
        paras = [[fixed(n, x.strip(), used) for x in q.split('\n') if x.strip()] for q in re.split(r'\n\s*\n\s*\n', raw)]
        paras = [q for q in paras if q and q != ['FORORD.']]
        for j, q in enumerate(paras):
            q = [tex(x) for x in q]
            if n == 7: q = [x.replace('færdig[1].', 'færdig\\footnote[1]{%s}.' % tex(fixed(7, re.sub(r'\s+', ' ', note).strip(), used))) for x in q]
            if n == 8 and j == 0:                       # the run-on paragraph
                while o and o[-1] == '': o.pop()
                o += ['% --- p. IV ---', '\\opage{IV}' + q[0]] + q[1:] + ['']; continue
            if q[0].startswith('Kristiania i mai'): o += ['\\medskip\\noindent %s\\par' % q[0]]; continue
            if q[0] == 'Forfatteren.': o += ['\\hfill \\textit{%s}\\par' % q[0], '']; continue
            o += q + ['']
    o += ['\\clearpage', '% --- p. V ---', '\\opage{V}\\parthead{INDHOLDSOVERSYN.}', '']
    buf = ''
    for n in (9, 10):
        if n == 10: o += ['', '% --- p. VI ---', '\\opage{VI}%']
        for l in lines(n)[(1 if n == 9 else 0):]:
            buf = (buf + ' ' + l).strip(); m = re.match(r'(.*?)\s+(\d+|[IVX]+)$', buf)
            if not m: continue
            e, p = fixed(n, m.group(1), used), m.group(2); buf = ''
            lvl = 0 if re.match(r'(Forord|Indholdsoversyn|Indledning|Navn|[IVX]+\. )', e) else 1 if re.match(r'\d+\. ', e) else 2
            o.append('\\ientry{%d}{%s}{%s}' % (lvl, tex(e), p))
    miss = [FIX[k] for k in range(len(FIX)) if k not in used]
    if miss: sys.exit('FIX not applied: %r' % miss)
    hdr = ['% FRONT MATTER, PDF 3-10, made by front.py from Runeberg\'s proofread pp. 3-10 (the e-book method).',
           '% Settled against the layer and tesseract (frontdiff.py):'] + ['%%   PDF %d: „%s“ -> „%s“: %s.' % f for f in FIX] + \
          ['%% OPEN, PDF %d: „%s“: %s.' % f for f in OPEN] + [
           '% Not transcribed: PDF 5\'s library stamp („NB Rana / Depotbiblioteket“) and a handwritten shelf number;',
           '% pencil marks on PDF 3 and 5.  Read at the image (reader f1, 2026-11-29): the Forord whole, the series lines,',
           '% PDF 3 against PDF 5.  The Indholdsoversyn was checked by script against the body\'s heads: every entry has its',
           '% head on the page given, but the readings differ at three (both kept, as printed): p. 121 the head adds',
           '% „f. 1813 † 1855.“; p. 134 TOC „Kierkegaards lære“, head „K.s lære“; p. 283 TOC „G. Brandes“, head „Georg',
           '% Brandes“; and chapter 12 (p. 316) has no head in the body, only a short rule (see there).']
    open(os.path.join(HERE, 'front.texfrag'), 'w', encoding='utf-8').write('\n'.join(hdr + [''] + o) + '\n')
    print('front.texfrag: %d lines, %d fixes, %d open' % (len(o), len(FIX), len(OPEN)))
main()

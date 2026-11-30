#!/usr/bin/env python3
"""draft.py (2026-11-29) -- build texts/aall/filosofien-i-norden/transcription.tex (Anathon Aall, Filosofien i Norden,
1919) from Project Runeberg's OCR with every decision of the vote applied.  Nobody types text: the words are RB's tokens
as vote.py / vote4.py settled them, and the blind reads where they were read.  Modelled on hans-brochner/draft.py
(Runeberg pages) and religioese-tanketyper (notes at their marks, \\opage at page turns).

    python3 ebook-method/filosofien-i-norden/draft.py                    dry run: build, write the logs, print a summary
    python3 ebook-method/filosofien-i-norden/draft.py --emit [--force]   also write transcription.tex (template.tex + body)
    python3 ebook-method/filosofien-i-norden/draft.py --oe               list o-for-ø CANDIDATES (to review; see OE below)

Inputs (all in .parts/, git-ignored): vote/tokens4.tsv (txt4 = the accepted reading of every token a rule settled),
vote/decisions.tsv (blind reads; a reading may hold the neighbours or whole lines, ' / ' between lines: ALIGNED word by
word with the tokens around its target, never pasted over one token), vote/styles.tsv (small capitals / letterspacing as
read), sheets/residue.tsv (the 19 crops still unsure after two readers: best reading used, each flagged), alto/ (NB's
ALTO: the page GEOMETRY only -- block font size, line position -- never its words).
Outputs: transcription.tex (--emit) and .parts/draft/log.tsv (everything a later stage must look at), summary.txt.

Rules, in order, per page (PDF 11-373 = printed 1-363; printed = PDF - 10):
 1. Lines are Runeberg's printed lines; running heads, folios and printer's signatures are already out of tokens4.
    Each RB line is mapped to an NB line by the NB boxes of its tokens (majority).  The NB line gives: the block's font
    size (NOTES are in 7-8 pt blocks, body 9-10, heads 11+), the left indent and the right gap.
 2. Note zone = the run of small-type lines at the foot of the page.  A note STARTS at a note line whose numeral hangs
    left of the note block (or whose first token is a bare numeral); note lines before the first start continue the
    last note of the page before (set there, with \\opage{N} at the join).
 3. Body: a paragraph starts where the line is indented (>= 60 px at 400 dpi against the page's left edge; the indent is
    ~110 px) -- the evidence is logged against Runeberg's own blank-line paragraph gaps; centred lines (or 11 pt+) are
    heads (\\chaphead / \\sechead: to be checked at the image, Next item 3).
 4. Words: decisions > residue > txt4 > RB (an OPEN token, flagged `%OPEN id` at its line).  ' and ’ as given.
 5. Divisions: RB sets a word divided at a line end WHOLE at the start of the second line with its hyphen: the hyphen is
    dropped where NB's joined word lacks it (NB keeps a compound's hyphen), else where a capital does not follow and the
    hyphenated form is not attested elsewhere.  A line ending in a hyphen is joined to the next line's first word; over
    a page turn the word is split with % at the turn (house convention).
 6. Note marks: a body token ending in a 1-2 digit numeral after a letter („land1.“), or a read ^N; the k-th mark on a
    page takes the k-th note (\\footnote[k]{}); mismatches are logged, never guessed silently.
 7. Styles: styles.tsv (read) > a decision's style > the detectors (sc bits -> small capitals: precision 276/278;
    ls = 1 -> letterspacing: 90 %; ls = 2 never).  Small capitals \\textsc{}, letterspacing \\emph{} (house convention).
 8. The ø rule (CLAUDE.md, checked against 1907 riksmål): OE below, a REVIEWED list; applied only outside lines that look
    Swedish or German.  ß kept.  — -> ---, – -> --."""
import os, re, sys, difflib, statistics as S, collections as C, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, vote, runeberg
def nz(s): return re.sub(r'[^0-9a-zæøåäöü]', '', (s or '').lower())
def toc():                                   # (printed page, entry) from Runeberg's proofread Indholdsoversyn, PDF 9-10
    out = []; buf = ''
    for n in (9, 10):
        for l in [x.strip() for x in runeberg.text(n).split('\n') if x.strip()][(1 if n == 9 else 0):]:
            buf = (buf + ' ' + l).strip(); m = re.match(r'(.*?)\s+(\d+)$', buf)
            if m: out.append((int(m.group(2)), m.group(1))); buf = ''
            elif re.match(r'.*\s[IVX]+$', buf): buf = ''
    return out
TOC = toc()
POST = [   # (exact text in the body, replacement, why): readings made at the image after every other step
    ('omgang individualviljen som skal gaa av med seiren.\n\nAt digtningen',
     'omgang individualviljen som skal gaa av med seiren.\n\n% The Indholdsoversyn begins chapter 12 here, p. 316: „12. Fortsættelse av den akademiske\n'
     '% transscendental-, moral- og religionsfilosofi i Norge“.  The body prints no head, only a short centred rule\n'
     '% (front reader f1, 2026-11-29; Runeberg, the layer and tesseract all run straight on).  As printed.\n'
     '\\begin{center}\\rule{2cm}{0.4pt}\\end{center}\n\nAt digtningen', 'p. 316: the rule that stands for chapter 12'),
    ('tiltale: En\nFolkefiende. Slik trang hadde Ibsen', 'tiltale: \\emph{En}\n\\emph{Folkefiende}. Slik trang hadde Ibsen',
     'p. 298: „En Folkefiende“ letterspaced (front reader f1, control S5; page-check spot ps01-04); the detectors missed it'),
    ('først og fremst Pontus Wikner, hvis', 'først og fremst \\textsc{Pontus Wikner}, hvis', 'p. 19: small capitals (page check, reader a)'),
    ('filosofer som E. O.\nBurmann, \\textsc{Johan Thyrén}', 'filosofer som \\textsc{E. O.}\n\\textsc{Burmann}, \\textsc{Johan Thyrén}', 'p. 19: small capitals (page check, reader a)'),
    ('\\textsc{Karl Hedvall}, Adolph\n\\textsc{Phalén}, \\textsc{Edw. Petrini}, L. H. Åberg, V. Norström.', '\\textsc{Karl Hedvall}, \\textsc{Adolph}\n\\textsc{Phalén}, \\textsc{Edw. Petrini}, \\textsc{L. H. Åberg}, \\textsc{V. Norström}.', 'p. 19: small capitals (page check, reader a)'),
    ('\\textsc{E. Liljequist}, R. Geijer, \\textsc{Fr. von Schéele}', '\\textsc{E. Liljequist}, \\textsc{R. Geijer}, \\textsc{Fr. von Schéele}', 'p. 19: small capitals (page check, reader a)'),
    ('\\opage{197}W. Norwin offentliggjort', '\\opage{197}W. \\textsc{Norwin} offentliggjort', 'p. 197: small capitals (page check, reader b)'),
    ('nemlig i dr. H. C. Hansen, som i de sidste femaar', 'nemlig i dr. H. C. \\textsc{Hansen}, som i de sidste femaar', 'p. 248: small capitals (page check, reader b)'),
    ('\\emph{psykofysiske} og \\emph{i} det hele', '\\emph{psykofysiske} og i det hele', 'p. 197: „og i“ not letterspaced (page check, reader b)'),
    ('eller\\footnote[1]{Ut fra et logisk synspunkt har jeg søkt at gaa ind paa dette punkt under omtalen av det medtænkte realmoment. Se min Logik 2. oplag s. 85, s. 46 fg.}',
     'eller\\footnote[1]{Se i motsætning til dette f. eks. den indgaaende diskussion av viljesproblemet hos von Liszt, Lehrbuch des deutschen Strafrechts 1903, 12. Aufl. s. 83 ff., 124 ff. Likesom A. Merkel, Finger, Liepmann, Stammler, Moddermann og Jellinek er v. Liszt tilhænger av determinismen.}',
     'p. 325: note 1 had been lost (its lines taken for an orphan) and note 2 set at mark 1 (page check, reader b; the vote\'s lines 82-88)'),
    ('kan faa retsbindende virkning\n', 'kan faa retsbindende virkning\\footnote[2]{Ut fra et logisk synspunkt har jeg søkt at gaa ind paa dette punkt under omtalen av det medtænkte realmoment. Se min Logik 2. oplag s. 85, s. 46 fg.}.\n',
     'p. 325: mark 2 and its stop (page check, reader b)'),
    ('fylke sine skarer . Derfor har det', 'fylke sine skarer . . . . Derfor har det',
     'p. 264, a note: the ellipsis, read by the note reader (the engines kept one dot); one reader, no witness against'),
    ('pisk mig ind under forsagelsens flig. Lær mig', 'pisk mig ind under forsagelsens flig. --- --- --- --- Lær mig',
     'p. 288, a note: the row of dashes in the quotation, read by the note reader; one reader, no witness against'),
    ('kontinuerlighetens etiske seier«2.', 'kontinuerlighetens etiske seier«\\textsuperscript{2}.%\n% The print sets a second mark 2 here for the one note 2 (page check, reader a, 2026-11-30).  As printed.\n',
     'p. 139: a second raised 2, no second note'),
    ('faktisk i naturens husholdning ter sig som en psykofysisk enhet.\n\nDen her sidst behandlede',
     'faktisk i naturens husholdning ter sig som en psykofysisk enhet.\n\n\\begin{center}\\rule{2cm}{0.4pt}\\end{center}\n\nDen her sidst behandlede',
     'p. 216: a short centred rule ends the Danish part (page-check spot ps01-03)'),
    ('\n\n\\parthead{I. DEN SVENSKE FILOSOFI', '\n\n\\begin{center}\\rule{2cm}{0.4pt}\\end{center}\n\n\\parthead{I. DEN SVENSKE FILOSOFI',
     'p. 6: a short centred rule ends the Indledning (page-check spot ps01-02)'),
]
POSTRE = [   # (regex, replacement, why): readings at the image that hold at every site
    (r'\\emph\{([A-Za-zæøåÆØÅ])\}', r'\1', 'a single letter cannot show letterspacing: its \\emph is the detectors\' guess (p. 197: „og \\emph{i}“, page check)'),
    (r'\\emph\{([^{}]*)\}(\s+)((?:[a-zæøå]{1,3}\s+){1,2})\\emph\{(?=[A-Za-zæøåÆØÅ]{2})', r'\\emph{\1\2\3',
     'one letterspaced run, not two: the detectors miss the short words inside a run („\\emph{undergang} og \\emph{fornyelse}“: '
     'the page check read „_undergang og fornyelse i evig rytme ut fra_“, p. 99, 5 sites of 5)'),
    (r'(?<![A-Za-zæøå])o\. 1\.', 'o. l.', '„o. l.“ (og lignende): all three OCRs read the l as 1; the image has the letter (page-check spot ps01-05)'),
]
def sc_names(t):
    """a name in small capitals is one run in the print, initials, „von“ and first name included (page check, reader a,
    p. 19: „<sc>E. O.</sc> <sc>Burmann</sc>, <sc>Johan Thyrén</sc> ... <sc>Fr. von Schéele</sc>“); the detectors often
    caught one word of it.  First names: the first words of the book's own multi-word runs.  Body only."""
    a = t.find('\\mainmatter'); a = a if a >= 0 else 0
    runs = re.findall(r'\\textsc\{([^{}]*)\}', t)
    names = sorted({r.split()[0] for r in runs if len(r.split()) > 1 and re.fullmatch(r'[A-ZÆØÅ][a-zæøåäöüé]+', r.split()[0])})
    if not names: return t
    N = '|'.join(names)
    pre = re.compile(r'(?<![\w.])((?:(?:[A-ZÆØÅ][a-z]{0,2}\.|von|van|de|af|' + N + r')\s+)+)\\textsc\{')
    post = re.compile(r'\\textsc\{((?:[^{}]*\s)?(?:' + N + r'))\}(\s+)([A-ZÆØÅ][\wæøåäöüé\-]+)')
    b_ = t[a:]; k = 0
    b_, k1 = pre.subn(lambda m: '\\textsc{' + m.group(1), b_); b_, k2 = post.subn(lambda m: '\\textsc{' + m.group(1) + m.group(2) + m.group(3) + '}', b_)
    log('post', 0, '-', 'small capitals run over a whole name: %d runs extended back over initials or a first name, %d on to the surname' % (k1, k2))
    return t[:a] + b_
MDEC_IMAGE = {(351, 2): ('0351-151', 'edshjælpere', ').'),
              (165, 2): ('0165-269', 'kristendom«', '.'),    # p. 155: mark 2 after „nye testamentes kristendom«“, then a stop;
              (165, 3): ('0165-303', 'kristendom«', '')}     # mark 3 after „»Indøvelse i kristendom«“ (page check, reader b, and the
                                                             # notes: 2 = bd. 14 s. 39 (Øieblikket), 3 = bd. 12 s. 34 (Indøvelse))   # p. 341: „edshjælpere²).“ -- RB „2).“, TS „*).“ (raised); the
                                                           # spot crop ps01-01 missed the line; RB and TS agree on a raised 2
V = os.path.join(pm.PARTS, 'vote'); LOGD = os.path.join(pm.PARTS, 'draft'); TEX = os.path.join(pm.BOOK, 'transcription.tex')
FIRST, LAST = 11, 373
K = pm.DPI / 254
low = vote.low

# ---- the ø rule: REVIEWED pairs (o-form -> ø-form), riksmål 1907.  Built from --oe; never add a pair whose o-form is
# a word in riksmål, Swedish or German (for/før, lod/lød, Mode/Møde: sense and the image decide, see OE_SITES).
OE = {'ovet': 'øvet'}  # 2026-11-29: --oe gave 13 candidates; read in context, only „K. har ovet paa ham“ (p. 161) is no word.
                      # Words in their context, kept: Spor, bor (3), domme (a Danish title), fore (5: holde fore, ta sig
                      # fore), fort (3), lost / or (English titles), lovens, rotter (sig sammen), sommer, sorger; Folge
                      # (German), moder.  „grundlaget tor vor viden“ (p. 184) is f/t, not ø: SUSPECTS below.
SUSPECTS = {'äasmund': 'Äasmund (Vinje): a Norwegian name, Aasmund? RB Ä kept by sv-shared', 'tor': 'p. 184 „grundlaget tor vor viden“: f read as t? (all readings agree; to the image)'}
OE_SITES = {}        # token id -> ø-form: single sites settled by sense where both forms are words
SWEDISH = re.compile(r'[äöÄÖ]|\b(och|att|icke|ej|är|äfven|blifva|blef|honom|genom|utan|skola|varit)\b')   # not sig/hans/mot/var:
GERMAN = re.compile(r'ß|[üÜ]|\b(und|ist|nicht|die|das|eine?n?|sich|auch|zur|zum|wird|werden|sind|über)\b')  # riksmål has them

def tsv(path):
    L = open(path, encoding='utf-8').read().split('\n'); H = L[0].split('\t')
    return [dict(zip(H, l.split('\t'))) for l in L[1:] if l.strip()]

LOG = []
USE_NDEC = True
STRUCTX = {}                 # (line|head, first token id) -> the whole text read
STRUCT = {}                  # the structure check: (par|head|petit, first token id) -> the reader's answer
OVERRIDE = {'0245-183': ('historie^2.', 'decision b5 read „uni-“ (its box sat on the division above); RB „historie2.“, TS „historie?.“, '
                         'the mark reader „uni-versitets historie^2.“: „vort universitets historie²“ (p. 235)'),
            # the same fault (a body read whose box sat on the line-end half of a divided word), found by listing every
            # decision that reads „…-“ where RB has a whole word (2026-11-29):
            '0299-338': ('patos^2.', 'decision b6 read „ster-“ (the division „ster-|keste“ above); RB „patos2.“, TS „patos?.“, the mark reader „patos^2.“ (p. 289)'),
            '0359-171': ('^2.', 'decision b11 read „unøi-“ (the division above); RB „2.“, NB „2“, TS „*.“: the mark of note 2, the mark reader „unøi-agtigheter^2“ (p. 349)'),
            '0098-043': ('forhaandsdommer,', 'decision b10 „forhaands-“ is right for the line end, but RB set the rest „s-dommer,“ below: „forhaands-|dommer“ (p. 88)'),
            '0098-044': ('', 'joined into 0098-043'),
            # a running-head remnant („IS“, „/“, „r“) whose blind read caught the first word of the line below, which
            # then stood twice („\opage{19}1907. / Stockholm 1907.“: the page check, 2026-11-30); listed by script: every
            # decision on a token no witness read whose text equals a neighbour's
            '0013-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0015-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0017-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0023-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0025-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0027-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0029-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0031-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0033-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0038-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0039-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0045-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0047-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0049-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0051-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0053-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0059-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0223-346': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0356-000': ('', 'a junk box read as its neighbour (page check 2026-11-30)'),
            '0351-152': ('', 'the mark „2).“ of note 2, set at „edshjælpere“ by MDEC_IMAGE'),
            '0165-304': ('', 'the mark „3“ of note 3, set at „kristendom«“ by MDEC_IMAGE'),
            # the last OPEN tokens, settled 2026-11-30 against the line reads and the page check:
            '0055-338': ('transscendentale', 'RB „transscen-dentale“, TS „transscendentale“; the book writes transscendental- throughout'),
            '0209-054': ('', 'a stray „0“ on a line of its own; the structure reader\'s read of the line has none'),
            '0293-411': (',', 'RB „,“ between two page figures in a list „249, 255, 288“'),
            '0342-331': ('?,', 'RB „?,“ after the title „Haben die Naturgesetze Wirklichkeit?“'),
            '0351-151': ('edshjælpere', 'RB and TS agree on the word (TS with its mark „*).“, set by MDEC_IMAGE)'),}
MDEC = {}                    # marks read at the image: (pdf, note) -> (token id | 'none', before, after)
MARKS = {}                   # body(): pdf -> ({token id: (note k, before, after)}, number of notes)
NSTARTS = {}                 # whole-note reads: pdf -> token ids that open a note
NDEC = {}                    # whole-note reads: token id(s) -> (reading, style, how)
ATTESTED = C.Counter()       # hyphenated forms that stand mid-line somewhere (a compound's hyphen)
def log(kind, n, tid, what): n = int(n); LOG.append((kind, str(n), str(n - 10), tid, what))

# ---- NB geometry ----
def tg(e): return e.tag.rsplit('}', 1)[-1]
def nb_lines(n):
    r = ET.parse(os.path.join(pm.PARTS, 'alto', '%04d.xml' % n)).getroot()
    fs = {e.get('ID'): float(e.get('FONTSIZE') or 0) for e in r.iter() if tg(e) == 'TextStyle'}
    raw = []
    for b in r.iter():
        if tg(b) != 'TextBlock': continue
        s = ((b.get('STYLEREFS') or '').split() or ['?'])[0]
        for ln in b:
            if tg(ln) != 'TextLine': continue
            ws = [e for e in ln if tg(e) == 'String' and (e.get('CONTENT') or '').strip()]
            if not ws: continue
            x, y, w, h = [float(ln.get(a)) * K for a in ('HPOS', 'VPOS', 'WIDTH', 'HEIGHT')]
            raw.append(dict(fs=fs.get(s, 0), x0=x, y0=y, x1=x + w, y1=y + h, text=' '.join(e.get('CONTENT') for e in ws)))
    out = [l for k, l in enumerate(raw) if not vote.headline(l['text'], k, len(raw))]
    for i, l in enumerate(out):            # line spacing: notes and petit ~55 px at 400 dpi, body ~78 (NB's font sizes err)
        g = [abs(out[k]['y0'] - l['y0']) for k in (i - 1, i + 1) if 0 <= k < len(out)]
        g = [x for x in g if 30 < x < 100]
        l['sp'] = min(g) if g else None
        l['small'] = (l['sp'] is not None and l['sp'] <= 62) or (0 < l['fs'] <= 8 and (l['sp'] is None or l['sp'] <= 72))
    for i in range(1, len(out)):           # an 8 pt line after a small one stays small (a note's last line, a dropped line)
        if not out[i]['small'] and 0 < out[i]['fs'] <= 8 and out[i - 1]['small']: out[i]['small'] = True
    return out
def nbline_of(b, NBL):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; best = None
    for i, l in enumerate(NBL):
        if l['y0'] - 4 <= cy <= l['y1'] + 4 and l['x0'] - 12 <= cx <= l['x1'] + 12:
            d = abs(cy - (l['y0'] + l['y1']) / 2)
            if best is None or d < best[0]: best = (d, i)
    return best[1] if best else None

# ---- words ----
NUMERAL = re.compile(r'^\^?(\d{1,2}|\*)\)?$|^\d{1,2}(?=[A-ZÆØÅ][a-zæøå])')   # a numeral, or glued to the note's first word („1Se“)            # a note's numeral (i, l, I only where the line hangs)
MARK = re.compile(r'^(.*[^\W\d_][^\w\s]{0,3})(\d{1,2})([^\w\s]*)$')
def split_mark(t):
    """-> (before, mark, after) or None: a note mark glued to a word („land1.“, „»ord«2“) or read as ^N"""
    m = re.fullmatch(r'(.*?)\^(\d{1,2}|\*)(.*)', t)
    if m: return m.group(1), m.group(2), m.group(3)
    m = MARK.match(t)
    if m and not re.search(r'\d', m.group(1)): return m.group(1), m.group(2), m.group(3)
    return None

def apply_decisions(toks, TXT, STYLE, DEC, RES):
    """every decision (and residue reading) on this page, aligned word by word with the tokens around its target: the
    read's first a words are the a tokens before the target, its last b words the b tokens after it (each pair must
    match: same letters, or a SequenceMatcher ratio >= 0.6), the target takes the words between.  Of all (a, b) the one
    with the most matched neighbours wins (+0.5 where the target gets as many words as it has tokens)."""
    pos = {t['id']: i for i, t in enumerate(toks)}
    items = [(k, d['reading'], d['style'], 'dec:' + d['tag']) for k, d in DEC.items()]
    items += [(k, r['second_read'], '', 'residue') for k, r in RES.items() if r['second_read'] not in ('?', '')]
    def cur(i): return (TXT[toks[i]['id']] if TXT[toks[i]['id']] is not None else toks[i]['rb'])
    def ok(i, w):
        if i < 0 or i >= len(toks): return False
        x, y = low(cur(i).replace('^', '')), low(w.replace('^', ''))
        return x == y or (len(x) > 2 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.6)
    def junk(i):       # may a read delete this token?  only one with no lower-case letter (IS, H.-F., °S, •, >), never a numeral
        x = cur(i); return not re.search(r'[a-zæøåäöüé]', x) and not re.fullmatch(r'\W*[\dIil]{1,4}\W*', x)
    for key, reading, style, how in items:
        ids = [i for i in key.split(',') if i in pos]
        if not ids: continue
        reading = re.sub(r'(\S)-\s+/\s+(\S)', r'\1-\2', reading)     # a division over the read's line break
        W = [w for w in reading.split() if w != '/']
        P = sorted(pos[i] for i in ids); p0, p1 = P[0], P[-1]
        best = None
        for a_ in range(0, len(W) + 1):
            if not all(ok(p0 - a_ + q, W[q]) for q in range(a_)): continue
            for b_ in range(0, len(W) - a_ + 1):
                if not all(ok(p1 + 1 + q, W[len(W) - b_ + q]) for q in range(b_)): continue
                mid = W[a_:len(W) - b_]
                if not mid and not all(junk(p) for p in range(p0, p1 + 1)): continue
                sc = a_ + b_ + (0.5 if len(mid) == len(P) else 0) + (0.25 if len(mid) == 1 and len(P) == 1 else 0)
                if best is None or sc > best[0]: best = (sc, a_, b_, mid)
        sc, a_, b_, mid = best
        for q in range(a_):
            i = p0 - a_ + q
            if TXT[toks[i]['id']] is not None and TXT[toks[i]['id']] != W[q]:
                log('nbr-diff', toks[i]['pdf'], toks[i]['id'], 'accepted %r, the read of %s has %r' % (TXT[toks[i]['id']], key, W[q]))
        for q in range(b_):
            i = p1 + 1 + q; w = W[len(W) - b_ + q]
            if TXT[toks[i]['id']] is not None and TXT[toks[i]['id']] != w:
                log('nbr-diff', toks[i]['pdf'], toks[i]['id'], 'accepted %r, the read of %s has %r' % (TXT[toks[i]['id']], key, w))
        got = {}
        tg_ = [p for p in range(p0, p1 + 1)]
        def letters(ws): return low(''.join(re.sub(r'\^\S*', '', w) for w in ws))
        nbw = [W[q] for q in range(a_)] + [W[len(W) - b_ + q] for q in range(b_)]
        if not mid and all(re.fullmatch(r'\W*[\dli]{1,2}\W*', cur(p)) for p in tg_) and any('^' in w for w in nbw):
            m = [re.search(r'\^\S*', w).group() for w in nbw if '^' in w][0]
            got = {p: '' for p in tg_}; got[p0] = m                       # a note mark RB set apart: glued in line_text
            log('dec-mark', toks[p0]['pdf'], key, '%r -> %r (read %r)' % ([cur(p) for p in tg_], m, reading))
        elif len(mid) == len(tg_) and len(tg_) == 1 and (toks[p0]['box2'] or '-' in cur(p0) or p0 == 0 or toks[p0 - 1]['line'] != toks[p0]['line']) \
                and len(letters(mid)) >= 3 and letters([cur(p0)]).endswith(letters(mid)) \
                and letters(mid) != letters([cur(p0)]):
            k_ = len(letters([cur(p0)])) - len(letters(mid)); q = 0; c = 0
            while c < k_ and q < len(cur(p0)):
                if low(cur(p0)[q]): c += 1
                q += 1
            got = {p0: cur(p0)[:q].rstrip('-') + mid[0]}                   # the read saw only the second half of a division
            log('dec-suffix', toks[p0]['pdf'], key, '%r: the read %r is its second half -> %r' % (cur(p0), mid[0], got[p0]))
        elif len(mid) == len(tg_): got = dict(zip(tg_, mid))
        elif not mid and len(tg_) == 1 and re.fullmatch(r'[^\w\s]+', cur(p0)) and a_ and W[a_ - 1].endswith(cur(p0)) \
                and not cur(p0 - 1).endswith(cur(p0)):
            got = {p0: cur(p0)}; toks[p0]['glue'] = True                 # RB set the stop apart: glue it to its word
            log('dec-glue', toks[p0]['pdf'], key, '%r glued to %r (read %r)' % (cur(p0), cur(p0 - 1), W[a_ - 1]))
        elif not mid:
            got = {p: '' for p in tg_}
            log('dec-delete', toks[p0]['pdf'], key, 'the read has nothing for %r (read %r)' % ([toks[p]['rb'] for p in tg_], reading))
        elif difflib.SequenceMatcher(None, letters(mid), letters([cur(p) for p in tg_])).ratio() >= 0.7 or (len(mid) <= len(tg_) + 1 and all(junk(p) or re.search('[°•■]', cur(p)) for p in tg_)):
            got = {p: '' for p in tg_}; got[p0] = ' '.join(mid)
            log('dec-merge', toks[p0]['pdf'], key, '%r -> %r (read %r)' % ([cur(p) for p in tg_], mid, reading))
        else:
            r_ = [(difflib.SequenceMatcher(None, low(w), letters([cur(p) for p in tg_])).ratio(), w) for w in mid]
            if len(tg_) == 1 and max(r_)[0] >= 0.6:
                got = {p0: max(r_)[1]}
                log('dec-partial', toks[p0]['pdf'], key, '%r -> %r, the best of %r (read %r)' % (cur(p0), max(r_)[1], mid, reading))
            else:
                log('dec-miss', toks[p0]['pdf'], key, 'the read does not fit %r: kept (read %r)' % ([cur(p) for p in tg_], reading))
        for p, w in got.items():
            TXT[toks[p]['id']] = w
            if how == 'residue': log('residue', toks[p]['pdf'], toks[p]['id'], 'unsure after two readers: set %r (%s)' % (w, RES[key]['note'][:150]))
        if style:
            comps = style.split('+')
            for p in tg_:
                if len(comps) == 1: STYLE.setdefault(toks[p]['id'], ('dec', comps[0]))
                else:
                    w = got.get(p, '') or ''
                    st = 'smallcaps' if 'smallcaps' in comps and re.match(r'\W*[A-ZÆØÅÄÖ]', w) else ('spaced' if 'spaced' in comps and p == p0 else 'roman')
                    STYLE.setdefault(toks[p]['id'], ('dec', st)); log('style-combo', toks[p]['pdf'], toks[p]['id'], '%s: %r -> %s (read %r)' % (style, w, st, reading))

def line_read(n, toks, TXT, STYLE, first_id, text, stats):
    """a whole printed line (or a head's lines, ' / ' between) read at the image, aligned word by word with RB's tokens
    of the line(s) that begin at first_id: the read's words win; words RB lacks are inserted after their neighbour; a
    line-end half of a divided word that RB set whole on the next line is dropped; a token RB has and the read lacks is
    dropped only when it has no letter"""
    lines = C.OrderedDict()
    for t in toks: lines.setdefault(t['line'], []).append(t)
    order = list(lines); start = next((k for k, ts in lines.items() if any(t['id'] == first_id for t in ts)), None)
    if start is None: return
    nl = text.count(' / ') + 1; i_ = order.index(start)
    cur = lambda t: TXT[t['id']] if TXT[t['id']] is not None else t['rb']
    rd = [low(w) for w in re.sub(r'</?(sc|sp|b)>|\*|\^', '', text.replace(' / ', ' ')).split()]
    def fit(i0):                                   # the box may begin a line above or below the target's line
        T_ = [t for k in order[max(0, i0):i0 + nl] for t in lines[k]]
        return difflib.SequenceMatcher(None, [low(cur(t).replace('^', '')) for t in T_], rd, autojunk=False).ratio()
    i0 = max([x for x in (i_ - 1, i_, i_ + 1) if 0 <= x < len(order)], key=lambda x: (fit(x), x == i_))
    if not any(t['id'] == first_id for k in order[i0:i0 + nl] for t in lines[k]):
        log('line-read?', n, first_id, 'the read %r fits lines that do not hold the target: not applied' % text[:50]); return
    T = [t for k in order[i0:i0 + nl] for t in lines[k]]
    nxt = lines[order[i0 + nl]] if i0 + nl < len(order) else []
    W = []; st = None
    text = re.sub(r'([^\W\d_])- / ([^\W\d_])', r'\1-\2', text)      # a word divided at the end of a read line
    for w in text.replace(' / ', ' ').split():
        sty = 'smallcaps' if '<sc>' in w or st == 'sc' else ('spaced' if '<sp>' in w or st == 'sp' else None)
        if '<sc>' in w and '</sc>' not in w: st = 'sc'
        if '<sp>' in w and '</sp>' not in w: st = 'sp'
        if '</sc>' in w or '</sp>' in w: st = None
        x = re.sub(r'</?(sc|sp|b)>', '', w).replace('*', '')
        if x: W.append((x, sty))
    if W and W[-1][0].endswith('-') and nxt and low(TXT[nxt[0]['id']] or nxt[0]['rb']).startswith(low(W[-1][0])): W = W[:-1]
    A = [low(cur(t).replace('^', '')) for t in T]; B = [low(w.replace('^', '')) for w, _ in W]
    if T and W and A[0] != B[0] and len(B[0]) >= 3 and len(A[0]) > len(B[0]) + 1 and \
            difflib.SequenceMatcher(None, A[0][-len(B[0]):], B[0]).ratio() >= 0.8:     # the line opens with the 2nd half
        c0 = cur(T[0]); keep = len(A[0]) - len(B[0]); q = 0; seen_ = 0
        while seen_ < keep and q < len(c0):
            if low(c0[q]): seen_ += 1
            q += 1
        W[0] = (c0[:q].rstrip('-') + W[0][0], W[0][1]); B[0] = low(W[0][0].replace('^', ''))
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            for q in range(i2 - i1):
                t = T[i1 + q]; w, sty = W[j1 + q]
                if A[i1 + q] == B[j1 + q] and A[i1 + q] != low(w.replace('^', '')): continue     # kept whole (division)
                if cur(t).replace('-', '') == w.replace('-', '') and w != cur(t) and \
                        not (low(w) in ATTESTED and '-' in w): continue    # a hyphen only: the reader's line-end hyphen
                if cur(t) != w: log('line-read', n, t['id'], '%r -> %r' % (cur(t), w)); stats['line-read'] += 1
                TXT[t['id']] = w
                if sty: STYLE[t['id']] = ('struct', sty)
        elif op == 'replace':
            TXT[T[i1]['id']] = ' '.join(w for w, _ in W[j1:j2])
            for t in T[i1 + 1:i2]: TXT[t['id']] = ''
            log('line-read', n, T[i1]['id'], '%r -> %r' % ([cur(t) for t in T[i1:i2]], TXT[T[i1]['id']])); stats['line-read'] += 1
        elif op == 'insert':
            ins = ' '.join(w for w, _ in W[j1:j2])
            if i1: t = T[i1 - 1]; TXT[t['id']] = cur(t) + ' ' + ins
            elif T: t = T[0]; TXT[t['id']] = ins + ' ' + cur(t)
            log('line-insert', n, t['id'] if T else first_id, 'the read has %r, RB nothing' % ins); stats['line-insert'] += 1
        elif op == 'delete':
            for t in T[i1:i2]:
                if not re.search(r'[^\W\d_]', cur(t)): TXT[t['id']] = ''; log('line-read', n, t['id'], '%r dropped (not in the read)' % cur(t))
                else: log('line-read?', n, t['id'], 'RB %r is not in the read %r: kept' % (cur(t), text[:60]))
def dehyphen(t, nbw, attested):
    """a word RB set whole at the start of a line with the division hyphen: -> the word without it, or None (keep)"""
    hs = [m.start() for m in re.finditer(r'(?<=[^\W\d_])-(?=[^\W\d_])', t)]
    if not hs: return None
    if nbw:
        for h in hs:
            if t[:h] + t[h + 1:] == nbw: return t[:h] + t[h + 1:]
        if nbw == t: return None
    h = hs[-1] if len(hs) == 1 else None
    if h is None:                     # two hyphens: the division is the one whose removal makes its segment a word
        lex = vote.lexicon(); ok_ = []
        for h in hs:
            lo_ = max([x + 1 for x in hs if x < h], default=0); hi_ = min([x for x in hs if x > h], default=len(t))
            if low(t[lo_:h] + t[h + 1:hi_]) in lex: ok_.append(h)
        if len(ok_) != 1: return 'AMBIG'
        return t[:ok_[0]] + t[ok_[0] + 1:]
    if t[h + 1].isupper() or low(t) in attested: return None
    return keep_or_join(t[:h], t[h + 1:], 'line')
def keep_or_join(a, b, where):
    """a word divided at a hyphen: joined unless the hyphenated form stands mid-line elsewhere; where both halves are
    words and the joined form is not attested, joined but logged (a compound's own hyphen, e.g. adjective pairs?)"""
    lex = vote.lexicon(); j = a + b
    if low(a + '-' + b) in ATTESTED and low(j) not in lex: return a + '-' + b
    if low(j) not in lex and low(a) in lex and low(re.sub(r'\W+$', '', b)) in lex and len(low(a)) >= 4:
        log('hyphen?', 0, '', '%s: %r joined as %r; both halves are words (a compound hyphen?)' % (where, a + '-' + b, j))
    return j

REALHEAD = re.compile(r'(?i)norden|aall|anath|h\.\s*-?\s*f|191|i9i8|\bkl\b|^\W*[\dIilOoS]{1,4}\W*$')
def lost_lines(n):
    """Runeberg lines that vote.headline dropped as running heads but are text: pagemap.HEAD matches „filos…“ anywhere
    in the first 3 / last 2 lines (p. 8 „1 Filosofien i Sverig l. c. s. 66 fg.“, p. 193 „e. Filosofihistoriske
    arbeider.“).  -> pseudo-tokens (RB only, unvoted: OPEN), class 'lost'."""
    R = runeberg.text(n).split('\n'); ne = [i for i, l in enumerate(R) if l.strip()]; out = []
    for k, i in enumerate(ne):
        l = R[i].strip()
        if not vote.headline(l, k, len(ne)): continue
        if (k < 3 and REALHEAD.search(l)) or (k >= len(ne) - 2 and (re.search(vote.SIG, l) or re.fullmatch(r'\W*[\dIilOoS]{1,2}\W*', l))): continue
        for j, w in enumerate(l.replace('\t', ' ').split()):
            out.append(dict(id='%04d-L%02d-%02d' % (n, k, j), pdf=str(n), zone='body', line=str(i), rb=w, nb='', ts='', cls4='lost',
                            txt4='', box='', boxkind='', box2='', sc='0', ls='0', lost=True))
    return out

def build():
    T = tsv(os.path.join(V, 'tokens4.tsv'))
    PAGES = C.defaultdict(list)
    for t in T: PAGES[int(t['pdf'])].append(t)
    DEC = {r['id']: r for r in tsv(os.path.join(V, 'decisions.tsv'))}
    sf2 = os.path.join(V, 'decisions-struct.tsv')                   # whole-line reads of the structure check: later, so they win
    if os.path.exists(sf2):
        for r in tsv(sf2):
            for k_ in [k for k in DEC if set(k.split(',')) & set(r['id'].split(','))]: del DEC[k_]
            DEC[r['id']] = r
    STRUCT.clear()
    st_ = os.path.join(V, 'struct.tsv'); STRUCTX.clear()
    if os.path.exists(st_):
        for r in tsv(st_):
            STRUCT[(r['kind'], r['id'])] = r['answer']
            if r['kind'] in ('line', 'head') and r['text'].strip(): STRUCTX[(r['kind'], r['id'])] = r['text']
    RES = {r['id']: r for r in tsv(os.path.join(pm.PARTS, 'sheets', 'residue.tsv'))}
    STY = {r['id']: r['style'] for r in tsv(os.path.join(V, 'styles.tsv'))}
    sf = os.path.join(V, 'notestarts.tsv'); NSTARTS.clear()
    if os.path.exists(sf) and USE_NDEC:
        for r in tsv(sf): NSTARTS.setdefault(int(r['pdf']), set()).add(r['id'])
    mf = os.path.join(V, 'marks-dec.tsv'); MDEC.clear()
    if os.path.exists(mf) and USE_NDEC:
        for r in tsv(mf): MDEC[(int(r['pdf']), int(r['note']))] = (r['id'], r['before'], r['after'])
    MDEC.update(MDEC_IMAGE)
    nf = os.path.join(V, 'notes-dec.tsv')
    NDEC.clear(); NDEC.update({r['id']: (r['reading'], r['style'], r['how']) for r in tsv(nf)} if os.path.exists(nf) and USE_NDEC else {})
    # hyphenated forms that stand in the middle of a line somewhere: a compound's hyphen, kept
    attested = C.Counter()
    for n, ts in PAGES.items():
        prev = None
        for t in ts:
            if prev == t['line'] and re.search(r'\w-\w', t['rb']): attested[low(t['rb'])] += 1
            prev = t['line']
    pages = {}; ATTESTED.update(attested)
    stats = C.Counter(); prev_notes = False
    for n in range(FIRST, LAST + 1):
        toks = PAGES.get(n, [])
        lost = lost_lines(n)
        if lost:
            toks = sorted(toks + lost, key=lambda t: int(t['line']))       # stable: the tokens keep their order in a line
            log('lost-line', n, lost[0]['id'], 'RB line dropped by vote.headline restored (unvoted): %r' % ' '.join(t['rb'] for t in lost))
        if not toks: log('empty-page', n, '', 'no tokens'); continue
        TXT = {t['id']: (t['txt4'] if t['txt4'] != '' else None) for t in toks}
        STYLE = {}
        apply_decisions(toks, TXT, STYLE, {k: v for k, v in DEC.items() if k[:4] == '%04d' % n},
                        {k: v for k, v in RES.items() if k[:4] == '%04d' % n})
        top = C.OrderedDict()
        for t in toks: top.setdefault(t['line'], []).append(t)
        for ln, ts in list(top.items())[:3]:        # what is left of a running head: „IS“ (odd pages 3-51), „/“, „H.-F. Kl.“
            if int(ln) <= 9 and ' '.join(t['rb'] for t in ts) in ('IS', '/', 'H.-F. Kl.', 'igi8 No. i.'):
                for t in ts:
                    if TXT[t['id']] is None: TXT[t['id']] = ''; log('junk', n, t['id'], 'running-head remnant %r dropped' % t['rb'])
        for tid, (rd, why) in OVERRIDE.items():       # single decisions found wrong later, each with its evidence
            if tid in TXT: TXT[tid] = rd; log('override', n, tid, '%r: %s' % (rd, why))
        for key, (rd, sty, how) in NDEC.items():     # the whole-note reads (notescore.py): words, then styles
            if key.startswith('after:'):              # words the readers saw that RB lacks: after token X
                x = key[6:]
                if x[:4] == '%04d' % n and x in TXT and TXT[x] is not None: TXT[x] = TXT[x] + ' ' + rd; log('note-insert', n, x, 'inserted after %r: %r' % (TXT[x], rd))
                continue
            ids = key.split(',')
            if ids[0][:4] != '%04d' % n or ids[0] not in TXT: continue
            TXT[ids[0]] = rd
            for i in ids[1:]:
                if i in TXT: TXT[i] = ''
            for i in ids: STYLE[i] = ('note', sty)
            stats['note-read'] += 1
        for (kind_, sid_), ans_ in STRUCT.items():    # read at the image: the box held a running head or blank paper
            if kind_ == 'junk':
                for i in sid_.split(','):
                    if i in TXT and i[:4] == '%04d' % n: TXT[i] = ''; log('junk', n, i, 'read at the image: %s' % ans_)
        for (kind_, sid_), ans_ in STRUCTX.items():   # whole lines / heads read at the image (structure check)
            if kind_ in ('line', 'head') and sid_[:4] == '%04d' % n:
                line_read(n, toks, TXT, STYLE, sid_, ans_, stats)
        for t in toks:
            if TXT[t['id']] is None:
                TXT[t['id']] = t['rb']; t['open'] = True; stats['open'] += 1
                log('open', n, t['id'], 'no decision: RB %r kept (NB %r, TS %r; %s)' % (t['rb'], t['nb'], t['ts'], t['cls4']))
            if t['id'] in OE_SITES: TXT[t['id']] = OE_SITES[t['id']]
        # lines and their NB line
        NBL = nb_lines(n); lines = C.OrderedDict()
        for t in toks: lines.setdefault(int(t['line']), []).append(t)
        L = []
        for ln, ts in lines.items():
            vv = C.Counter()
            for t in ts:
                if t['boxkind'] == 'exact' and t['box']:
                    i = nbline_of([float(v) for v in t['box'].split(',')], NBL)
                    if i is not None: vv[i] += 1
            L.append(dict(rb=ln, toks=ts, nb=vv.most_common(1)[0][0] if vv else None))
        last = -1
        for l in L:                     # NB lines run down the page: a line mapped above its predecessor is mis-aligned
            if l['nb'] is not None:
                if l['nb'] < last: stats['map-back'] += 1; l['nb'] = None
                else: last = l['nb']
        wide = [l for l in NBL if l['fs'] >= 9 and l['x1'] - l['x0'] > 0.8 * max(x['x1'] - x['x0'] for x in NBL)] or NBL
        LE, RE = S.median(l['x0'] for l in wide), S.median(l['x1'] for l in wide)
        for l in L:
            a = NBL[l['nb']] if l['nb'] is not None else None; l['a'] = a
            l['small'] = a['small'] if a else None
        for i, l in enumerate(L):                   # unmapped lines: the type size of their neighbours
            if l['small'] is None:
                nb_ = [L[j]['small'] for j in (i - 1, i + 1) if 0 <= j < len(L) and L[j]['small'] is not None]
                l['small'] = all(nb_) if nb_ else False
        j = max([i for i, l in enumerate(L) if not l['small']], default=-1)
        tab = [i for i, l in enumerate(L) if any(t['zone'] == 'note' for t in l['toks'])]
        # the notes begin after the rule.  In the small-type run at the foot: the first line that opens with a numeral
        # (at the run's head, or after a gap >= 1.5 x the run's line spacing), or -- a note running over from the page
        # before -- a line after a gap >= 2.4 x (the rule; NB drops a line now and then, which makes a gap of ~2 x).
        # Lines of the run above it are body in small type (petit: quotations, summaries).  Never right after a head.
        reg = [i for i in range(j + 1, len(L))]
        has_mark = any(split_mark(TXT[t['id']] or '') for l in L[:j + 1] for t in l['toks'])
        if j >= 0 and not reg or (reg and j >= 0):    # the last full-size line may itself be a note NB set at body size
            tx = [TXT[t['id']] for t in L[j]['toks']]
            ys_ = [L[k]['a']['y0'] for k in range(j) if L[k]['a']]
            if L[j]['a'] and ys_ and NUMERAL.match(tx[0]) and len(tx) > 1 and tx[1][:1].isupper() and L[j]['a']['y0'] - ys_[-1] >= 100:
                reg = [j] + reg; j -= 1; log('zone', n, L[j + 1]['toks'][0]['id'], 'a numeral line after the rule at body size taken as a note: %r' % ' '.join(tx)[:50])
        ys = [(i, L[i]['a']['y0']) for i in range(len(L)) if L[i]['a']]
        sp = [b_[1] - a_[1] for a_, b_ in zip(ys, ys[1:]) if a_[0] > j and b_[0] > j and b_[1] > a_[1]]
        msp = S.median(sp) if sp else 57
        z = None; first = True
        for i in reg:
            if not L[i]['a']: continue
            num = bool(NUMERAL.match(TXT[L[i]['toks'][0]['id']] or ''))
            prev = [(k_, y) for k_, y in ys if k_ < i]
            gap = (L[i]['a']['y0'] - prev[-1][1]) if prev else None
            after_head = bool(prev) and L[prev[-1][0]]['a']['fs'] >= 11
            if first:                                   # the body -> small-type step: the rule, if it is the notes
                if num or (gap and gap >= 100 and (prev_notes or has_mark) and not after_head) or (gap is None and prev_notes): z = i
            elif (num and gap and gap >= 1.5 * msp) or (gap and gap >= 2.4 * msp and prev_notes and not after_head): z = i
            first = False
            if z is not None:
                while z - 1 in reg and not L[z - 1]['a']: z -= 1      # unmapped lines just above go with it
                break
        if z is None: z = len(L)
        for i in range(len(L)):                  # a note line NB lost (no geometry): a numeral, then a capital, at the foot
            tx = [TXT[t['id']] for t in L[i]['toks']]
            if i < z and L[i]['a'] is None and NUMERAL.match(tx[0]) and len(tx) > 1 and tx[1][:1].isupper() \
                    and all(L[k]['a'] is None or L[k]['small'] for k in range(i, len(L))):
                log('zone', n, L[i]['toks'][0]['id'], 'note line without NB geometry taken as a note: %r' % ' '.join(tx)[:60]); z = i; break
        if reg and z != reg[0]: log('petit', n, L[reg[0]]['toks'][0]['id'], '%d small-type line(s) above the notes set as body (petit): %r'
                                    % (min(z, len(L)) - reg[0], ' '.join(t['rb'] for t in L[reg[0]]['toks'])[:60]))
        for i, l in enumerate(L):
            l['zone'] = 'note' if i >= z else 'body'
            if l['zone'] == 'body' and l['small'] and i > j: l['petit'] = True
        prev_notes = z < len(L)
        if tab and tab[0] != z: log('zone', n, '', 'note zone from line %d by type size and the rule gap, RB tab from line %d' % (z, tab[0]))
        cx = [l['a']['x0'] for l in L if l['zone'] == 'note' and l['a'] and not NUMERAL.match(TXT[l['toks'][0]['id']] or '')]
        NLE = S.median(cx) if cx else None          # the note block's left edge: continuation lines (the numeral hangs)
        ns_ = NSTARTS.get(n)
        if ns_ is not None:                  # a read note start inside a line: split the line there (RB ran notes together)
            L2 = []
            for l in L:
                ks = [k for k, t in enumerate(l['toks']) if k and t['id'] in ns_] if l['zone'] == 'note' else []
                if not ks: L2.append(l); continue
                cut = [0] + ks + [len(l['toks'])]
                for a_, b_ in zip(cut, cut[1:]):
                    part = dict(l); part['toks'] = l['toks'][a_:b_]; L2.append(part)
                for k in ks:
                    pre = l['toks'][:k] if k == ks[0] else []
                    if pre and len(pre) <= 2 and all(len(TXT[t['id']] or '') <= 2 for t in pre) and l['toks'][0]['id'] not in ns_:
                        for t in pre: log('note-numeral', n, t['id'], '%r before a read note start: the misread numeral, dropped' % TXT[t['id']]); TXT[t['id']] = ''
                        L2[-len(ks) - 1]['toks'] = []
                    else: log('note-split', n, l['toks'][k]['id'], 'a note starts inside RB\'s line: split before %r' % TXT[l['toks'][k]['id']])
            L = [l for l in L2 if l['toks']]
        for i, l in enumerate(L):
            a = l['a']; first = l['toks'][0]
            if l['zone'] == 'note' and ns_ is not None:      # the whole-note read's own note starts (notescore.py)
                l['nstart'] = first['id'] in ns_
                continue
            if l['zone'] == 'note':
                hang = a is not None and NLE is not None and a['x0'] < NLE - 18
                num = bool(NUMERAL.match(TXT[first['id']] or first['rb']))
                inset = a is not None and NLE is not None and a['x0'] > NLE + 15
                l['nstart'] = (num and not inset) or (hang and len(TXT[first['id']]) <= 3)
                if num and not l['nstart']: log('note-start?', n, first['id'], 'note line opens with %r but does not hang' % TXT[first['id']])
                if hang and not l['nstart']: log('note-start?', n, first['id'], 'note line hangs but opens with %r' % TXT[first['id']])
            else:
                ind = (a['x0'] - LE) if a else None; rg = (RE - a['x1']) if a else None
                l['head'] = (first.get('lost') and bool(re.fullmatch(r'[a-zæø]\. [A-ZÆØÅ].*\.', ' '.join(t['rb'] for t in l['toks'])))) or \
                    bool(a) and (a['fs'] >= 11 or (ind > 140 and rg > 140 and abs(ind - rg) < 0.3 * max(ind, rg) + 40))
                l['par'] = bool(a) and 60 <= ind <= 220 and not l['head']
                l['ind'] = ind; l['rg'] = rg
                gap = (l['rb'] - L[i - 1]['rb']) if i else None
                if a is None: stats['body-unmapped'] += 1
                if i and gap is not None and L[i - 1]['zone'] == 'body':
                    stats[('par', l['par'], gap >= 3)] += 1
                    if l['par'] != (gap >= 3) and not l['head'] and not L[i - 1].get('head'):
                        log('par?', n, first['id'], 'NB indent %s px says %s, RB gap %d says %s: %r'
                            % ('%.0f' % ind if ind is not None else '?', 'paragraph' if l['par'] else 'no', gap,
                               'paragraph' if gap >= 3 else 'no', ' '.join(t['rb'] for t in l['toks'])[:60]))
                if (a is None or ind > 220) and gap is not None and gap >= 3: l['par'] = True   # no or odd geometry: RB's gap
                sa = STRUCT.get(('par', first['id']))
                if sa in ('indented', 'flush'): l['par'] = sa == 'indented'; l['par_read'] = True
                sh = STRUCT.get(('head', first['id']))
                if sh is not None and not l['head'] and 'verse' not in sh and 'centred' in sh: l['head'] = True
        for i, l in enumerate(L):                    # the structure check's answers on heads and petit
            if l['zone'] != 'body': continue
            sh = STRUCT.get(('head', l['toks'][0]['id']))
            if sh is not None:
                j = i
                while j + 1 < len(L) and L[j + 1].get('head') and not STRUCT.get(('head', L[j + 1]['toks'][0]['id'])): j += 1
                for k in range(i, j + 1):
                    L[k]['head_ans'] = sh
                    if 'verse' in sh: L[k]['head'] = True; L[k]['verse'] = True
                    elif 'centred' not in sh: L[k]['head'] = False         # read: not a centred head
                    else: L[k]['head'] = True
            sp = STRUCT.get(('petit', l['toks'][0]['id']))
            if sp is not None and 'small' not in sp:
                k = i
                while k < len(L) and L[k].get('petit'): L[k]['petit'] = False; k += 1
        for i, l in enumerate(L):                    # the Indholdsoversyn (RB PROOFREAD, pp. V-VI) names every head and its page:
            if l['zone'] != 'body' or l.get('head'): continue    # a body line that opens a TOC entry of this page is a head
            lt = nz(' '.join(TXT[t['id']] or '' for t in l['toks']))
            for p_, e_ in TOC:
                if abs(p_ - (n - 10)) <= 1 and len(lt) >= 12 and lt[:2] == nz(e_)[:2] and difflib.SequenceMatcher(None, lt, nz(e_)[:len(lt)]).ratio() >= 0.85:
                    l['head'] = True; log('toc-head', n, l['toks'][0]['id'], 'a head by the Indholdsoversyn (p. %d): %r' % (p_, e_[:60])); break
        # divisions inside the page
        for i, l in enumerate(L):
            for k, t in enumerate(l['toks']):
                tx = TXT[t['id']]
                if k == 0 and i > 0 and L[i - 1]['zone'] == l['zone'] and not (l.get('nstart') or l.get('head')):
                    d = dehyphen(tx, t['nb'] if t['box2'] else '', attested)
                    if d == 'AMBIG': log('division?', n, t['id'], 'two hyphens, none matches NB: %r kept' % tx)
                    elif d: TXT[t['id']] = d; stats['division'] += 1
                    elif d is None and re.search(r'\w-\w', tx) and t['box2']: log('division-kept', n, t['id'], 'hyphen kept: %r (NB %r)' % (tx, t['nb']))
        for i, l in enumerate(L):                    # a line that ends in a hyphen: join the next line's first word
            last = l['toks'][-1]; tx = TXT[last['id']]
            if i + 1 < len(L) and re.search(r'[^\W\d_]-$', tx) and L[i + 1]['zone'] == l['zone'] and not L[i + 1].get('nstart'):
                nx = L[i + 1]['toks'][0]; ny = TXT[nx['id']]
                if len(low(ny)) > len(low(tx)) and low(ny).startswith(low(tx)):     # RB also set the word whole below
                    TXT[last['id']] = ''; log('join', n, last['id'], '%r dropped: %r below is the whole word' % (tx, ny)); continue
                if ny[:1].isupper() and not tx[:1].isupper():   # „ster-“ + „De“: a line lost between? not joined
                    log('join?', n, last['id'], '%r at a line end, %r below: not joined (a line or word missing?)' % (tx, ny)); continue
                TXT[last['id']] = tx[:-1] + ny if (ny[:1].islower()) else tx + ny
                TXT[nx['id']] = ''; last['joined'] = nx['id']; stats['join'] += 1
                log('join', n, last['id'], '%r + %r -> %r' % (tx, ny, TXT[last['id']]))
        # styles
        for t in toks:
            st = STY.get(t['id']) or (STYLE.get(t['id'], (None, None))[1]) or \
                 ('smallcaps' if t['sc'] not in ('', '0') else ('spaced' if t['ls'] == '1' else 'roman'))
            if '+' in st: st = next((x for x in ('smallcaps', 'spaced', 'italic', 'bold') if x in st.split('+')), 'roman')
            if st not in ('roman', 'smallcaps', 'spaced', 'bold', 'italic'): log('style?', n, t['id'], 'style %r read as roman' % st); st = 'roman'
            t['style'] = st
        for l in L:      # sv-shared / sv-ts kept RB's ä ö ü against NB = TS's å ø a o: right in Swedish and German, but in a
            for t in l['toks']:          # Norwegian line RB's ö is a misread ø („förste“, „söndenfor“; p. 79, 37 ...)
                if t['cls4'] not in ('sv-shared', 'sv-ts') or TXT[t['id']] != t['txt4']: continue
                rest = ' '.join(TXT[x['id']] for x in l['toks'] if x is not t)
                if re.search('[äöüÄÖÜß]', rest) or SWEDISH.search(rest) or GERMAN.search(rest): continue
                x = TXT[t['id']]
                if re.search('[äÄ]', x) and not re.search('[öüÖÜ]', x) and not GERMAN.search(rest) and not re.search('[åÅ]', rest) \
                        and any(low(x.replace('ä', c_).replace('Ä', c_.upper())) in vote.lexicon() for c_ in 'aæ'):
                    log('suspect-ä', n, t['id'], '%r in a line with no other Swedish or German mark (a title, or a misread a/æ/à?)' % x)
                if not re.search('[öÖ]', x) or re.search('[äüÄÜ]', x): continue      # only ö for ø: titles keep their ä
                y = x.replace('ö', 'ø').replace('Ö', 'Ø')
                alt = [y] if (t['ts'] == y and t['nb'] == y) or low(y) in vote.lexicon() else []
                if alt:
                    log('sv-norw', n, t['id'], '%r -> %r: a Swedish letter in a Norwegian line (NB %r, TS %r)' % (TXT[t['id']], alt[0], t['nb'], t['ts']))
                    TXT[t['id']] = alt[0]; stats['sv-norw'] += 1
        for l in L:                                   # the ø rule (OE), outside Swedish and German lines
            line = ' '.join(TXT[t['id']] for t in l['toks'])
            if SWEDISH.search(line) or GERMAN.search(line): continue
            for t in l['toks']:
                x = TXT[t['id']]; m = re.fullmatch(r'(\W*)([^\W\d_]+)(\W*)', x)
                if m and m.group(2).lower() in OE:
                    y = OE[m.group(2).lower()]; y = y[0].upper() + y[1:] if m.group(2)[0].isupper() else y
                    TXT[t['id']] = m.group(1) + y + m.group(3); stats['oe'] += 1; log('oe', n, t['id'], '%r -> %r (the ø rule)' % (x, TXT[t['id']]))
                if m and m.group(2).lower() in SUSPECTS: log('suspect', n, t['id'], SUSPECTS[m.group(2).lower()])
        pages[n] = dict(L=L, TXT=TXT)
    return pages, stats

# ---- LaTeX ----
def esc(s):
    s = s.replace('\\', '\\textbackslash{}')
    s = re.sub(r'([%&#$_{}])', r'\\\1', s).replace('~', '\\textasciitilde{}').replace('^', '')
    s = s.replace('■', '[?]')                               # OCR debris in an OPEN token (no glyph)
    return s.replace('—', '---').replace('–', '--')
def wrap(t, style):
    if style not in ('smallcaps', 'spaced', 'italic', 'bold') or not re.search(r'[^\W\d_]', t): return esc(t)
    m = re.fullmatch(r'([^\w]*)(.*?[\w.])([^\w.]*)', t)
    pre, core, post = (m.group(1), m.group(2), m.group(3)) if m else ('', t, '')
    if style == 'smallcaps':
        if core.isupper() and len(re.sub(r'\W', '', core)) > 1: core = core[0] + core[1:].lower()
        return esc(pre) + '\\textsc{' + esc(core) + '}' + esc(post)
    cmd = {'spaced': 'emph', 'italic': 'textit', 'bold': 'textbf'}[style]
    return esc(pre) + '\\%s{' % cmd + esc(core) + '}' + esc(post)
def merge_runs(s):
    for c in ('emph', 'textsc', 'textit', 'textbf'):
        s = re.sub(r'\\%s\{([^{}]*)\}([ \n]+)\\%s\{' % (c, c), lambda m: '\\%s{%s%s' % (c, m.group(1), m.group(2)), s)
        s = re.sub(r'\\%s\{([^{}]*)\}([ \n]+)\\%s\{' % (c, c), lambda m: '\\%s{%s%s' % (c, m.group(1), m.group(2)), s)
    return s
def assign_marks(n, bl, TXT, nn):
    """-> {token id: (k, before, after)}: where each of the page's nn notes is marked.  A mark whose numeral is a free
    note number takes that note; the rest go by order between their neighbours; a note still without a mark gets a
    token between its neighbours' marks that ends in a letter the OCR makes of a superscript 1 (i l I 1 ' *) where the
    word without it is in the lexicon and the word with it is not („ordi.“): logged mark-guess, to check at the image."""
    toks = [t for l in bl for t in l['toks'] if TXT[t['id']]]
    cand = [(i, t, split_mark(TXT[t['id']])) for i, t in enumerate(toks)]
    cand = [(i, t, sm) for i, t, sm in cand if sm]
    got = {}; used = set(); left = []
    for i, t, sm in cand:
        d = int(sm[1]) if sm[1].isdigit() else None
        if d and 1 <= d <= nn and d not in used and all(d > k for k, _ in got.values() if True) and \
           all(j < i for j, (k, _) in ((j, got[toks[j]['id']]) for j in range(len(toks)) if toks[j]['id'] in got)):
            got[t['id']] = (d, sm); used.add(d)
        else: left.append((i, t, sm))
    pos = {t['id']: i for i, t in enumerate(toks)}
    for i, t, sm in left:                                 # by order: the free note number between its neighbours
        lo = max([k for tid, (k, _) in got.items() if pos[tid] < i], default=0)
        hi = min([k for tid, (k, _) in got.items() if pos[tid] > i], default=nn + 1)
        free = [k for k in range(lo + 1, hi) if k not in used]
        if free:
            got[t['id']] = (free[0], sm); used.add(free[0])
            log('mark-number', n, t['id'], 'mark %r set as note %d' % (sm[1], free[0]))
        else: log('mark-extra', n, t['id'], 'a mark %r and no free note (%d on the page): left as text' % (TXT[t['id']], nn))
    lex = vote.lexicon()
    for (n_, k), (tid, before, after) in MDEC.items():      # marks read at the image (markscore.py) come first
        if n_ != n or k > nn: continue
        old_ = [x for x, (kk, _) in got.items() if kk == k]
        for x in old_: del got[x]
        used.discard(k)
        if tid != 'none' and tid in pos:
            got[tid] = (k, (before if before else TXT[tid], str(k), after)); used.add(k)
            log('mark-read', n, tid, 'note %d: mark read at the image after %r' % (k, before))
        else: used.add(-k)                                  # read: no mark there; leave it for MARK NOT FOUND, unguessed
    for k in range(1, nn + 1):
        if k in used or -k in used: continue
        lo = max([pos[tid] for tid, (kk, _) in got.items() if kk < k], default=-1)
        hi = min([pos[tid] for tid, (kk, _) in got.items() if kk > k], default=len(toks))
        MW = re.compile(r"(.*[^\W\d_][^\w\s]{0,2}?)([\d*!¹])([^\w\s]*)")
        for how in ('year', 'nbts', 'lone', 'glued'):
            for i in range(lo + 1, hi):
                t = toks[i]; x = TXT[t['id']]
                if t['id'] in got or not x: continue
                if how == 'nbts' and not re.search(r'\d', x):         # NB or TS saw a mark RB dropped („ord*“, „ord1.“)
                    w = [y for y in (t['nb'], t['ts']) if y and MW.fullmatch(y) and low(MW.fullmatch(y).group(1)) == low(x)
                         and (MW.fullmatch(y).group(1) + MW.fullmatch(y).group(3)).startswith(x)]
                    if w:
                        m = MW.fullmatch(w[0]); pun = re.search(r'[^\w\s]*$', x).group()
                        before, after = (x[:len(x) - len(pun)], pun) if m.group(3) else (x, '')
                        got[t['id']] = (k, (before, str(k), after)); used.add(k)
                        log('mark-guess', n, t['id'], 'note %d: mark from %r (RB %r; check at the image)' % (k, w[0], x)); break
                if how == 'lone' and re.fullmatch(r'[\d*]{1,2}([.,;:]?)', x) and i > 0 and ('*' in t['nb'] or not re.search(r'\d', t['ts'])):
                    got[t['id']] = (k, ('', str(k), re.fullmatch(r'[\d*il]{1,2}([.,;:]?)', x).group(1))); used.add(k); t['glue'] = True
                    log('mark-guess', n, t['id'], 'note %d: the lone %r (NB %r, TS %r) taken as its mark (check at the image)' % (k, x, t['nb'], t['ts'])); break
                if how == 'year':                # a year with the mark glued on („18901.“: 1890 and note 1; ocrdiff, p. 177)
                    m = re.fullmatch(r'(\(?1[5-9]\d\d)(\d)([^\w\s]*)', x)
                    if m and int(m.group(2)) == k:
                        got[t['id']] = (k, (m.group(1), str(k), m.group(3))); used.add(k)
                        log('mark-guess', n, t['id'], 'note %d: %r read as the year %s and the mark (check at the image)' % (k, x, m.group(1))); break
                if how == 'glued':
                    m = re.fullmatch(r"(.*[^\W\d_][^\w\s]{0,2})([ilI'’])([^\w\s]*)", x)
                    if m and low(m.group(1)) in lex and low(x) not in lex:
                        got[t['id']] = (k, (m.group(1), str(k), m.group(3))); used.add(k)
                        log('mark-guess', n, t['id'], 'note %d: mark taken to be the %r of %r (check at the image)' % (k, m.group(2), x)); break
            if k in used: break
    return {tid: (k, sm[0], sm[2]) for tid, (k, sm) in got.items()}
def line_text(l, TXT, notes=None, n=0, assign=None):
    out = []
    for t in l['toks']:
        tx = TXT[t['id']]
        if tx == '': continue
        if '"' in tx:      # Runeberg's straight quote: the print's „…“ (92 closing, 1 opening in the body)
            tx = re.sub(r'^([(\[]?)"', r'\1„', tx).replace('"', '“')
        if (t.get('glue') or re.fullmatch(r'[,.;:!?)]+', tx)) and out and not (assign and t['id'] in assign):
            out[-1] += esc(tx); continue           # punctuation RB set apart („raadgivere ;“) goes to its word
        if assign and t['id'] in assign:
            k, before, after = assign[t['id']]
            x = wrap(before, t['style']) + '\\footnote[%d]{%s}' % (k, notes[k - 1]) + esc(after)
            if not before and out: out[-1] += x
            else: out.append(x)
            continue
        out.append(wrap(tx, t['style']))
    s = ' '.join(out)
    s = re.sub(r' (\\footnote\[\d+\])', r'\1', s)            # a mark RB set apart, now glued to its word
    op = [t['id'] for t in l['toks'] if t.get('open')]
    return s, op
def body(pages):
    # notes first: every page's notes as text; continuations go to the last note of the page before
    NOTES = {}; prev_n = None
    for n, P in pages.items():
        L, TXT = P['L'], P['TXT']; notes = []; cont = []
        for l in L:
            if l['zone'] != 'note': continue
            if l.get('nstart'):
                first = l['toks'][0]; ft = TXT[first['id']]; m = NUMERAL.match(ft)
                lab = m.group() if m else ''
                if lab: TXT[first['id']] = ft[len(lab):]                # the numeral is the note's, not its text
                s, op = line_text(l, TXT)
                if lab: TXT[first['id']] = ft
                notes.append(dict(lab=lab.strip('^)'), parts=[s], open=op, id=first['id']))
                continue
            s, op = line_text(l, TXT)
            if False: pass
            elif notes: notes[-1]['parts'].append(s); notes[-1]['open'] += op
            else: cont.append((s, op))
        nmarks = sum(1 for l in L if l['zone'] == 'body' for t in l['toks'] if split_mark(TXT[t['id']] or ''))
        pend = NOTES.get(prev_n) if prev_n is not None else None
        if cont and nmarks > len(notes) and (not pend or re.search(r'[.!?»«“)]\}?$', pend[-1]['parts'][-1].strip())):
            notes.insert(0, dict(lab='', parts=[s for s, op in cont], open=sum((op for s, op in cont), []), id=''))
            log('note-nonum', n, '', 'small type after the rule with no numeral, and a mark on the page: taken as note 1: %r' % cont[0][0][:60])
            cont = []
        if cont:
            if prev_n is not None and NOTES.get(prev_n):
                last = NOTES[prev_n][-1]; last['parts'].append('\\opage{%d}' % (n - 10) + cont[0][0]); last['open'] += cont[0][1]
                for s, op in cont[1:]: last['parts'].append(s); last['open'] += op
                last['over'] = n - 10
            else: log('note-orphan', n, '', 'note lines with no note to continue: %r' % cont[0][0][:60])
        for k, x in enumerate(notes):
            if x['lab'] and x['lab'] not in (str(k + 1), 'i', 'l', 'I'): log('note-label', n, x['id'], 'note %d printed %r?' % (k + 1, x['lab']))
            if not x['lab']: log('note-label', n, x['id'], 'note %d: no numeral read' % (k + 1))
        NOTES[n] = notes; prev_n = n
    def join_parts(ps):
        s = ''
        for p in ps:
            q = re.sub(r'^\\opage\{\d+\}', '', p)
            if s.endswith('-') and re.match(r'[^\W\d_]', q) and q[:1].islower(): s = s[:-1] + p     # a division in a note
            else: s = (s + ' ' + p) if s else p
        return s
    NUMH = re.compile(r'^(?:\\[a-z]+\{)?([IVX]+|\d{1,2}|[a-zæø])\.\s')
    out = []; pend_page = None; lastsec = ['']
    def text_line(t, coms=()):
        nonlocal pend_page
        for c in coms: out.append('% ' + c)
        if pend_page is not None:
            out.append('%% --- p. %d ---' % pend_page); t = '\\opage{%d}' % pend_page + t; pend_page = None
        out.append(t)
    def par():
        if out and out[-1] != '' and not out[-1].endswith('%'): out.append('')
    def head_group(hs, n, TXT, texts, marks):
        parts = [line_text(h, TXT, texts, n, marks) for h in hs]; op = sum((q[1] for q in parts), [])
        lines = [q[0] for q in parts]
        ans = hs[0].get('head_ans')
        if (ans and 'verse' in ans) or (not ans and not NUMH.match(lines[0]) and not re.sub(r'[\W\d_]', '', re.sub(r'\\[a-z]+', '', lines[0])).isupper()):
            log('verse', n, hs[0]['toks'][0]['id'], 'centred, not a head: set as verse (check): ' + ' | '.join(lines)[:100])
            par(); text_line('\\begin{verse}', ['OPEN ' + ','.join(op)] if op else [])
            for i_, x in enumerate(lines): out.append(x + (' \\\\' if i_ < len(lines) - 1 else ''))
            out.append('\\end{verse}'); out.append(''); return
        groups = []
        for x in lines:
            if not groups or NUMH.match(x): groups.append([x])
            else: groups[-1].append(x)
        par()
        for g in groups:
            m = NUMH.match(g[0]); num = m.group(1) if m else ''
            if re.fullmatch(r'[IVX]+', num) or (not num and (not ans or 'larger' in ans)): cmd = 'parthead'
            elif not num: cmd = 'sechead'                  # an unnumbered head read as not larger (a name: „Anton Thomsen.“)
            elif num.isdigit() and not (num == '1' and lastsec[0] == 'k'): cmd = 'chaphead'
            else: cmd = 'sechead'
            if cmd == 'sechead' and num == '1':        # the section after k.: the letter l, which the OCR reads as 1
                g[0] = re.sub(r'^1\.', 'l.', g[0]); num = 'l'
                log('head-l', n, hs[0]['toks'][0]['id'], 'section „1.“ after k. set as „l.“ (check at the image)')
            if cmd == 'sechead': lastsec[0] = num
            log('head', n, hs[0]['toks'][0]['id'], cmd + ' ' + ' | '.join(g)[:100])
            text_line('\\%s{%s}' % (cmd, ' \\\\ '.join(g)), ['OPEN ' + ','.join(op)] if op else []); op = []
        out.append('')
    for n, P in pages.items():
        L, TXT = P['L'], P['TXT']; notes = NOTES[n]; texts = [join_parts(x['parts']) for x in notes]
        bl = [l for l in L if l['zone'] == 'body']
        marks = assign_marks(n, bl, TXT, len(notes)); placed = set(k for k, _, _ in marks.values()); MARKS[n] = (marks, len(notes))
        pend_page = n - 10; k = 0; petit = False; firstline = True
        while k < len(bl):
            l = bl[k]
            if bool(l.get('petit')) != petit:
                if petit: out.append('\\end{petit}'); out.append('')
                else: par(); out.append('\\begin{petit}')
                petit = not petit
            if l.get('head'):
                hs = [l]
                while k + 1 < len(bl) and bl[k + 1].get('head'): k += 1; hs.append(bl[k])
                head_group(hs, n, TXT, texts, marks); k += 1; firstline = False; continue
            s_, op = line_text(l, TXT, texts, n, marks)
            k += 1
            if not s_: continue
            if l.get('par') and not (firstline and out and out[-1].endswith('%')): par()
            firstline = False
            text_line(s_, ['OPEN ' + ','.join(op)] if op else [])
        if petit: out.append('\\end{petit}'); out.append('')
        for k2 in [q - 1 for q in range(1, len(notes) + 1) if q not in placed]:
            log('mark-missing', n, notes[k2]['id'], 'note %d has no mark in the text: set at the end of the page' % (k2 + 1))
            i_ = max(i for i, x in enumerate(out) if x and not x.startswith('%') and not x.startswith('\\end') and not x.startswith('\\begin'))
            out[i_] += '\\footnote[%d]{%s}' % (k2 + 1, texts[k2]); out.insert(i_, '% MARK NOT FOUND: note {} of p. {} set here'.format(k2 + 1, n - 10))
        # the last body word divided over the turn: split with % at the turn (house convention: reli%, \opage{8}giøse)
        if bl:
            lt = TXT[bl[-1]['toks'][-1]['id']]
            nxt = pages.get(n + 1); nb1 = [l for l in nxt['L'] if l['zone'] == 'body'] if nxt else []
            cont = next((nxt['TXT'][t['id']] for l in nb1 for t in l['toks'] if nxt['TXT'][t['id']]), '') if nb1 else ''
            i_ = max((i for i, x in enumerate(out) if x and not x.startswith('%')), default=None)
            if i_ is not None and re.search(r'[^\W\d_]-$', lt) and out[i_].endswith('-') and cont:
                a_ = re.sub(r'^.*\s', '', out[i_][:-1]); a_ = re.sub(r'^\W+', '', a_)
                keep = cont[:1].isupper() or keep_or_join(a_, cont, 'turn p. %d' % (n - 10)) != a_ + cont
                out[i_] = out[i_][:-1] + ('-%' if keep else '%')
                log('turn', n, bl[-1]['toks'][-1]['id'], 'divided over the turn: %r + %r' % (lt, cont))
        for x in notes:
            if x['open']: log('note-open', n, x['id'], 'OPEN tokens in this note: %s' % ','.join(x['open']))
            if x.get('over'): log('note-over', n, x['id'], 'note runs over to p. %d' % x['over'])
    t = '\n'.join(out).strip() + '\n'
    t = merge_runs(t)
    t = re.sub(r'[ \t]+\n', '\n', t); t = re.sub(r'\n{3,}', '\n\n', t)
    return t

def oe_candidates(pages):
    """o-forms whose ø-form is commoner in the book: candidates for OE (review each against riksmål)"""
    W = C.Counter(); ctx = {}
    for n, P in pages.items():
        for l in P['L']:
            for t in l['toks']:
                w = P['TXT'][t['id']]; k = re.sub(r'[^\wæøåäöüéÆØÅÄÖÜ]', '', w)
                if k: W[k] += 1; ctx.setdefault(k, (n, t['id'], ' '.join(P['TXT'][x['id']] for x in l['toks'])))
    rows = []
    for w, c in W.items():
        if 'o' not in w and 'O' not in w: continue
        idx = [i for i, ch in enumerate(w) if ch in 'oO']
        for mask in range(1, 1 << len(idx)):
            v = list(w)
            for b, i in enumerate(idx):
                if mask >> b & 1: v[i] = 'ø' if w[i] == 'o' else 'Ø'
            v = ''.join(v)
            if W[v] >= 1 and (W[v] >= c or c <= 3): rows.append((w, v, c, W[v], ctx[w]))
    return sorted(rows)

def main(a):
    os.makedirs(LOGD, exist_ok=True)
    pages, stats = build()
    if '--oe' in a:
        for w, v, c, cv, (n, tid, l) in oe_candidates(pages): print('%s\t%s\t%d\t%d\tp.%d\t%s\t%s' % (w, v, c, cv, n - 10, tid, l[:90]))
        return
    t = body(pages)
    t = sc_names(t)                              # before POST, whose strings are written against its result
    for a_, b_, why in POST:                     # fixes read at the image after the build: each must apply exactly once
        if t.count(a_) != 1: sys.exit('POST: %r occurs %d times' % (a_, t.count(a_)))
        t = t.replace(a_, b_); log('post', 0, '-', why)
    for a_, b_, why in POSTRE:
        k_ = 0
        while True:                                  # until it holds nowhere (a run of three pieces takes two passes)
            t, k1 = re.subn(a_, b_, t); k_ += k1
            if not k1: break
        log('post', 0, '-', '%s (%d sites)' % (why, k_))
    with open(os.path.join(LOGD, 'log.tsv'), 'w', encoding='utf-8') as f:
        f.write('kind\tpdf\tpage\tid\twhat\n'); [f.write('\t'.join(x) + '\n') for x in LOG]
    kc = C.Counter(x[0] for x in LOG)
    s = ['draft.py: PDF %d-%d, %d lines of LaTeX, %d \\footnote, %d \\opage, %d \\textsc, %d \\emph'
         % (FIRST, LAST, t.count('\n'), t.count('\\footnote['), t.count('\\opage{'), t.count('\\textsc{'), t.count('\\emph{'))]
    s += ['  %-14s %d' % kv for kv in sorted(kc.items())]
    s += ['  stats: ' + ', '.join('%s %d' % (k, v) for k, v in sorted(stats.items(), key=str))]
    open(os.path.join(LOGD, 'summary.txt'), 'w').write('\n'.join(s) + '\n'); print('\n'.join(s))
    open(os.path.join(LOGD, 'body.texfrag'), 'w', encoding='utf-8').write(t)
    if '--emit' in a:
        if os.path.exists(TEX) and '--force' not in a: sys.exit('transcription.tex exists; --force to overwrite')
        tpl = open(os.path.join(HERE, 'template.tex'), encoding='utf-8').read()
        fr = os.path.join(HERE, 'front.texfrag')
        if not os.path.exists(fr): sys.exit('front.texfrag missing: run front.py first')
        rg = os.path.join(HERE, 'register.texfrag')
        if not os.path.exists(rg): sys.exit('register.texfrag missing: run register.py first')
        open(TEX, 'w', encoding='utf-8').write(tpl.replace('%%FRONT%%', open(fr, encoding='utf-8').read().rstrip('\n')).replace('%%REGISTER%%', open(rg, encoding='utf-8').read().rstrip('\n')).replace('%%BODY%%', t)); print('wrote', TEX)
if __name__ == '__main__': main(sys.argv[1:])

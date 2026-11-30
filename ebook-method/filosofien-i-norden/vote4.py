#!/usr/bin/env python3
"""vote4.py (2026-11-29) -- re-vote the OPEN tokens of vote.py with the fourth reading (line4.py: tesseract best on the
token's line) for Aall, Filosofien i Norden.

    python3 ebook-method/filosofien-i-norden/vote4.py
      -> .parts/vote/tokens4.tsv   tokens.tsv + t4 + cls4 (the class after the fourth reading) + txt4 (accepted reading)
         .parts/vote/summary4.txt
New accepting classes (each AUDITED at the image in every batch before it is trusted; sheets.py):
  t4-rb     T4 = RB exactly (two engines that share no faults found so far)
  t4-equiv  T4 = RB up to glyph-equivalence (quotes, apostrophes, guillemet direction)
  t4-ts     class split, T4 = TS, RB's difference from TS is not one of tesseract's known faults (shared_fault), and
            RB's word is no word while TS's is (nonword_fix): TS's reading accepted
  t4-two    class two-against, T4 = NB = TS, under the same two conditions: NB/TS's reading accepted
            (the first, looser versions of these two rules let through „→, ä→å, føie→føle: see shared_fault)
  t4-mark   RB's note mark glued to the word (notemark) where T4 or TS shows the same word with ! ? % 1 l ) * for the
            superscript digit: RB accepted (pilot p1: 4 of 4 such RB readings were right)
Rules on TS without the fourth reading's help (each audited in the same way):
  sc-case   TS or T4 has the word's letters in capitals (small capitals: „HÄGERSTRÖM“, „GARBORG“): RB (sc set)
  division2 a word divided at a line end that NB lost: RB with its hyphen, = TS without it: RB
  q-low     RB „X where TS has ,X or ,,X (tesseract's reading of the low quote) and T4 does not read »: RB
  sv-ts     RB's ä/ö/ü where TS or T4 has å/ø/a/o/u/ii and is otherwise equal: RB
  junk      RB's word with a stray • ■ · and otherwise = TS (and T4 or NB): TS
  oe-rule   RB = NB with a plain o where TS has ø, and the ø-form is the commoner reading in the book („horer“,
            „forte“): the house ø rule, TS.  The o-forms are in the lexicon of unanimous readings (all three engines read
            a worn ø as o): the draft needs an oefix sweep for the unanimous ones
OPEN classes added after the batch audits (2026-11-29):
  nb-diac   maj-nb where TS has a diacritic (ø ö ä å é) that RB = NB lack, TS not in capitals: 3 of 12 maj-nb audits
            failed, all of this kind or case („fere“/føre, „forstudier“/förstudier, „Selviagttagelse“)
  pieces    no longer settled by T4 (T4 glues words just as TS does)
Everything else stays OPEN and goes to the blind readers."""
import os, sys, csv, re, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, vote, line4
UML = {'ä': 'åa', 'ö': 'øo', 'ü': 'u', 'Ä': 'ÅA', 'Ö': 'ØO', 'Ü': 'U'}
def shared_fault(r, t):
    """is the RB->TS difference one of tesseract's known faults (so TS = T4 is no evidence)?  Measured in vote4's own
    first run (2026-11-29): „ read as , or ,,; ä/ö/ü as å/ø/ii; a superscript digit as ! ? * % ”; small capitals as
    full capitals; † as +; a dash's kind"""
    for a, b in UML.items():
        if r.count(a) > t.count(a): return True
    if '„' in r and '„' not in t: return True
    if re.search(r'\d', r) and re.search(r'[!?*%”]', t): return True
    if '†' in r or re.search('[-—–]', r + t): return True
    lr, lt = re.sub(r'[\W\d_]', '', r), re.sub(r'[\W\d_]', '', t)
    if lt.isupper() and not lr.isupper(): return True
    return False
def nonword_fix(r, t):
    """RB's word is no word (not in the lexicon of unanimous readings, nor read by RB anywhere in an accepted token)
    and the other reading's is (in the lexicon, or accepted at least twice elsewhere): the case where a
    majority of two tesseracts may overrule RB.  Where both are words (føie/føle, levet/løvet), or the difference is
    punctuation only, the token stays OPEN"""
    L = vote.lexicon(); lr, lt = vote.low(r), vote.low(t)
    return lr != lt and lr not in L and lr not in ACC and (lt in L or ACC.get(lt, 0) >= 2)
ACC = C.Counter()                       # the words of every ACCEPTED reading (filled in main): a wider lexicon
def decide(r, t4):
    rb, nb, ts, cls = r['rb'], r['nb'], r['ts'], r['class']
    if cls == 'maj-nb' and ts and len(ts) == len(rb) and rb != ts and all(x == y or (x, y) in (('o', 'ø'), ('O', 'Ø'))
                                                         for x, y in zip(rb, ts)) and \
            ACC[vote.low(ts)] > ACC[vote.low(rb)]:   # NOT the lexicon: all three readings read „horer“ elsewhere too
        return 'oe-rule', ts                             # the ø rule (CLAUDE.md): RB = NB „horer“, TS „hører“
    D = 'æøåäöüéÆØÅÄÖÜÉ'
    if cls == 'maj-nb' and ts and len(ts) == len(rb) and not re.sub(r'[\W\d_]', '', ts).isupper() and \
            any(y in D and x != y and x.lower() in 'aeouæøå' for x, y in zip(rb, ts)):
        return 'nb-diac', ''                             # RB = NB without a diacritic TS has: OPEN (audit, 2026-11-29:
                                                         # „fere“ for føre, „forstudier“ for förstudier)
    if cls in vote.ACCEPT: return cls, r['txt']
    L = lambda w: re.sub(r'[\W\d_]', '', w or '')
    for o in (ts, t4):                                   # small capitals: tesseract sets them as capitals
        lo = L(o); lr = L(rb)
        if (len(lr) > 2 and not lr.isupper() and lr[0].isupper() and sum(c.isupper() for c in lo[1:]) >= 2
                and lo.lower() in [lr.lower()] + [lr.translate(x).lower() for x in vote.SV]):
            return 'sc-case', rb
    if r['box2'] and rb.count('-') == 1 and rb.strip('-') == rb and rb.replace('-', '') in (ts, t4):
        return 'division2', rb                           # divided at the line end, NB lost: RB kept the hyphen
    if rb.startswith('„') and any(o and re.match(r',,?|»', o) and re.sub(r'^(,,?|»)', '', o) == rb[1:] for o in (ts,)) \
            and not (t4 or '').startswith('»'):
        return 'q-low', rb                               # tesseract reads the low „ as , or ,,
    if re.search('[äöüÄÖÜ]', rb) and any(o and o in [rb.translate(x) for x in vote.SV] for o in (ts, t4)):
        return 'sv-ts', rb                               # the umlaut fault, without NB's agreement
    j = re.sub('[•■▪·□]', '', rb)
    if j != rb and j and j == ts and (t4 == ts or nb == ts): return 'junk', ts
    if not t4 or cls == 'pieces': return cls, ''        # T4 glues words as TS does („attiltvinge“): no help there
    if t4 == rb: return 't4-rb', rb
    if vote.key(t4, 'ts') == vote.key(rb, 'rb'): return 't4-equiv', rb
    m = re.fullmatch(r'(.*[^\W\d_])(\d)([^\w]*)', rb)
    if cls == 'notemark' or (m and cls in ('split', 'alone')):
        if m and any(x and re.fullmatch(re.escape(m.group(1)) + r'[!?%1l)*\'"]' + re.escape(m.group(3)), x) for x in (t4, ts)):
            return 't4-mark', rb
    if cls == 'split' and t4 == ts and not shared_fault(rb, ts) and nonword_fix(rb, ts): return 't4-ts', ts
    if cls == 'two-against' and t4 == nb == ts and not shared_fault(rb, ts) and nonword_fix(rb, ts): return 't4-two', ts
    return cls, ''
if __name__ == '__main__':
    R = line4.rows(); pg = C.defaultdict(list)
    for r in R:
        if r['class'] in ('agree', 'maj-ts', 'maj-nb'): ACC[vote.low(r['rb'])] += 1
    for r in R: pg[r['pdf']].append(r)
    cnt = C.Counter(); N = len(R)
    with open(os.path.join(pm.PARTS, 'vote', 'tokens4.tsv'), 'w', encoding='utf-8') as f:
        cols = list(R[0].keys()) + ['t4', 'cls4', 'txt4']; f.write('\t'.join(cols) + '\n')
        for r in R:
            t4 = ''
            p = line4.path4(r) if r['class'] not in vote.ACCEPT else ''
            if p and os.path.exists(p): t4 = line4.token4(r, pg[r['pdf']], open(p, encoding='utf-8').read())
            r['t4'] = t4; r['cls4'], r['txt4'] = decide(r, t4)
            if r['class'] not in vote.ACCEPT or r['cls4'] != r['class']: cnt[(r['class'], r['cls4'])] += 1
            f.write('\t'.join(r[c] for c in cols) + '\n')
    OPEN = sum(v for (a, b), v in cnt.items() if a == b or b == 'nb-diac')
    s = ['open before: %d; settled by vote4\'s rules: %d; still open: %d' % (sum(cnt.values()), sum(cnt.values()) - OPEN, OPEN)]
    s += ['  %-12s -> %-9s %5d' % (a, b, v) for (a, b), v in sorted(cnt.items())]
    open(os.path.join(pm.PARTS, 'vote', 'summary4.txt'), 'w').write('\n'.join(s) + '\n'); print('\n'.join(s))

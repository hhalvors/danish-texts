#!/usr/bin/env python3
"""notescore.py (2026-11-29) -- score the whole-note reads (notesheets.py, NOTE-READER-BRIEF.md) against the draft's
note tokens, page by page, and decide what the reads can decide.

    python3 ebook-method/filosofien-i-norden/notescore.py n1 [n2 ...]      (reads .parts/reads/r-<tag>-*.tsv)
-> stdout: controls; per batch: words agreeing, decided, open; note counts against the draft
   .parts/vote/notes-dec.tsv     id TAB reading TAB style TAB how     (rewritten from ALL tags given)
   .parts/sheets/notes-second.tsv  what a second reader must look at: page TAB ids TAB draft TAB nb TAB ts TAB read TAB ctx
Rule (as in the body, wave 1-3): the reader's word is ACCEPTED where it equals the draft's word or one of the machine
readings of that token (NB, TS, T4) exactly (’ = ', “ = ", guillemet direction as written).  A reader word no machine
reading has is OPEN (a second reader).  Words the reader has and the draft lacks: accepted where NB or TS has them at
that place, else open.  Styles from the markup (<sc> <sp> *..* <b>) are taken as read."""
import os, re, sys, csv, glob, difflib, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, draft, vote
low = vote.low
KEY = {r['sid']: r for f in ('n-key.tsv', 's-key.tsv', 'm-key.tsv') if os.path.exists(os.path.join(pm.PARTS, 'sheets', f))
       for r in csv.DictReader(open(os.path.join(pm.PARTS, 'sheets', f), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
def norm(w): return w.replace('’', "'").replace('‘', "'").replace('”', '"').replace('“', '"').replace('^', '')
def words(text):
    """reader text -> [(word, style)]: markup stripped, its style kept"""
    out = []; st = []
    text = re.sub(r'([^\W\d_])- (?!(?:og|eller|el|och|und|oder|and|samt|til)\b)([a-zæøåäöü])', r'\1\2', text)       # a division written in two halves („styres- mand“)
    for w in text.split():
        cur = set(st)
        for tag, sty in (('sc', 'smallcaps'), ('sp', 'spaced'), ('b', 'bold')):
            if '<%s>' % tag in w: cur.add(sty); st.append(sty) if '</%s>' % tag not in w else None
            if '</%s>' % tag in w and sty in st: st.remove(sty)
        if w.startswith('*') and len(w) > 1 or re.match(r'^\W\*', w):
            cur.add('italic')
            if not re.search(r'\*\W*$', w.lstrip('*')): st.append('italic')
        if 'italic' in st and re.search(r'\*\W*$', w) and not w.startswith('*'): cur.add('italic'); st.remove('italic')
        x = re.sub(r'</?(sc|sp|b)>', '', w); x = re.sub(r'(?<!\^)\*', '', x)
        if x: out.append((x, '+'.join(sorted(cur)) or 'roman'))
    return out
STARTS = []; REDO = []; COV = {}
def load(tags):
    R = C.defaultdict(list)
    for tag in tags:
        for f in sorted(glob.glob(os.path.join(pm.PARTS, 'reads', 'r-%s-*.tsv' % tag))):
            who = f.rsplit('-', 1)[1][:-4]
            for l in open(f, encoding='utf-8').read().splitlines():
                p = l.split('\t')
                if len(p) >= 3 and p[0] in KEY: R[p[0]].append(dict(who=who, label=p[1].strip(), text=p[2].strip(),
                                                                       remark=p[3].strip() if len(p) > 3 else ''))
    return R
def main(tags):
    STARTS.clear(); REDO.clear()
    R = load(tags); draft.USE_NDEC = False; pages, _ = draft.build()   # the draft WITHOUT earlier note reads
    ctl = [0, 0]; S = C.Counter(); dec = {}; second = []; notecount = []
    bypage = C.defaultdict(list)
    for sid in sorted(R, key=lambda s: (s.split('-')[0], s)):
        k = KEY[sid]
        if k['kind'] in ('second', 'mark'): continue
        if k['kind'] == 'control':
            r = R[sid][-1]; a_, b_ = norm(r['text']).split(), norm(k['extra']).split()
            if a_ and a_[-1].endswith('-'): a_ = a_[:-1]                # the line ends with half a divided word
            if a_ and b_ and a_[0] != b_[0] and b_[0].endswith(a_[0]): a_, b_ = a_[1:], b_[1:]   # ... or opens with one
            ok = a_ == b_
            ctl[ok] += 1
            if not ok: print('  CONTROL WRONG %s: read %r, known %r' % (sid, r['text'], k['extra']))
            continue
        bypage[int(k['pdf'])].append(sid)
    for n in bypage:                              # a page read again whole (second round) is scored from that read alone
        redo = [x for x in bypage[n] if x[0] in 'sm']
        if redo: bypage[n] = redo
    for n, sids in sorted(bypage.items()):
        P = pages[n]; TXT = P['TXT']
        toks = [t for l in P['L'] if l['zone'] == 'note' for t in l['toks'] if TXT[t['id']] != '']
        rw = []; labels = []; labpos = []; nolab = []
        for sid in sorted(sids):
            whos = sorted(set(x['who'] for x in R[sid]))
            for x in R[sid]:
                if x['who'] != whos[0]: continue                    # first reader of the strip (the second goes via second)
                labels.append(x['label'])
                if re.fullmatch(r'\d{1,2}|\*', x['label']): rw.append((x['label'], 'roman')); labpos.append(len(rw) - 1)
                elif x['label'] != 'cont': labpos.append(len(rw)); nolab.append(len(rw))
                rw += words(x['text'])
        k_ = 1                                  # the print's thin space before ; : ? ! (readers write it): to the word
        while k_ < len(rw):
            if re.fullmatch(r'[;:?!]+', rw[k_][0]) and not re.fullmatch(r'\W+', rw[k_ - 1][0]):
                rw[k_ - 1:k_ + 1] = [(rw[k_ - 1][0] + rw[k_][0], rw[k_ - 1][1])]
            else: k_ += 1
        k_ = 0                                  # a division over the cut between two strips of one page („styres-“ | „mand.“)
        while k_ + 1 < len(rw):
            if re.search(r'[^\W\d_]-$', rw[k_][0]) and re.match(r'[a-zæøåäöü]', rw[k_ + 1][0]) and \
                    not re.fullmatch(r'(og|eller|el|och|und|oder|and|samt|til)\W*', rw[k_ + 1][0]):
                rw[k_:k_ + 2] = [(rw[k_][0][:-1] + rw[k_ + 1][0], rw[k_][1])]
            k_ += 1
        nnum = sum(1 for x in labels if re.fullmatch(r'\d{1,2}|\*', x)); dn = sum(1 for l in P['L'] if l.get('nstart'))
        if nnum != dn: notecount.append('p. %d: %d notes read (%s), draft %d' % (n - 10, nnum, ' '.join(labels), dn))
        A = [low(norm(TXT[t['id']])) for t in toks]; B = [low(norm(w)) for w, _ in rw]
        jmap = {}; matched = 0
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
            if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
                for q in range(i2 - i1): jmap[j1 + q] = toks[i1 + q]['id']
                matched += i2 - i1
        cov = matched / max(1, len(toks))
        COV[n] = cov
        if cov >= 0.95:
            st_ = []
            for j in labpos:
                if j in jmap: st_.append((n, jmap[j], rw[j][0] if j not in nolab else ''))
                elif j + 1 in jmap and j in nolab: st_.append((n, jmap[j + 1], ''))
                else: notecount.append('p. %d: a note start the alignment cannot place: the draft\'s structure kept' % (n - 10)); st_ = None; break
            if st_ is not None: STARTS.extend(st_)
        else: REDO.append(n); notecount.append('p. %d: the reads cover only %.0f %% of the draft\'s note words: to the second round' % (n - 10, 100 * cov))
        def wit(t): return [norm(x) for x in (TXT[t['id']], t.get('rb', ''), t.get('nb', ''), t.get('ts', ''), t.get('t4', '')) if x]
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
            if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
                for q in range(i2 - i1):
                    t = toks[i1 + q]; w, sty = rw[j1 + q]
                    if norm(w) == norm(TXT[t['id']]):
                        S['agree'] += 1; dec[t['id']] = (TXT[t['id']], sty, 'agree')
                    elif norm(w) in wit(t)[1:]:
                        S['reader+ocr'] += 1; dec[t['id']] = (w, sty, 'reader+ocr')
                    else:
                        S['open'] += 1; second.append((n, t['id'], TXT[t['id']], t.get('nb', ''), t.get('ts', ''), w,
                                                       ' '.join(x for x, _ in rw[max(0, j1 + q - 4):j1 + q + 5])))
            elif op == 'replace':
                ids = ','.join(t['id'] for t in toks[i1:i2]); rd = ' '.join(w for w, _ in rw[j1:j2])
                jo = lambda f: ' '.join(norm(f(t)) for t in toks[i1:i2] if f(t))
                if norm(rd) in (jo(lambda t: TXT[t['id']]), jo(lambda t: t.get('nb', '')), jo(lambda t: t.get('ts', ''))) or \
                   norm(rd).replace(' ', '') in (jo(lambda t: TXT[t['id']]).replace(' ', ''), jo(lambda t: t.get('ts', '')).replace(' ', '')):
                    S['regroup'] += 1; dec[ids] = (rd, rw[j1][1], 'regroup')
                else:
                    S['open-group'] += i2 - i1; second.append((n, ids, ' '.join(TXT[t['id']] for t in toks[i1:i2]),
                        jo(lambda t: t.get('nb', '')), jo(lambda t: t.get('ts', '')), rd, ' '.join(x for x, _ in rw[max(0, j1 - 4):j2 + 4])))
            elif op == 'delete' and all(not low(TXT[t['id']]) for t in toks[i1:i2]) and j1 and \
                    rw[j1 - 1][0].endswith(''.join(TXT[t['id']] for t in toks[i1:i2])):
                S['agree'] += i2 - i1                     # RB set the stop apart, the reader wrote it against its word
            elif op == 'delete':
                S['draft-only'] += i2 - i1; second.append((n, ','.join(t['id'] for t in toks[i1:i2]), ' '.join(TXT[t['id']] for t in toks[i1:i2]),
                    '', '', '(nothing)', ' '.join(x for x, _ in rw[max(0, j1 - 4):j1 + 4])))
            elif op == 'insert':
                prev = toks[i1 - 1]['id'] if i1 else ''
                S['reader-only'] += j2 - j1; second.append((n, 'after:' + prev, '(nothing)', '', '', ' '.join(w for w, _ in rw[j1:j2]),
                    ' '.join(x for x, _ in rw[max(0, j1 - 4):j2 + 4])))
    # ---- the second round: a second reader's whole lines (kind 'second') settle the disputed spots of their page ----
    sec_lines = C.defaultdict(list)
    for sid, rs in R.items():
        if KEY[sid]['kind'] == 'second':
            for x in rs: sec_lines[int(KEY[sid]['pdf'])].append([w for w, _ in words(x['text'])])
    still = []; S2 = C.Counter()
    def has(line, seq):
        seq = [norm(w) for w in seq if w]
        return bool(seq) and any([norm(w) for w in line[i:i + len(seq)]] == seq for i in range(len(line) - len(seq) + 1))
    for row in second:
        n, ids, dr, nb_, ts_, rd, ctx = row
        if n not in sec_lines: still.append(row); continue
        rdw = [] if rd == '(nothing)' else rd.split(); drw = [] if dr == '(nothing)' else dr.split()
        cw = [w for w in ctx.split() if w not in rdw][:6]
        lines = [l for l in sec_lines[n] if any(norm(w) in [norm(x) for x in l] for w in cw) or (rdw and has(l, rdw)) or (drw and has(l, drw))]
        if not lines: still.append(row); S2['no line'] += 1; continue
        l = lines[0]
        if rdw and has(l, rdw) and not (drw and has(l, drw) and len(drw) >= len(rdw)):
            S2['reader confirmed'] += 1
            if ids.startswith('after:'): dec[ids] = (rd, 'roman', 'second-insert')
            else:
                i_ = ids.split(','); dec[ids if len(i_) > 1 else i_[0]] = (rd, dec.get(i_[0], ('', 'roman', ''))[1], 'second')
        elif not rdw and drw and not has(l, drw):
            S2['deletion confirmed'] += 1; dec[ids] = ('', 'roman', 'second-delete')
        elif drw and has(l, drw):
            S2['draft confirmed'] += 1
        else: still.append(row); S2['unresolved'] += 1
    # ---- read once at the image and settled by sense (2026-11-29, reviewed in the main session; text only) ----
    REVIEWED = {('1.', 'l.'): 'l. c. = loco citato: every engine reads the l as 1',
                ('ä', 'à'): 'French „à Genève“', ('Geneve', 'Genève'): 'French', ('é', 'è'): 'Italian „è fatta“',
                ('ch-é', 'ch-è'): 'Italian', ('hanmeget', 'ham meget'): 'RB glued and misread', ('nød. vendighet', 'nødvendighet'): 'a speck read as a stop',
                ('eksperimenta’psykologiske', 'eksperimentalpsykologiske'): 'a broken l', ('3', '2'): 'the note numeral: notes are numbered per page',
                ('sanseligelementære', 'sanselig-elementære'): 'the hyphen at the line end is the compound\'s (read so twice)'}
    kept = []
    for row in still if sec_lines else second:
        n, ids, dr, nb_, ts_, rd, ctx = row
        if (dr, rd) in REVIEWED and not ids.startswith('after:'):
            dec[ids if ',' in ids else ids] = (rd, 'roman', 'reviewed: ' + REVIEWED[(dr, rd)]); S2['reviewed'] += 1
        else: kept.append(row)
    still = kept
    if sec_lines: print('second round: ' + ', '.join('%s %d' % kv for kv in S2.most_common()) + '; still open %d' % len(still)); second = still
    tot = sum(S.values())
    print('controls: %d right, %d wrong' % (ctl[1], ctl[0]))
    print('words: ' + ', '.join('%s %d' % kv for kv in S.most_common()) + '  (%d)' % tot)
    print('note counts that differ from the draft: %d' % len(notecount))
    for x in notecount[:40]: print('   ' + x)
    with open(os.path.join(pm.PARTS, 'vote', 'notes-dec.tsv'), 'w', encoding='utf-8') as f:
        f.write('id\treading\tstyle\thow\n'); [f.write('%s\t%s\t%s\t%s\n' % ((i,) + v)) for i, v in sorted(dec.items())]
    with open(os.path.join(pm.PARTS, 'sheets', 'notes-second.tsv'), 'w', encoding='utf-8') as f:
        f.write('pdf\tids\tdraft\tnb\tts\tread\tctx\n'); [f.write('\t'.join(str(v) for v in x) + '\n') for x in second]
    with open(os.path.join(pm.PARTS, 'vote', 'notestarts.tsv'), 'w', encoding='utf-8') as f:
        f.write('pdf\tid\tlabel\n'); [f.write('%d\t%s\t%s\n' % x) for x in STARTS]
    open(os.path.join(pm.PARTS, 'sheets', 'notes-redo.tsv'), 'w').write('\n'.join(map(str, REDO)) + '\n')
    print('-> notes-dec.tsv %d, notes-second.tsv %d, notestarts.tsv %d, redo pages %s' % (len(dec), len(second), len(STARTS), REDO))
if __name__ == '__main__': main(sys.argv[1:])

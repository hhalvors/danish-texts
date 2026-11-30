#!/usr/bin/env python3
"""markscore.py (2026-11-29) -- the mark reads (notesheets.py --marks; NOTE-READER-BRIEF.md "Mark sheets") -> where each
unplaced note's mark is, and whether each guessed mark stands.
    python3 ebook-method/filosofien-i-norden/markscore.py
-> .parts/vote/marks-dec.tsv: pdf TAB note TAB token id TAB before TAB after TAB how   (token id 'none': no mark found)
A read 'N  WORD' settles note N of its page where WORD (its letters, the ^N removed) is a body token of the strip's lines
(for a guess: of the boxed line); the mark goes after that token's letters, before what the read puts after ^N."""
import os, re, sys, csv, glob, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, draft, vote
low = vote.low
KEY = {r['sid']: r for r in csv.DictReader(open(os.path.join(pm.PARTS, 'sheets', 'm-key.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
R = C.defaultdict(list)
for f in glob.glob(os.path.join(pm.PARTS, 'reads', 'r-m*-*.tsv')):
    for l in open(f, encoding='utf-8').read().splitlines():
        p = l.split('\t')
        if len(p) >= 4 and p[0] in KEY and p[1].strip() == 'mark': R[p[0]].append((p[2].strip(), p[3].strip(), p[4].strip() if len(p) > 4 else ''))
draft.USE_NDEC = True; pages, _ = draft.build(); draft.body(pages)
out = []; S = C.Counter()
for sid, k in sorted(KEY.items()):
    if k['kind'] != 'mark': continue
    n = int(k['pdf']); P = pages[n]; TXT = P['TXT']
    B = [l for l in P['L'] if l['zone'] == 'body']
    if k['extra'].startswith('guess'):
        tid = k['extra'].split()[1].rstrip(':'); note = int(re.search(r'note (\d+)', k['extra']).group(1))
        lines = [l for l in B if any(t['id'] == tid for t in l['toks'])]
    else:
        note = int(re.search(r'missing note (\d+)', k['extra']).group(1))
        a, b = map(int, re.search(r'lines (\d+)-(\d+)', k['extra']).groups()); lines = [l for l in B if l['nb'] is not None][a - 1:b]
    reads = [r for r in R.get(sid, []) if r[0] != 'none' and r[0].isdigit()]
    if sid not in R: S['not read'] += 1; continue
    hit = None
    allb = [l for l in B]
    for num, word, rem in reads:
        if int(num) != note: continue
        word = re.sub(r'</?(sc|sp|b)>|\*', '', word)
        if '^' + num in word: before, after = [x.strip() for x in word.split('^' + num, 1)]
        else:
            m = re.fullmatch(r'(.*?)(' + num + r')(\W*)$', word); before, after = (m.group(1), m.group(3)) if m else (word, '')
        def m_(x):                               # the whole word (a mark RB glued on as a figure removed)
            y = low(x.replace('^', '')); b_ = low(before)
            return bool(b_) and (y == b_ or (y.startswith(b_) and y[len(b_):].isdigit()))
        for l in lines:
            for t in l['toks']:
                if m_(TXT[t['id']] or ''): hit = (t['id'], before, after); break
            if hit: break
        if not hit:                                  # not in the strip's lines (line mapping): the page, if unique
            c_ = [t for l in allb for t in l['toks'] if m_(TXT[t['id']] or '')]
            if len(c_) == 1: hit = (c_[0]['id'], before, after)
        if hit: break
    if hit:
        how = 'guess confirmed' if k['extra'].startswith('guess') and hit[0] == tid else ('guess moved' if k['extra'].startswith('guess') else 'found')
        out.append((n, note, hit[0], hit[1], hit[2], how)); S[how] += 1
    elif any(int(r[0]) == note for r in reads):
        S['read but not matched'] += 1; print('  not matched: p. %d note %d: %r' % (n - 10, note, [r for r in reads if int(r[0]) == note]))
    elif k['extra'].startswith('guess'):
        out.append((n, note, 'none', '', '', 'guess rejected')); S['guess rejected'] += 1
    else: S['not in this strip'] += 1
found = {(o[0], o[1]) for o in out if o[2] != 'none'}
print(', '.join('%s %d' % kv for kv in S.most_common()))
with open(os.path.join(pm.PARTS, 'vote', 'marks-dec.tsv'), 'w', encoding='utf-8') as f:
    f.write('pdf\tnote\tid\tbefore\tafter\thow\n'); [f.write('\t'.join(map(str, o)) + '\n') for o in out]
print('-> marks-dec.tsv %d' % len(out))

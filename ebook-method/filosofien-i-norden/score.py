#!/usr/bin/env python3
"""score.py (2026-11-29) -- score blind reads against a batch's key, for Aall, Filosofien i Norden.

    python3 ebook-method/filosofien-i-norden/score.py TAG [TAG ...]       e.g. b1 b2   (reads .parts/reads/r-TAG-*.tsv)
    python3 ebook-method/filosofien-i-norden/score.py emph                the STYLE sheets (see emph())
  -> stdout: controls; every AUDITED rule: right/wrong (a wrong one listed); OPEN crops: which machine reading the
     reader's agrees with; unsure and misplaced crops (to a second reader)
     .parts/vote/decisions.tsv   (rewritten from ALL scored tags): token id(s) TAB reading TAB style TAB sure TAB tag
     .parts/sheets/second.tsv    crops for a second reader: unsure, '?', or a failed control/audit
Comparison: exact, after turning the reader's ^N into N (RB glues the mark), and with ’ = ' and the guillemet direction
as written (no normalising of „ » «)."""
import os, sys, csv, glob, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import pagemap as pm
KEYD = os.path.join(pm.PARTS, 'sheets'); RD = os.path.join(pm.PARTS, 'reads')
def norm(s): return s.replace('^', '').replace('’', "'").replace('“', '"').replace('”', '"').strip()
def load(tag):
    key = {r['sid']: r for r in csv.DictReader(open(os.path.join(KEYD, tag + '-key.tsv'), encoding='utf-8'), delimiter='\t',
                                               quoting=csv.QUOTE_NONE)}
    reads = {}
    for f in sorted(glob.glob(os.path.join(RD, 'r-%s-*.tsv' % tag))):
        who = f.rsplit('-', 1)[1][:-4]
        for l in open(f, encoding='utf-8').read().splitlines():
            p = l.split('\t')
            if len(p) >= 2 and p[0] in key: reads.setdefault(p[0], []).append((who, p[1], p[2] if len(p) > 2 else '',
                                                                               p[3] if len(p) > 3 else '', p[4] if len(p) > 4 else ''))
    return key, reads
T4 = {r['id']: r for r in csv.DictReader(open(os.path.join(pm.PARTS, 'vote', 'tokens4.tsv'), encoding='utf-8'),
                                         delimiter='\t', quoting=csv.QUOTE_NONE)}
def accepted(k):
    """the reading the rule accepted: tokens4's txt4 (the key's txt is vote.py's, empty for vote4's rules)"""
    return ' '.join(T4[i]['txt4'] for i in k['id'].split(',') if i in T4)
def same(v, w, k, style=''):
    """equal; or equal but for the hyphen of a word divided at a line end (the reader writes it, RB may not); or, in
    small capitals, equal but for case (the reader writes capitals, RB normal case); or the accepted words are a run
    of the reader's words (a loose box: the reader wrote the neighbours too)"""
    div = bool(T4.get(k['id'].split(',')[0], {}).get('box2'))
    def eq(a, b):
        if div: a, b = a.replace('-', ''), b.replace('-', '')
        if 'smallcaps' in style: a, b = a.lower(), b.lower()
        return a == b
    if not w: return False
    if eq(v, w): return True
    vw, ww = v.split(), w.split()
    return len(vw) > len(ww) and any(eq(' '.join(vw[i:i + len(ww)]), w) for i in range(len(vw) - len(ww) + 1)) or \
        (div and eq(v.replace(' ', ''), w))
if __name__ == '__main__' and sys.argv[1:2] != ['emph']:
    tags = sys.argv[1:]; aud = C.defaultdict(lambda: [0, 0]); wrong = []; opn = C.Counter(); sec = []; ctl = [0, 0]
    dec = {}
    for tag in tags:
        key, reads = load(tag)
        print('%s: %d crops in key, %d read' % (tag, len(key), len(reads)))
        for sid, k in key.items():
            if sid not in reads: continue
            who, rd, st, sure, note = reads[sid][-1]; v = norm(rd)
            if len(reads[sid]) > 1 and len(set(norm(x[1]) for x in reads[sid])) > 1: sure = 'no'   # readers disagree
            if rd.strip() == '?' or sure != 'yes': sec.append((tag, sid, k['id'], k['why'], rd, sure, note))
            if k['why'] == 'control':
                ok = same(v, norm(k['rb']), k, st); ctl[ok] += 1
                if not ok: sec.append((tag, sid, k['id'], 'control', rd, sure, note))
                continue
            if k['why'].startswith('audit-'):
                ok = same(v, norm(accepted(k)), k, st); aud[k['why'][6:]][ok] += 1
                if not ok: wrong.append((k['why'][6:], sid, rd, k['rb'], k['nb'], k['ts'], k['t4'], accepted(k), note))
            else:
                m = [w for w in ('rb', 'nb', 'ts', 't4') if same(v, norm(k[w]), k, st)]
                opn[(k['why'], '+'.join(m) or 'none')] += 1
            if rd.strip() != '?' and sure == 'yes': dec[k['id']] = (rd.strip(), st, sure, tag)
    print('controls: %d right, %d wrong' % (ctl[1], ctl[0]))
    print('AUDITS (rule right / wrong):')
    for c, (w, r) in sorted(aud.items()): print('  %-10s %3d / %d' % (c, r, w))
    for x in wrong: print('   WRONG %s %s read=%s rb=%s nb=%s ts=%s t4=%s accepted=%s  %s' % x)
    print('OPEN crops: the reader agrees with')
    for (why, m), v in sorted(opn.items()): print('  %-18s %-14s %d' % (why, m, v))
    print('to a second reader: %d (unsure, ?, failed control)' % len(sec))
    for x in sec[:40]: print('   %s %s %s %s read=%s sure=%s %s' % x)
    with open(os.path.join(KEYD, 'second.tsv'), 'w', encoding='utf-8') as f:
        f.write('tag\tsid\tid\twhy\tread\tsure\tnote\n'); [f.write('\t'.join(x) + '\n') for x in sec]
    # decisions from every tag scored so far (all r-*.tsv): merge with the existing file
    df = os.path.join(pm.PARTS, 'vote', 'decisions.tsv'); old = {}
    if os.path.exists(df):
        for l in open(df, encoding='utf-8').read().splitlines()[1:]:
            p = l.split('\t'); old[p[0]] = tuple(p[1:])
    old.update(dec)
    with open(df, 'w', encoding='utf-8') as f:
        f.write('id\treading\tstyle\tsure\ttag\n'); [f.write('\t'.join((i,) + tuple(v)) + '\n') for i, v in sorted(old.items())]
    print('decisions.tsv: %d tokens/groups decided' % len(old))
def emph():
    """score the STYLE sheets (e-key.tsv, r-e-*.tsv): precision of each detector signal, and recall from the probes
    -> .parts/vote/styles.tsv: token id TAB style (as read; sure only)"""
    key, reads = load('e'); P = C.defaultdict(C.Counter); out = {}
    for sid, k in key.items():
        if sid not in reads: continue
        who, rd, st, sure, note = reads[sid][-1]; st = st.strip() or '?'
        P[k['why']][st if sure == 'yes' else 'unsure'] += 1
        if sure == 'yes': out[k['id']] = st
    for why, c in sorted(P.items()): print('  %-10s %s' % (why, ', '.join('%s %d' % kv for kv in c.most_common())))
    with open(os.path.join(pm.PARTS, 'vote', 'styles.tsv'), 'w', encoding='utf-8') as f:
        f.write('id\tstyle\n'); [f.write('%s\t%s\n' % kv) for kv in sorted(out.items())]
    print('styles.tsv: %d words' % len(out))
if __name__ == '__main__' and sys.argv[1:2] == ['emph']: emph()

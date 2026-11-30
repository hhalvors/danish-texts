#!/usr/bin/env python3
"""regscore.py (2026-11-30) -- scores the blind reads of the Register crops (.parts/reads/r-g*-*.tsv) against the
controls and applies them to register.py's vote.  Per crop:
  * a read with its head, no `|`, and every reference the vote holds as settled -> the read is the whole entry and
    replaces it (a read that holds two entries, „Ilden 360. Illusioner 191.“, gives two);
  * otherwise each OPEN reference is settled by the read if either candidate's figure is in it (with the read's
    fg./ff.), and an OPEN head by the read's head; what the read does not show stays OPEN.
Letterspacing read in a head is kept (<sp> -> spaced).  -> .parts/register/reads.tsv (register.py applies it)
    python3 ebook-method/filosofien-i-norden/regscore.py"""
import os, re, sys, glob, difflib, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm, register as R
KEY = {l.split('\t')[0]: dict(zip('sid kind pdf why rb ts refs located known lines'.split(), l.split('\t')))
       for kf in ('g-key.tsv', 'h-key.tsv') if os.path.exists(os.path.join(pm.PARTS, 'sheets', kf))
       for l in open(os.path.join(pm.PARTS, 'sheets', kf), encoding='utf-8').read().split('\n')[1:] if l}
def rd_entries(t):
    """a read's text -> [(head, spaced, [refs])]; a new entry starts at a capital or quote after a reference's stop"""
    t = t.replace('|', ' '); sp = '<sp>' in t; t = re.sub(r'</?sp>|\*', '', t)
    parts = re.split(r'(?<=\.)\s+(?=[A-ZÆØÅ„»"][^\d\s]*[a-zæøåäöü,])(?=\S+\s)', t) if re.match(r'^\D', t) else [t]
    out = []
    for p in parts:
        w = p.split(); i = next((k for k, x in enumerate(w) if re.match(r'^\d', x)), len(w))
        out.append((' '.join(w[:i]).rstrip(','), sp and not out, R.refs_of(w[i:])))
    return out
NOSTOP = re.compile(r'Birkeland, Kr\. 346$|Indhold 364$|Norge, norsk')   # stops the print leaves out (readers h1, g1)
RUNNING = re.compile(r'NORDEN|FILOSOFIEN|No\. 1|^\d{3}$')
def order_read(s, txt, h, V, out, stat, log):
    """an h- sheet: every line of the crop, H (a head at the column's edge) or T (a turn-over).  The entries it shows
    whole (a head, and another head after them in the crop) replace the vote's; the entry the crop was cut for, if not
    shown whole, loses the figures the crop shows under other heads."""
    L = []; prev = None
    for x in [x.strip() for x in txt.split(' / ')]:
        if x == '|' or not x: continue
        body = x[2:] if x[:2] in ('H ', 'T ') else x
        if RUNNING.search(body):                                         # a running head: the entry above it ends there
            L.append(('END', '')); continue
        if body == prev: continue                                         # a line two crops both hold
        L.append((x[:1], body)); prev = body
    E = []
    for kind, b in L:
        if kind == 'END':
            if E: E[-1]['closed'] = True
            continue
        if kind == 'H' or not E:
            w = b.split(); i = next((k for k, y in enumerate(w) if re.match(r'^\d', y)), len(w))
            E.append(dict(head=' '.join(w[:i]).rstrip(',') if kind == 'H' else None, refs=R.refs_of(w[i:]), lines=1))
            E[-1]['cut'] = not re.search(r'[.,]$', b) and not NOSTOP.search(b)
        else: E[-1]['refs'] += R.refs_of(b.split()); E[-1]['lines'] += 1
        E[-1]['cut'] = not re.search(r'[.,]$|^\D+$', b) and not NOSTOP.search(b)   # a line that ends without a stop was cut by the crop
    whole = [e for i, e in enumerate(E) if e['head'] and (i < len(E) - 1 or e.get('closed')) and not e.get('cut')]
    def near(hd): return [x for x in V if abs(x['pdf'] - h['pdf']) <= 1 and R.hk(x['head'])[:3] == R.hk(hd)[:3]
                          and difflib.SequenceMatcher(None, R.hk(x['head']), R.hk(hd)).ratio() >= 0.85]
    sc_ = lambda e: difflib.SequenceMatcher(None, R.hk(e['head']), R.hk(h['head'])).ratio()
    mine = max(whole, key=sc_, default=None)                        # the best match, not the first („Sahlin, C. Y.“
    if mine is not None and (sc_(mine) < 0.75 or any(e['head'] and sc_(e) > sc_(mine) for e in E)): mine = None   # / „Sahlin, E.“)
    if mine:
        out.append((h['pdf'], h['rb'], h['head'], R.REFSEP.join(R.rs(r) for r in mine['refs']), '', s + ' whole'))
        stat['order: entry read whole'] += 1
    part = next((e for e in E if (e['head'] is None and E.index(e) == 0) or (e['head'] and difflib.SequenceMatcher(None, R.hk(e['head']), R.hk(h['head'])).ratio() >= 0.75)), None)
    vr = []
    for x, z in h['refs']:                         # a one-OCR figure that breaks the ascending order is a scrap
        if ('only' in z) and vr and x[0] < vr[-1][0]: continue
        vr.append(x)
    if not mine and part and len(part['refs']) >= 3:     # the crop shows whole lines of the entry: splice them in, from the
        a, b = part['refs'][0][0], part['refs'][-1][0]    # vote's first figure equal to the read's first to its last equal
        i = next((k for k, r in enumerate(vr) if r[0] == a), None); j = next((k for k in range(len(vr) - 1, -1, -1) if vr[k][0] == b), None)
        if i is not None and j is not None and i <= j:
            new = vr[:i] + part['refs'] + vr[j + 1:]
            out.append((h['pdf'], h['rb'], h['head'], R.REFSEP.join(R.rs(r) for r in new), '', s + ' spliced'))
            stat['order: lines spliced in'] += 1; log.append('%s %s: %s -> %s' % (s, h['head'], ' '.join(map(R.rs, vr[i:j + 1])), ' '.join(map(R.rs, part['refs']))))
            mine = part
    if mine: pass
    else:
        theirs = {r[0] for e in E if e['head'] and difflib.SequenceMatcher(None, R.hk(e['head']), R.hk(h['head'])).ratio() < 0.75 for r in e['refs']}
        keep = [r for r in (x for x, _ in h['refs']) if r[0] not in theirs]
        out.append((h['pdf'], h['rb'], h['head'], R.REFSEP.join(R.rs(r) for r in keep), '', s + ' trimmed'))
        stat['order: figures of other entries taken out'] += 1; log.append('%s %s: %d figures taken out' % (s, h['head'], len(h['refs']) - len(keep)))
    for e in whole:                                # the other entries the crop shows whole
        if e is mine: continue
        nb = near(e['head'])
        if nb:
            x = max(nb, key=lambda y: (difflib.SequenceMatcher(None, R.hk(y['head']), R.hk(e['head'])).ratio(),
                                         bool(R.quotes(y['head'])) == bool(R.quotes(e['head']))))      # „Norden“ the journal, Norden the North
            old_ = [r for r, _ in x['refs']]
            if [R.rs(r) for r in old_] != [R.rs(r) for r in e['refs']] or x['hs'] == 'OPEN' or any(z.startswith('OPEN') for _, z in x['refs']):
                out.append((x['pdf'], x['rb'], e['head'], R.REFSEP.join(R.rs(r) for r in e['refs']), '', s + ' whole'))
                stat['order: a neighbour corrected'] += 1; log.append('%s neighbour %s: %s -> %s' % (s, x['head'], ' '.join(map(R.rs, old_)), ' '.join(map(R.rs, e['refs']))))
        else:
            prev_ = [x for x in V if x['pdf'] in (h['pdf'], h['pdf'] - 1) and R.hk(x['head']) < R.hk(e['head'])]
            if prev_:
                out.append((prev_[-1]['pdf'], '+after:' + prev_[-1]['rb'], e['head'], R.REFSEP.join(R.rs(r) for r in e['refs']), '', s))
                stat['order: entry inserted'] += 1; log.append('%s inserted %s' % (s, e['head']))
def main():
    V, st, lone = R.vote(); byk = {(h['pdf'], h['rb']): h for h in V}
    reads = {}
    for f in sorted(glob.glob(os.path.join(pm.PARTS, 'reads', 'r-g*-*.tsv'))) + sorted(glob.glob(os.path.join(pm.PARTS, 'reads', 'r-h*-*.tsv'))):
        for l in open(f, encoding='utf-8'):
            x = l.rstrip('\n').split('\t')
            if x and x[0] in KEY: reads[x[0]] = (x[1] if len(x) > 1 else '', x[2] if len(x) > 2 else '')
    ctl = [(s, reads[s][0], k['known']) for s, k in KEY.items() if k['kind'] == 'c' and s in reads]
    cok = sum(re.sub(r'\W', '', b) in [re.sub(r'<.*?>|\W', '', x[2:] if x[:2] in ('H ', 'T ') else x) for x in a.split(' / ')] for _, a, b in ctl)
    out = []; stat = C.Counter(); log = []
    for s, (txt, rem) in sorted(reads.items()):
        k = KEY[s]
        if k['kind'] != 'e': continue
        h = byk.get((int(k['pdf']), k['rb']))
        if s.startswith('h') and h is not None:
            order_read(s, txt, h, V, out, stat, log); continue
        if h is None:                               # an entry only tesseract had: is it in the vote under another reading?
            E = rd_entries(txt); n = int(k['pdf'])
            if not (E and E[0][0]): stat['ts-only, no head read'] += 1; log.append('%s ts-only %r read %r: no head, not applied' % (s, k['ts'], txt)); continue
            same = [x for x in V if abs(x['pdf'] - n) <= 1 and R.hk(x['head'])[:3] == R.hk(E[0][0])[:3] and difflib.SequenceMatcher(None, R.hk(x['head']), R.hk(E[0][0])).ratio() >= 0.8]
            if same and not any(x[0] == same[0]['pdf'] and x[1] == same[0]['rb'] for x in out):
                h = same[0]; stat['ts-only, applied to the vote entry'] += 1          # read it as that entry's crop
            elif same: stat['ts-only, in the vote already'] += 1; continue
            else:
                prev = [x for x in V if x['pdf'] in (n, n - 1) and R.hk(x['head']) < R.hk(E[0][0])]
                if not prev: stat['ts-only, no place'] += 1; log.append('%s %r: no place found' % (s, txt)); continue
                out.append((n if prev[-1]['pdf'] == n else prev[-1]['pdf'], '+after:' + prev[-1]['rb'], E[0][0], R.REFSEP.join(R.rs(r) for r in E[0][2]), '', s))
                stat['ts-only, inserted'] += 1; continue
        E = rd_entries(txt); has_head = bool(E and E[0][0])
        settled = {r[0] for r, z in h['refs'] if not z.startswith('OPEN')}
        readnums = {r[0] for e in E for r in e[2]}
        if has_head and '|' not in txt and settled <= readnums and \
                difflib.SequenceMatcher(None, R.hk(E[0][0]), R.hk(h['head'])).ratio() > 0.6:
            for j, (hd, sp, rf) in enumerate(E):
                if j and any(abs(x['pdf'] - h['pdf']) <= 1 and R.hk(x['head']) == R.hk(hd) for x in V): continue   # the vote has it
                out.append((h['pdf'], h['rb'], hd, R.REFSEP.join(R.rs(r) for r in rf), 'spaced' if sp else '', s))
            stat['whole'] += 1; continue
        if has_head and difflib.SequenceMatcher(None, R.hk(E[0][0]), R.hk(h['head'])).ratio() < 0.5 and not \
                any(difflib.SequenceMatcher(None, R.hk(e[0]), R.hk(h['head'])).ratio() >= 0.6 for e in E):
            # the crop shows another entry („Brongniart, A. 110.“ under Brentano's label): place that entry if the vote lacks
            # it, and take its figures out of this entry's OPEN ones
            for hd, sp, rf in E:
                if not any(abs(x['pdf'] - h['pdf']) <= 1 and R.hk(x['head'])[:3] == R.hk(hd)[:3] and difflib.SequenceMatcher(None, R.hk(x['head']), R.hk(hd)).ratio() >= 0.8 for x in V):
                    prev = [x for x in V if x['pdf'] in (h['pdf'], h['pdf'] - 1) and R.hk(x['head']) < R.hk(hd)]
                    if prev: out.append((prev[-1]['pdf'], '+after:' + prev[-1]['rb'], hd, R.REFSEP.join(R.rs(r) for r in rf), '', s)); stat['other entry inserted'] += 1
            theirs = {r[0] for e in E for r in e[2]}; new = []; lefts = []
            for r, z in h['refs']:
                if z.startswith('OPEN') and ({r[0]} | {int(x) for x in re.findall(r'\d+', z[5:])}) & theirs: stat['ref moved to the other entry'] += 1; continue
                new.append(r)
                if z.startswith('OPEN'): lefts.append('%s (%s)' % (R.rs(r), z[5:]))
            out.append((h['pdf'], h['rb'], h['head'], R.REFSEP.join(R.rs(r) for r in new), '', s + (' OPEN-left: ' + '; '.join(lefts) if lefts else '')))
            log.append('%s: crop shows %r, not %r' % (s, txt, h['head'])); continue
        # per reference
        RR = {r[0]: r for e in E for r in e[2]}; new = []; left = 0; lefts = []
        for r, z in h['refs']:
            if z in ('rb-only-body', 'ts-only-body') and new and r[0] < new[-1][0]:
                stat['junk ref dropped'] += 1; continue           # one OCR alone, and it breaks the ascending order
            if not z.startswith('OPEN'): new.append(r); continue
            cands = [r[0]] + [int(x) for x in re.findall(r'\d+', z[5:])]
            hit = next((c for c in cands if c in RR), None)
            if hit is not None: new.append(RR[hit]); stat['ref settled'] += 1
            elif ('rb-only' in z or 'ts-only' in z) and new and r[0] < new[-1][0]:
                stat['junk ref dropped'] += 1; log.append('%s %s: %s dropped (one OCR only, the read lacks it, and it breaks the ascending order after %s)' % (s, h['head'], R.rs(r), R.rs(new[-1])))
            elif has_head and ('rb-only' in z or 'ts-only' in z) and (r[0] < 10 or r[0] > 363):
                stat['junk ref dropped'] += 1; log.append('%s %s: %s dropped (one OCR only, the read lacks it, below 10 or past p. 363)' % (s, h['head'], R.rs(r)))
            else: new.append(r); left += 1; lefts.append('%s (%s)' % (R.rs(r), z[5:])); stat['ref still open'] += 1; log.append('%s %s: OPEN %s not in the read %r' % (s, h['head'], R.rs(r), txt))
        hd = h['head']
        if h['hs'] == 'OPEN' and has_head: hd = E[0][0]; stat['head settled'] += 1
        out.append((h['pdf'], h['rb'], hd, R.REFSEP.join(R.rs(r) for r in new), 'spaced' if (E and E[0][1]) else '', s + (' OPEN-left: ' + '; '.join(lefts) if left else '')))
    SK = os.path.join(pm.PARTS, 'pagecheck', 'spots-key.tsv')       # the page check's Register spots (pcspots.py): last
    if os.path.exists(SK):
        tags = {l.split('\t')[0]: l.split('\t')[1] for l in open(SK, encoding='utf-8').read().split('\n')[1:] if l}
        for f in sorted(glob.glob(os.path.join(pm.PARTS, 'pagecheck', 'spots-*.tsv'))):
            if f == SK: continue
            for l in open(f, encoding='utf-8'):
                x = l.rstrip('\n').split('\t')
                if len(x) < 2 or not tags.get(x[0], '').startswith('reg:'): continue
                _, n, rb = tags[x[0]].split(':', 2); h = byk.get((int(n), rb))
                if h is None: continue
                E = rd_entries(x[1].replace(' / ', ' ')); settled = {r[0] for r, z in h['refs'] if not z.startswith('OPEN')}
                if E and E[0][0] and settled <= {r[0] for r in E[0][2]}:
                    out.append((h['pdf'], h['rb'], E[0][0], R.REFSEP.join(R.rs(r) for r in E[0][2]), '', 'pc-' + x[0]))
                    stat['page-check spot: entry read whole'] += 1
                else: stat['page-check spot: partial, not applied'] += 1; log.append('pc-%s %s: read %r is partial' % (x[0], h['head'], x[1]))
    last = {}                                      # a key read again (an h- sheet after a g- sheet): the later source wins
    for x in out: last[(x[0], x[1])] = x[5].split()[0]
    out = [x for x in out if x[5].split()[0] == last[(x[0], x[1])] or x[1].startswith('+after:')]
    seen_ins = set(); ded = []
    for x in out:
        if x[1].startswith('+after:'):
            if (x[0], x[2]) in seen_ins: continue
            seen_ins.add((x[0], x[2]))
        ded.append(x)
    out = ded
    with open(R.READS, 'w', encoding='utf-8') as fo:
        fo.write('pdf\trb_head\thead\trefs\tstyle\tsource\n'); [fo.write('\t'.join(map(str, x)) + '\n') for x in out]
    open(os.path.join(R.OUT, 'readlog.txt'), 'w').write('\n'.join(log) + '\n')
    print('controls %d/%d; %s; %d rows -> reads.tsv; log in readlog.txt' % (cok, len(ctl), ', '.join('%s %d' % kv for kv in sorted(stat.items())), len(out)))
if __name__ == '__main__': main()

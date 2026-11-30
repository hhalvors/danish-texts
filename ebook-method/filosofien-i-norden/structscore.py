#!/usr/bin/env python3
"""structscore.py (2026-11-29) -- the structure reads (structsheets.py, STRUCT-READER-BRIEF.md) -> decisions draft.py applies.
    python3 ebook-method/filosofien-i-norden/structscore.py t1 [t2 ...]
-> .parts/vote/struct.tsv     kind TAB id TAB answer TAB text     (par: indented|flush; head: the setting or verse; petit)
   .parts/vote/decisions-struct.tsv   whole-line reads, in decisions.tsv's format (draft.py aligns them like the others)
Controls (par lines whose answer NB and RB agree on) are scored and printed."""
import os, re, sys, csv, glob, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagemap as pm
KEY = {r['sid']: r for r in csv.DictReader(open(os.path.join(pm.PARTS, 'sheets', 't-key.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
R = {}
for tag in sys.argv[1:]:
    for f in glob.glob(os.path.join(pm.PARTS, 'reads', 'r-%s-*.tsv' % tag)):
        for l in open(f, encoding='utf-8').read().splitlines():
            p = l.split('\t')
            if len(p) >= 3 and p[0] in KEY: R[p[0]] = (p[1].strip(), p[2].strip().lower(), p[3].strip() if len(p) > 3 else '')
S = C.Counter(); out = []; dec = []
for sid, (text, ans, rem) in sorted(R.items()):
    k = KEY[sid]
    if k['kind'] == 'par':
        a = 'indented' if 'indent' in ans else ('flush' if 'flush' in ans else '?')
        if k['why'].startswith('control'):
            ok = k['why'].endswith(a); S['control ' + ('right' if ok else 'WRONG')] += 1
            if not ok: print('  CONTROL WRONG', sid, k['why'], ans)
            continue
        S['par ' + a] += 1; out.append(('par', k['ids'], a, text))
    elif k['kind'] == 'head':
        S['head ' + ('verse' if 'verse' in ans else 'head')] += 1; out.append(('head', k['ids'], ans, text))
    elif k['kind'] == 'petit':
        S['petit ' + ans] += 1; out.append(('petit', k['ids'], ans, text))
    elif k['kind'] == 'line':
        S['line'] += 1
        if re.search(r'(?i)filosofien i norden|anathon aall|1918\. no\.', text) or text.strip(' -[]').lower() in ('', 'blank'):
            out.append(('junk', k['ids'], 'running head' if re.search(r'(?i)norden|aall|1918', text) else 'blank paper', text)); S['junk'] += 1
        elif text and text != '?': out.append(('line', k['ids'].split(',')[0], '-', text))
print(', '.join('%s %d' % kv for kv in sorted(S.items())))
with open(os.path.join(pm.PARTS, 'vote', 'struct.tsv'), 'w', encoding='utf-8') as f:
    f.write('kind\tid\tanswer\ttext\n'); [f.write('\t'.join(x) + '\n') for x in out]
with open(os.path.join(pm.PARTS, 'vote', 'decisions-struct.tsv'), 'w', encoding='utf-8') as f:
    f.write('id\treading\tstyle\tsure\ttag\twhy\n'); [f.write('\t'.join(x) + '\n') for x in dec]
print('-> struct.tsv %d, decisions-struct.tsv %d' % (len(out), len(dec)))

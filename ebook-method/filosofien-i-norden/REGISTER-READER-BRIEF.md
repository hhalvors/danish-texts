# Register-reader brief: entries of the Navn- og sakregister of Anathon Aall, *Filosofien i Norden* (1919), read blind

(2026-11-29.)  You read crops of the index at the back of a Norwegian book of 1919: two columns of small type, each entry
a head (a name, `Aars, Kr. B.-R.`, or a subject, `Aarsak, -loven, -sætningen`) followed by page numbers in old-style
figures, `25 fg. 44. 90. 182 fg. 331 ff.`, the turn-over lines indented.  Your reading is compared by script with machine
readings you are **not shown**.  Read the print and nothing else.

## What you receive
Your instruction names sheets, e.g. `g-01 ... g-08`:
`/Users/hhalvors/danish-texts/texts/aall/filosofien-i-norden/.render/aall-<SHEET>.png`.  Stage ALL of them with
`mcp__remote-devices__device_stage_files` in ONE call, then Read each staged image.  If two device calls fail, stop and
report.  Each crop has a grey label `ID   one Register entry`, or `ID   lines of one Register entry` when only the lines
that matter were cut out: then a short red stroke stands where lines were left out.  Zoom (python/PIL, 2-3x) wherever a
figure is in doubt: old-style figures are low and easily confused (1 looks like a small capital I; 3/8, 5/6, 0/9 need
care).  A crop may hold the end of the entry above or the start of the one below: transcribe only the entry the crop is
centred on, and say in REMARK if the crop seems to show a different entry from what its lines suggest.

## Blind means blind
Open nothing else in the repo.  Write exactly what is printed, misprints included; never complete or correct.

## What to write
One TSV, APPENDED after every sheet with python (real TABs):
`~/mnt/danish-texts/texts/aall/filosofien-i-norden/.parts/reads/r-g<TAG>-<YOURNAME>.tsv` (mkdir -p first).

    ID ⇥ TEXT ⇥ REMARK

- **TEXT**: the entry as one line: head, then every page reference in order, its printed lines joined by single spaces;
  `|` where a red stroke stands.  A word divided at a line end written whole.  Exactly as printed: `fg.` and `ff.`,
  every stop and comma, » « „ “ " as seen, ä ö ü å ø æ é as seen, a dash `—` or hyphen `-`, `se` cross-references.
- **Markup**: l e t t e r s p a c e d words as `<sp>word</sp>`; italic `*word*`.
- **REMARK**: empty unless a figure is doubtful (`doubt: 138 or 188`), the type is damaged, or something looks like a
  misprint.

## When done
Return ONE line: `REGISTER-READ: <file> | <n> rows | <anything you could not read>`.

## Sheets `aall-h-NN` (labels `Register lines: transcribe every line`)
These crops are cut where an entry's page numbers stop ascending, with a line of context above and below.  Here write
EVERY printed line of the crop, top to bottom, as ONE row per crop, the lines separated by ` / `, and begin each line
with `H ` if it starts at the column's left edge (an entry's head) or `T ` if it is indented (a turn-over line of the
entry above), e.g.

    h03-02 ⇥ T 110. 178. / H Darwin, Erasmus 110. / H Daub, C. 93. 166 fg. ⇥

A line cut through by the crop's edge: write what you can see and say `cut` in REMARK.  A red stroke: `|`.
Everything else as above (exact figures, fg./ff., stops, <sp> for letterspacing).  The file is r-h<TAG>-<YOURNAME>.tsv.

# Front-reader brief: the Forord and front-matter spots of Anathon Aall, *Filosofien i Norden* (1919), read blind

(2026-11-29.)  You read strips of a printed Norwegian book of 1919 (Kristiania), antiqua, in the riksmål of the time
(lower-case nouns, *aa* for å, *tænkning*, *utgit*, *hadde*).  Your reading is compared by script with machine readings
you are **not shown**.  Read the print and nothing else.

## What you receive
Six PNGs on Hans's computer:

    /Users/hhalvors/danish-texts/texts/aall/filosofien-i-norden/.render/aall-f-08.png   Forord, p. III, upper part
    .../aall-f-09.png   Forord, p. III, lower part (with its footnote)
    .../aall-f-10.png   Forord, p. IV
    .../aall-f-spots1.png, aall-f-spots2.png, aall-f-spots3.png   six items S1-S6, each under a grey label

Stage all six with `mcp__remote-devices__device_stage_files` in ONE call, then Read each staged image.  If two device
calls fail, stop and report.  Zoom wherever anything is doubtful: crop and enlarge the staged PNG in your own container
with python/PIL (2x-3x).  The old-style figure 1 looks like a small capital I: in a number it is the figure 1; say so in
REMARK wherever the difference matters (a series or issue number).

## Blind means blind
Open nothing else in the repo (no transcription.tex, .parts/, other .render/ files, Runeberg or OCR).  Write exactly
what is printed, misprints included: never correct, modernise or complete a word.

## What to write
One TSV, APPENDED after every sheet with python (real TABs):
`~/mnt/danish-texts/texts/aall/filosofien-i-norden/.parts/reads/r-f1-<YOURNAME>.tsv` (mkdir -p its folder first).

    ID ⇥ N ⇥ TEXT ⇥ REMARK

- **Forord strips** (ID `f-08`, `f-09`, `f-10`): ONE ROW PER PRINTED LINE, N = the line's number in the strip (1, 2,
  ...), including the heading, the running head or folio if shown (REMARK `running head` / `folio`), the footnote's lines
  (REMARK `note`), and the signature lines.  A word divided at the line end is written as printed, with its hyphen
  (`op-`); the next row starts with the rest (`gaven`).  A new paragraph: REMARK `indented`.
- **Markup** (all strips): small capitals as `<sc>Aall</sc>` in normal case; l e t t e r s p a c e d words as
  `<sp>word</sp>`, spacing removed; italic `*word*`; bold `<b>..</b>`; a raised note figure as `^1`.  é è ä ö ü å ø æ ß
  differ; » « „ “ as seen; — (long dash) and - differ.  Look carefully for letterspacing and italics in the Forord: it
  matters whether there are any.
- **S1, S3** (one line each, from two title pages): the line exactly, with its capitals as printed (a line set in small
  capitals: say so in REMARK, and write it in capitals as seen).  In REMARK say, for each numeral and roman numeral in
  it, exactly what is printed: `II.` or `I,` or `I.`; `No. 1` (old-style figure) or `No. I` (capital I).
- **S2, S5** (controls): the one line.
- **S4**: two whole pages, LEFT and RIGHT, at small scale.  N = 1: `same` or `different` as settings of type; then one
  row per difference you can see (N = 2, 3, ...): text, line breaks, sizes, rules, ornaments, stamps or handwriting,
  saying which side has what.  Do not transcribe the pages.
- **S6** (the top of one text page): ONE ROW PER PRINTED LINE, as for the Forord.  Then a final row, N = `head?`: `yes`
  if any line in it is a heading (centred, bold, larger, or a numbered title standing alone), with which line; else `no`.
- **REMARK**: empty unless something is doubtful (`doubt: tids- or tid-`), damaged, or looks like a misprint.

## When done
Return ONE line: `FRONT-READ: <file> | <n> rows | <anything you could not read>`.

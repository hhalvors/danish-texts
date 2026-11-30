# Structure-reader brief: Anathon Aall, *Filosofien i Norden* (1919), read blind

(2026-11-29.)  You look at crops of a printed Norwegian book of 1919 (antiqua, riksmål of the time: *saadan*, *tænkning*,
*hadde*, lower-case nouns; quotations in Swedish, Danish, German).  Each crop shows a few printed lines with ONE line or
group of lines boxed in red, and a grey label `ID   p. N   QUESTION`.  Your answers are compared by script with
machine readings you are **not shown**; some crops are controls whose answer is known.  Read the print and nothing else.

## What you receive
Your instruction names sheets.  Each is a PNG on Hans's computer:
`/Users/hhalvors/danish-texts/texts/aall/filosofien-i-norden/.render/aall-<SHEET>.png`.  Stage ALL your sheets with
`mcp__remote-devices__device_stage_files` in ONE call (at most two calls), then Read each staged image.  If two device
calls fail, stop and report.  Zoom (crop and enlarge with python/PIL in your own container) wherever you are unsure.

## Blind means blind
Open nothing else in the repo.  Write exactly what is printed, misprints included: never correct, modernise or complete.

## The questions (the label says which)
- **HEAD**: write the boxed line(s), ` / ` between printed lines.  ANSWER: how it is set, from these words: `centred` or
  `left`, `bold` or `roman`, `sans` (sans-serif, no serifs) or `serif`, and `larger`, `same` or `smaller` (than the
  text lines around it); e.g. `centred bold sans larger`.  If the boxed lines are a quotation in verse rather than a head,
  ANSWER `verse` (and `centred` or `indented`).
- **PARAGRAPH?**: does the boxed line BEGIN with an indent, i.e. start a new paragraph?  ANSWER `indented` or `flush`
  (compare its left edge with the lines above and below).  TEXT: the line's first three words only.
- **SMALL TYPE?**: ANSWER `small` if the boxed line is in smaller type than the main text above, else `normal`; add
  `indented` if the block is set in from the left margin.  TEXT: the first three words.
- **write the WHOLE boxed line**: TEXT = the whole line exactly as printed; ANSWER `-`.  Markup: small capitals (a full
  capital then capitals the height of lower-case letters, e.g. names) `<sc>Geijer</sc>`; l e t t e r s p a c e d
  words `<sp>...</sp>`; italics `*...*`; a raised note numeral `^1`; Greek in Greek letters with accents; a word divided
  at the line end with its hyphen as printed (`be-`).  é è ä å ö ø ü differ; » « „ “ as seen; — and - differ.

## What to write
One TSV file, created with `mkdir -p` for its folder, APPENDED after every sheet with python (real TABs):
`~/mnt/danish-texts/texts/aall/filosofien-i-norden/.parts/reads/r-<TAG>-<YOURNAME>.tsv`, one line per crop:

    ID ⇥ TEXT ⇥ ANSWER ⇥ REMARK

REMARK: empty unless something is doubtful (`doubt: indent slight`), damaged, or looks like a misprint.

## Report back
At most 80 words: the file, its number of lines, anything you could not read.  Do not paste readings.

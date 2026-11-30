# Note-reader brief: the footnotes of Anathon Aall, *Filosofien i Norden* (1919), read whole and blind

(2026-11-29; adapted from ebook-method/religioese-tanketyper/NOTE-READER-BRIEF.md.)  You read strips of a printed
Norwegian book of 1919 (Kristiania), antiqua, in the riksmål of the time: lower-case nouns, *aa* for å (*saadan*,
*tænkning*, *utgit*, *nogen*, *hadde*, *forfatter*, *avh.*, *bd.*, *s. 64 fg.*, *l. c.*).  Each strip is the FOOTNOTE
block at the foot of one page (small type), full of titles and quotations in **Swedish** (ä, ö: *förnämsta*), **Danish**
(*Aar*, *Afhandling*, capitalised nouns), **German** (ä ö ü ß), Latin, French, English.  A few strips are instead a single
line of the main text (larger type): those are controls.  Your reading is compared by script with machine readings you
are **not shown**.  Read the print and nothing else.

## What you receive
Your instruction names sheets, e.g. `n1-01 ... n1-08`.  Each is a PNG on Hans's computer:

    /Users/hhalvors/danish-texts/texts/aall/filosofien-i-norden/.render/aall-<SHEET>.png

Stage ALL your sheets with `mcp__remote-devices__device_stage_files` in ONE call (at most two calls), then Read each staged
image.  If two device calls fail, stop and report.  Each strip has a grey label `ID   p. N   NOTES` (or `one line`), and
`(part 1 of 2)` where a tall note block was cut into two strips.  Zoom wherever the small type is doubtful: crop and
enlarge the staged PNG in your own container with python/PIL (2x or 3x) -- accents, ä/å, ö/ø, ü/ii, 1/l/I, c/e, a stop
or a comma all need it.  The old-style figure 1 looks like a small capital I: in a number it is the figure 1.

## Blind means blind
Do not open anything else in the repo (no transcription.tex, no .parts/, no .render/ other than your sheets, no Runeberg,
no OCR).  Write exactly what is printed, misprints included: never correct, modernise or complete a word; keep the
period's spelling (*hadde*, *forsøk*, *aarh.*), Swedish ä ö only where printed, å ø only where printed.

## What to write
One TSV file, created with `mkdir -p` for its folder, then APPENDED after EVERY sheet (so nothing is lost and nothing is
written twice), using python so the TABs are real:

    ~/mnt/danish-texts/texts/aall/filosofien-i-norden/.parts/reads/r-<TAG>-<YOURNAME>.tsv

    python3 - <<'PY'
    rows = [("n1-03-02", "1", "Se min avh. ...", ""), ...]
    open("/sessions/.../r-n1-a.tsv", "a", encoding="utf-8").write("".join("\t".join(r) + "\n" for r in rows))
    PY

(the path inside the device shell is `$HOME/mnt/danish-texts/...`; expand $HOME with os.path.expanduser('~')).
One line per NOTE, in the order printed (a strip with three notes gives three lines):

    ID ⇥ LABEL ⇥ TEXT ⇥ REMARK

- **ID**: the strip's ID exactly as on its label (the same ID on each line of that strip).
- **LABEL**: the note's printed numeral (`1`, `2`, `3` ...; write what you see, even if the order looks wrong); `cont`
  for lines at the top of a strip that continue a note begun on the page before or in the previous part (no numeral);
  `line` for a strip of main text (a control: write that one line).
- **TEXT**: the whole note as running text, its printed lines joined with single spaces.  A word divided at a line end
  is written whole (`universitetet`); if the hyphen might be a real hyphen (`dansk-norske`, `Ueberweg-Oesterreichs`),
  write it as printed and put `hyphen at line end: dansk-` in REMARK.  A note cut by the end of the strip just stops;
  do not complete it.
- **Markup**: small capitals (a name as a full capital followed by capitals the height of lower-case letters, often an
  author's name: GEIJER) as `<sc>Geijer</sc>` in normal case; l e t t e r s p a c e d words as `<sp>Determinismen</sp>`,
  the spacing removed; italic words as `*Grundriss der Geschichte*`; bold as `<b>..</b>`; a raised figure (a mark, or
  `2den`) as `^2`; Greek in Greek letters with accents as printed.
- **Exactly as printed**: é è ê ë ä ö ü å ø æ ß are all different; » « „ “ " ' as seen; — (long dash) and - (hyphen)
  differ; keep the print's spacing before ; : ? ! and its abbreviations (`s.`, `fg.`, `ff.`, `bd.`, `l. c.`, `Vid.-selsk.`).
- **REMARK**: empty unless something is doubtful (`doubt: 3 or 8 in 1893`), damaged (`broken letter: e?`), a pencil
  mark, or looks like a misprint (`misprint? sorn`).

## Second-reader sheets (`aall-s-NN.png`)
Each crop shows a few lines of a note block with ONE printed line boxed in red, labelled `ID   p. N   write the WHOLE line
in the red box`.  Write that whole line, as `ID ⇥ line ⇥ TEXT ⇥ REMARK`, with the same rules and markup as above (a word
divided at the end of the boxed line: write the part in the box with its hyphen, `be-`).  Zoom on every letter you are not
certain of: these lines were chosen because a reader and the machines disagreed somewhere in them.

## Mark sheets (`aall-m-NN.png`): find the note marks in the MAIN TEXT
Strips labelled `BODY TEXT: list every raised note numeral` show lines of the main text (larger type).  Somewhere in
them may be a small RAISED numeral after a word (a note mark: `land¹.`, `»Eller«³`); the old-style 1 looks like a small
raised I.  Look along every line (zoom 2-3x, in pieces), and write one line per raised numeral you find:

    ID ⇥ mark ⇥ N ⇥ WORD ⇥ REMARK

where N is the numeral and WORD the printed word it follows, with its punctuation as printed around the mark
(`land^1.`, `»Eller«^3`, `1890^1.`: the year 1890 with mark 1).  If a strip has a red box, report only the numerals in the
boxed line.  If you find none in a strip, write `ID ⇥ mark ⇥ none ⇥ - ⇥` (say in REMARK if something might be one).
Figures that sit on the line (years, page numbers `s. 64`, `2den`, `1ste`) are NOT marks.  A strip labelled `NOTES` is
read as in the main brief.

## Report back
At most 80 words: the file, its number of lines, anything you could not read.  Do not paste readings into the report.

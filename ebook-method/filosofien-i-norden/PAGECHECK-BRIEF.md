# Reader brief: sampled page check, Anathon Aall, *Filosofien i Norden* (Kristiania 1919)

(2026-11-30; adapted from ebook-method/formel-logik/PAGECHECK-BRIEF.md.)  You transcribe whole printed pages of a
Norwegian book of 1919 in antiqua, exactly as printed, at the image, and answer a few spot questions.  You see no other
text of the book and need none: read only what you see.  Your reading is compared word by word with an existing
transcription, so exactness matters more than speed.  Never correct, modernise or guess toward sense: the book keeps the
riksmål of its time (*paa*, *tænkning*, *utgit*, *hadde*, lower-case nouns), quotes Swedish (ä ö), Danish and German
(ä ö ü ß), and misprints stay misprints.

## The images
Sheets on Hans's computer (device paths for staging), the names your instruction gives, e.g.
`/Users/hhalvors/danish-texts/texts/aall/filosofien-i-norden/.render/aall-pc-01.png`.  Stage all your sheets with
`mcp__remote-devices__device_stage_files` in ONE call (two at most), then Read each staged image in order.  Page sheets
(`aall-pc-NN`) are labelled `p. N   strip k of K`; the strips of a page follow each other without overlap and cover the
whole page, head to foot.  Zoom (crop and enlarge the staged PNG with python/PIL, 2-3x) wherever a letter, accent or
small figure is doubtful: the footnotes are in small type.  Do not open anything else in the repo: the check is blind.
If two device calls fail, stop and report.

## What you write for the page sheets
One file, `~/mnt/danish-texts/texts/aall/filosofien-i-norden/.parts/pagecheck/reading-<YOURNAME>.txt`, written with
`mcp__remote-devices__device_bash` (python, so nothing is mangled), rewritten whole after every sheet.
- At the start of each page, a line `=== p. N` (N from the label).
- Then **one printed line per line of your file**, in order, exactly as printed.  Do not join or re-wrap lines.
- The running head (page number, author or title, „H.-F. Kl.“): one line `HEAD ...`.  A signature line at the foot
  („Vid.-Selsk. Skrifter. II. H.-F. Kl. 1918. No. 1.“): `SIG ...`.
- A word divided at the line end: end the line with `=` in place of the hyphen (`tænk=`); the next line begins with the
  rest (`ning ...`).  A real hyphen at a line end (a compound, `dansk-`/`norske`): write `-` and say nothing.
- Letters, punctuation and quotation marks exactly as printed: „ “ » « ' ’; — (long dash) and - (hyphen).
- *Italic* words between asterisks: `*Grundriss der Geschichte*`.
- Names in SMALL CAPITALS (a full capital, then capitals the height of lower-case letters): `<sc>Høffding</sc>`.
- L e t t e r s p a c e d words, written unspaced, between underscores: `_tænkning_`; a spaced run: `_den nye tid_`.
  Look carefully for letterspacing: it is this book's main emphasis, and it is easy to miss.
- Bold headings as plain text.  A short printed rule: a line `RULE`.
- A raised figure (a note mark, `2den`): `^1` — so `filosofi^1.` and `2^den`.
- **Footnotes** (small type at the foot): each note starts with a line `NOTE ^1 ...` (its printed figure), its further
  lines plain.  A note continued from the page before: its first line `NOTE cont ...`.
- Greek in Greek letters.  A letter you cannot make out: your best reading followed by `[?]`.  Never leave a word out.

## Spot sheets (`aall-ps-NN`)
Each crop has a grey label `psNN-KK   ...`.  Write a second file, `.../.parts/pagecheck/spots-<YOURNAME>.tsv` (python,
real TABs), one row per crop: `psNN-KK ⇥ TEXT ⇥ ANSWER`.  TEXT: the crop's printed lines exactly, separated by ` / `,
with the markup above (`^2` raised figures, `_spaced_`, `*italic*`, `<sc>..</sc>`).  ANSWER: for a gap, whether a printed
rule stands in it (`rule: short, centred` / `no rule`); for a Register entry, nothing (the TEXT is the answer); for
„o. l“ or „o. 1“: `letter l` or `figure 1`.

## When done
Check that every page has its `=== p. N` line, and reply with ONE line:
`pagecheck: P pages, L lines, uncertain [?] U, spots S`.

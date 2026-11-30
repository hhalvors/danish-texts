# Reader brief: blind crop sheets for Anathon Aall, *Filosofien i Norden* (1919)

(adapted 2026-11-29 from ebook-method/religioese-tanketyper/READER-BRIEF.md; v2 the same day for the batches: several
boxes in one crop, append after each sheet, STYLE sheets)

You are reading crops of a printed Norwegian book of 1919 (Kristiania), set in antiqua (roman type), in the riksmål of
the time: lower-case nouns, *aa* for å (*saadan*, *tænkning*, *utgit*, *bøker*, *nogen*, *mænd*, *hadde*).  Long
quotations and titles in **Swedish** (ä, ö: *förnämsta*, *människans*), **Danish**, **German** (ä, ö, ü, ß) and some
Latin, French and Finnish occur, mostly in the footnotes (small type).  Your reading decides between machine readings you
are **not shown**.  Read the print and nothing else.

## What you receive
Your instruction names sheet files.  Each is a PNG on Hans's computer:

    device path: /Users/hhalvors/danish-texts/texts/aall/filosofien-i-norden/.render/aall-<SHEET>.png

Stage them into your container with `mcp__remote-devices__device_stage_files` (all your sheets in ONE call; at most two
calls), then Read each staged image.  If two device calls fail, stop and report.  Each sheet is a column of crops; every
crop has a label `ID  p. N`, and a spot boxed in red.  A crop may have TWO OR MORE red boxes: then write every boxed
word, in reading order, space-separated (left to right, upper line first).  A label that says `(divided word: both parts
boxed)` marks a word broken at the end of a line: write it as ONE word with the hyphen where the print has it
(`be-stemthet`).  If a box sits on empty paper or cuts a word in half, write `?` and say in NOTE what is next to it.  A label that
says `ALL WORDS IN THE BOX` asks for every word inside the box (it may be one or several whole lines), in reading order,
with ` / ` between printed lines, letterspaced words written closed up (`identitetslære`, STYLE `spaced`).

## Blind means blind
Do not open anything else in the repo: not `transcription.tex`, not `.parts/` (vote/, sheets/, OCR, Runeberg), not the
scan's text layer.  Do not guess what the "expected" reading is; some crops are controls whose reading is known.
Write exactly what is printed, misprints included: never correct, modernise or complete a word, and never "normalise"
the spelling to modern Norwegian, Danish or Swedish (keep *aa*, *hadde*, *forsøk*, *nogen*; keep ä/ö in Swedish and
German, å/ø only where printed).

## What to write, and where
One TSV file, written with `mcp__remote-devices__device_bash`: after EVERY sheet, APPEND that sheet's lines (a heredoc,
`cat >> FILE <<'EOF2' ... EOF2`), so nothing is lost if you stop and nothing is written twice:

    ~/mnt/danish-texts/texts/aall/filosofien-i-norden/.parts/reads/r-<TAG>-<YOURNAME>.tsv

(create the folder with `mkdir -p` first).  `<TAG>` is the sheets' prefix (`b3`, `e`); `<YOURNAME>` is the letter in your
instruction.  One line per crop, five fields separated by a TAB, the crop's ID first exactly as on its label:

    ID <TAB> READING <TAB> STYLE <TAB> SURE <TAB> NOTE

- **READING**: the boxed word exactly as printed, with the punctuation printed against it (a comma, stop, quotation
  mark, bracket that touches the word) -- INCLUDING such a mark or a superscript note numeral that falls just outside
  the red box: the box marks the word, not the exact extent of its marks.  A superscript note mark is written `^1` (`vilkaar^1.`).  Quotation marks as
  printed: `»` `«` (guillemets, either direction: write the one you SEE), `„` `“` `"`.  A dash is `—`.  If the box holds
  more than one word, write all of them, space-separated, and say so in NOTE.  If the box is empty or misplaced, write
  `?` and describe it in NOTE.  A word divided at the line end: write the part in the box with its hyphen (`be-`).
- **STYLE**: `roman`, `italic`, `smallcaps` (capitals the height of lower-case letters after a full capital: G JERDSJØ),
  `spaced` (letters set apart: l e t t e r s p a c e d), `bold`, or a combination `smallcaps+spaced`.
- **SURE**: `yes`, or `no` when a letter is broken, faint, or ambiguous (say which letter in NOTE).
- **NOTE**: anything odd: a broken letter, a misprint you see, a turned letter, ink, a mark you cannot name.

## STYLE sheets (`aall-eNN.png`)
A grid of 24 small crops, each one word boxed in red with a little of its line for comparison, labelled `e-NN-KK`.
Judge only the boxed word's STYLE.  Write `ID <TAB> - <TAB> STYLE <TAB> SURE <TAB> NOTE` (READING is `-`).  Compare the
boxed word with its neighbours: **smallcaps** = a full capital followed by capitals no taller than the lower-case letters
next to it (or all such small capitals); **spaced** = the letters set visibly apart, wider than in the neighbouring words;
both at once is `smallcaps+spaced`.  An ordinary capitalised word is `roman`.

## The spot page
Your instruction may also name a spot page (two halves, `-spot-a` and `-spot-b`, one printed page).  Do not transcribe
it.  Report in a second file, `.../reads/spot-<TAG>-<YOURNAME>.md`, in short numbered points: the running head; how a
chapter or section heading is set (size, capitals, centred, numbering); how emphasis appears in the text (italic?
letterspacing? small capitals? for what kinds of words?); how notes are marked and set (superscript numerals? per page?
a rule above them? the notes' first line indented?); quotation marks used; figures (old-style 1907?); anything else
an editor must reproduce.

## Report
When done, reply in at most 120 words: sheets read, lines written, crops you were unsure of, anything that went wrong.

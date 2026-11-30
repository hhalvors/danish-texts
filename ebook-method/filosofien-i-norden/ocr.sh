#!/bin/bash
# ebook-method/filosofien-i-norden/ocr.sh (2026-11-29) -- the tesseract witness for Aall, Filosofien i Norden (1919).
#
#   sh ebook-method/filosofien-i-norden/ocr.sh [SECONDS]
#
# Reads every canvas of the scan with tesseract (tessdata_fast, nor+dan, --psm 4) into
# texts/aall/filosofien-i-norden/.parts/ocr/NNNN.txt (NNNN = PDF page = NB canvas; printed page = NNNN - 10).
# Resumable: pages already read are skipped; with SECONDS it stops starting new pages after that many seconds
# (the Cowork shell allows 180 s a call; on your own machine just run it without an argument, ~40 min on 4 cores).
# Needs tesseract, pdfimages (poppler), curl.  The page images are taken from the scan itself (pdfimages -j: NB's own
# JPEGs, not re-encoded) into $WORK (default /tmp/aall/img); the language data into $WORK/../tdfast.
# Measured on p. 14: tessdata_fast is as good as tessdata_best here (10 vs 15 disagreements with Runeberg) and 4x faster.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
OUT=$ROOT/texts/aall/filosofien-i-norden/.parts/ocr; WORK=${WORK:-/tmp/aall/img}; TD=$(dirname "$WORK")/tdfast
mkdir -p "$OUT" "$WORK" "$TD"
if [ $(ls "$WORK" | wc -l) -lt 391 ]; then
  PDF=$(cd "$ROOT" && python3 scans.py path aall/filosofien-i-norden)
  pdfimages -j "$PDF" "$WORK/x"
  for f in "$WORK"/x-*.jpg; do n=${f##*/x-}; n=${n%.jpg}; mv "$f" "$WORK/$(printf '%04d' $((10#$n + 1))).jpg"; done
fi
for l in dan nor osd; do [ -s "$TD/$l.traineddata" ] || curl -sS -L -o "$TD/$l.traineddata" \
  https://github.com/tesseract-ocr/tessdata_fast/raw/main/$l.traineddata; done
export TESSDATA_PREFIX=$TD OMP_THREAD_LIMIT=1
T0=$(date +%s); LIM=${1:-999999}; NP=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)
for f in "$WORK"/*.jpg; do b=$(basename "$f" .jpg); [ -s "$OUT/$b.txt" ] || echo "$f"; done | \
  xargs -P "$NP" -I{} bash -c 'b=$(basename {} .jpg); [ $(( $(date +%s) - '"$T0"' )) -gt '"$LIM"' ] && exit 0;
    tesseract {} "'"$OUT"'/$b.part" -l nor+dan --psm 4 >/dev/null 2>&1 && mv "'"$OUT"'/$b.part.txt" "'"$OUT"'/$b.txt"'
echo "$(ls "$OUT" | grep -c '^[0-9]*\.txt$') of 391 canvases read"

"""pagemap.py -- Anathon Aall, Filosofien i Norden (Kristiania 1919; Videnskapsselskapets Skrifter. II. Hist.-filos.
Klasse 1918. No. 1).  Scan: ~/bibliotek/Aall, Anathon/1919-filosofien-i-norden.pdf (SCANS.tsv aall/filosofien-i-norden),
Nasjonalbiblioteket, 391 canvases at 400 dpi, NB's ALTO as the text layer.  PDF = NB canvas = Runeberg file number;
printed page = PDF - 10 in the body (NB's labels; to confirm at the image)."""
import os, subprocess
AUTHOR = 'aall'
FIRST_PRINTED, LAST_PRINTED, OFFSET = 1, 380, 10       # body 1-363, Register to c. 380: to confirm
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
BOOK = os.path.join(ROOT, 'texts', 'aall', 'filosofien-i-norden'); PARTS = os.path.join(BOOK, '.parts')
IMG = os.environ.get('IMG', '/tmp/aall/img')            # page images: pdfimages -j from the scan (ocr.sh makes them)
DPI = 400                                               # NB's canvases; ALTO is in mm10: px = mm10 * 400 / 254
def scan_path():
    if os.environ.get('SCAN'): return os.environ['SCAN']   # a session where ~/bibliotek is mounted elsewhere (Cowork)
    return subprocess.run(['python3', os.path.join(ROOT, 'scans.py'), 'path', 'aall/filosofien-i-norden'],
                          capture_output=True, text=True, check=True).stdout.strip()
def pdfpage(p): return p + OFFSET
def printed(n): return n - OFFSET
HEAD = r'(?i)^\W*(\S{1,4}\s+)?([i1l]9[i1l\d]{2}\W|filos|fii\.?os|norden|anath|aall|h\.-f\.).{0,60}$|^\W*[\dIilOo]{1,4}\W*$'   # running heads (misread: i9i8, fii.osofien), bare folios

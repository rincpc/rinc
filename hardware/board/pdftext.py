# /// script
# dependencies = ["pypdf", "cryptography"]
# ///
"""A datasheet's text, page by page, to search (some, as Microchip's, are encrypted: cryptography reads them).
uv run pdftext.py datasheet.pdf out.txt"""
import sys
from pypdf import PdfReader

reader = PdfReader(sys.argv[1])
with open(sys.argv[2], 'w', encoding='utf-8', newline='\n') as f:
  for i, page in enumerate(reader.pages):
    f.write('\n=== page %d\n' % (i + 1)); f.write(page.extract_text() or '')
print(len(reader.pages), 'pages')

# -*- coding: utf-8 -*-
"""Create a self-contained offline form tied to the exact blind sheet."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parents[1]
review = root / 'review'
sheet = (review / 'blind_sheet_round2.png').read_bytes()
reference = (root / 'artifacts' / 'style_crop.png').read_bytes()
image_uri = 'data:image/png;base64,'
template = (review / 'reviewer_form.html.in').read_text(encoding='utf-8')
output = review / 'Раунд_2.html'
output.write_text(template
                  .replace('@SHEET_SHA@', sha256(sheet).hexdigest())
                  .replace('@SHEET_IMAGE@', image_uri + b64encode(sheet).decode('ascii'))
                  .replace('@REF_IMAGE@', image_uri + b64encode(reference).decode('ascii')),
                  encoding='utf-8')

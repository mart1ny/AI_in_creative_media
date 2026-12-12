# -*- coding: utf-8 -*-
from pathlib import Path
import json,hashlib
from PIL import Image
r=Path(__file__).resolve().parents[1]; a=r/'artifacts'
p=json.loads((a/'passport.json').read_text());m=json.loads((a/'results.json').read_text());pre=json.loads((a/'pre_run.json').read_text())
assert [k for k in p['A'] if p['A'][k]!=p['B'][k]]==['content_layer']
assert p['A']['content_layer']=='relu4_2' and p['B']['content_layer']=='relu2_2'
assert pre['time_utc']==p['start_utc'] and p['start_utc']<p['end_utc']
for tag in ['A','B','A_repeat']:
 im=Image.open(a/(tag+'.png')).convert('RGB');assert im.size==(192,192)
 assert hashlib.sha256(im.tobytes()).hexdigest()==m[tag]['pixel_sha256_full']
assert m['A']['pixel_sha256_full']==m['A_repeat']['pixel_sha256_full']
for name,sha in p['input_file_sha256'].items(): assert hashlib.sha256((r/'data'/name).read_bytes()).hexdigest()==sha
assert hashlib.sha256((r/'src/lab14_lib.py').read_bytes()).hexdigest()==p['source_sha256']
nb=json.loads((r/'notebooks/LR14_3.ipynb').read_text());assert any(c.get('outputs') for c in nb['cells'])
assert not any(o.get('output_type')=='error' for c in nb['cells'] for o in c.get('outputs',[]))
print('PASS: variant, one factor, pre-run record, pixel hashes, repeat, inputs, source, notebook outputs')

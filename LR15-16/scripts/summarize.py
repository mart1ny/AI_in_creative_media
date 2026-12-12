"""Recompute paired summaries directly from the exported cloud artifacts."""
from pathlib import Path
from statistics import mean, stdev
import csv
import hashlib
import json
from PIL import Image

r=Path(__file__).resolve().parents[1]
a=r/'artifacts'
def read(name):return json.loads((a/name).read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def pixels(path):
    with Image.open(path) as im:return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()

p=read('passport.json')
rows=read('metrics.json')
rows={x['id']:x for x in rows}
assert set(rows)=={f'{s}{i}' for s in 'AB' for i in range(1,7)}
settings=p['style']['settings']
assert [k for k in settings['A'] if settings['A'][k]!=settings['B'][k]]==['ratio']
assert settings['A']['ratio']==.01 and settings['B']['ratio']==.001
assert p['spec_sha256']==sha(r/'spec.md')==json.loads((r/'protocol_frozen.json').read_text())['sha256']
assert p['prompts_sha256']==sha(r/'prompts.json')
assert p['style']['sha256']==sha(r/'data/style_hokusai.jpg')
assert p['protocol_utc']<p['finished_utc']
for name,digest in p['src_sha256'].items():
    assert hashlib.sha256((r/'src'/name).read_text().encode()).hexdigest()==digest, name
for i in range(1,7):
    original=pixels(a/f'raw_{i}.png')
    assert original==rows[f'A{i}']['raw_sha256']==rows[f'B{i}']['raw_sha256']
    assert [rows[s+str(i)]['sha256']==pixels(a/f'{s}{i}_final.png') for s in 'AB']==[True,True]
repeat=p['repeat']
assert pixels(a/'repeat_A1_raw.png')==repeat['raw_repeat']
assert pixels(a/'repeat_A1_final.png')==repeat['final_repeat']
assert repeat['raw_equal']==(repeat['raw_repeat']==pixels(a/'raw_1.png'))
assert repeat['final_equal']==(repeat['final_repeat']==pixels(a/'A1_final.png'))
blind=read('blind_key.json')
assert set(blind)==set(map(str,range(1,13))) and set(blind.values())==set(rows)
with Image.open(a/'blind_sheet.png') as sheet:
    for label, item in blind.items():
        i=int(label)-1
        left=i%4*192
        top=i//4*214+22
        with Image.open(a/f'{item}_final.png') as im:
            assert sheet.crop((left,top,left+192,top+192)).tobytes()==im.convert('RGB').tobytes()
fields=['clip_brief_raw','clip_brief_final','clip_theme_raw','clip_theme_final','content_dist','style_dist','ssim','color_dist','edge','seconds']
summary={}
for k in fields:
    A=[rows[f'A{i}'][k] for i in range(1,7)]
    B=[rows[f'B{i}'][k] for i in range(1,7)]
    deltas=[b-a for a,b in zip(A,B)]
    summary[k]=dict(A=mean(A),B=mean(B),delta=mean(deltas),sd_delta=stdev(deltas),min_delta=min(deltas),max_delta=max(deltas),
                    improvement_count=sum(d<0 for d in deltas),deltas=deltas)
choice='B' if summary['style_dist']['delta']<=-.03 and summary['clip_brief_final']['delta']>=-2 else 'A'
out=dict(metrics=summary,technical_candidate=choice,diversity=p['diversity'],repeat=repeat)
(a/'summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
with (a/'metrics.csv').open('w',newline='') as fh:
    writer=csv.DictWriter(fh,fieldnames=['id','theme',*fields,'evaluations','raw_sha256','sha256'],extrasaction='ignore')
    writer.writeheader(); writer.writerows(rows.values())
print('Verified one factor, protocol hashes, 6 common images, 12 finals, blind tiles, repeat and code.')
print('Technical candidate:',choice)

from pathlib import Path
import json
import hashlib
import zipfile

r=Path(__file__).resolve().parents[1]
def zip_at(path,contents):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for file,name in contents:
            z.write(file,name)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None

blind=[
    (r/'artifacts/blind_sheet.png','blind_sheet.png'),
    (r/'artifacts/style_crop.png','style_crop.png'),
    (r/'review/Бланк.md','Бланк.md'),
    (r/'review/ratings_template.csv','ratings_template.csv'),
]
zip_at(r/'ЛР15-16_Слепая_оценка.zip',blind)
project=r/'ЛР15-16_Вариант_3_Материалы.zip'
contents=[]
for p in sorted(r.rglob('*')):
    if not p.is_file():continue
    rel=p.relative_to(r)
    if any(n in rel.parts for n in ('tmp','__pycache__','.DS_Store','reference')) or p.suffix=='.zip' or p.name=='manifest.json':
        continue
    contents.append((p,str(rel)))
license=r/'reference/SD_TURBO_LICENSE.md'
contents.append((license,'reference/SD_TURBO_LICENSE.md'))
manifest={name:hashlib.sha256(p.read_bytes()).hexdigest() for p,name in contents}
(r/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
zip_at(project,contents+[(r/'manifest.json','manifest.json')])
with zipfile.ZipFile(project) as z:
    assert all(hashlib.sha256(z.read(name)).hexdigest()==sha for name,sha in manifest.items())
print('Verified project archive:',len(manifest)+1,'files.')

# -*- coding: utf-8 -*-
from pathlib import Path
import hashlib,json,zipfile
r=Path(__file__).resolve().parents[1]
files=sorted(p for p in r.rglob('*') if p.is_file() and not any(x in p.relative_to(r).parts for x in ['tmp','__pycache__']) and p.suffix!='.zip' and p.name!='manifest.json')
manifest={str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
(r/'reports/manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
with zipfile.ZipFile(r/'ЛР14_Вариант_3_Сдача.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in files+[r/'reports/manifest.json']:z.write(p,str(p.relative_to(r)))
print('Packaged',len(files)+1,'files')

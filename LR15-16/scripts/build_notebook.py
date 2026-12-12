from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
r=Path(__file__).resolve().parents[1]
cells=[]
def add(kind,code):
    c=dict(cell_type=kind,metadata={},source=code.splitlines(True),id=f"part-{len(cells)}")
    if kind=="code":c.update(outputs=[], execution_count=None)
    cells.append(c)
files={p.name:p.read_text() for p in (r/'src').glob('*.py')}
for name in ['spec.md','prompts.json']: files[name]=(r/name).read_text()
add('markdown','# ЛР15–16. Конвейер генерации и стилизации\n\nВариант 3. Серии A и B получают одни и те же шесть исходников. Меняется только отношение α/β. Условия и критерии фиксируются в spec.md.')
add('code','%pip install -q "diffusers==0.32.2" "transformers==4.57.6" accelerate safetensors')
add('code',f'from pathlib import Path\nimport os\nroot=Path("/content/lr1516")\nroot.mkdir(exist_ok=True)\nos.chdir(root)\nfiles={files!r}\nfor name, text in files.items(): Path(name).write_text(text, encoding="utf-8")')
add('markdown','## Контролируемый эксперимент\n\nКод записывает протокол и версии до генерации, создаёт 6 исходников и 12 финалов, выделяет CLIP-метрики, считает хеши повтора и создаёт слепой лист. Стилизация VGG19 выполняется на CPU; при доступной GPU генерация SD Turbo использует float16.')
add('code','%run run_variant3.py')
add('markdown','## Экспорт\n\nКлюч хранится у организатора. Оценщикам передаётся только лист, референс и бланк.')
add('code','from google.colab import files as colab_files\nimport shutil\nassert Path("artifacts/passport.json").exists()\narchive=shutil.make_archive("/content/LR1516_cloud","zip","artifacts")\ncolab_files.download(archive)')
nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(name='python3',language='python',display_name='Python 3'),accelerator='GPU',colab=dict(gpuType='T4')),cells=cells)
(r/'notebooks/LR1516_3.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1))
p=r/'protocol_frozen.json'
if not p.exists():p.write_text(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),sha256=hashlib.sha256((r/'spec.md').read_bytes()).hexdigest()),indent=2))

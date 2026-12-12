"""Build the one-image independent reproduction notebook from the pinned run."""
from pathlib import Path
import json
r=Path(__file__).resolve().parents[1]
a=r/'artifacts'
p=json.loads((a/'passport.json').read_text())
main=(r/'src/run_variant3.py').read_text()
prefix=main[main.index('"""'):main.index('passport = dict(')]
gen=main[main.index('pipe = diffusers'):main.index('passport["sd"]["scheduler"]')]
finish=main[main.index('S.vgg()'):main.index('finals={"A":[]')]
files={q.name:q.read_text() for q in (r/'src').glob('*.py') if q.name in
       {'lab14_lib.py','lab1516_lib.py','lab09_llm.py'}}
files['prompts.json']=(r/'prompts.json').read_text()
expected=dict(raw=p['repeat']['raw_original'],final=p['repeat']['final_original'])
code=f'''{prefix}
expected={expected!r}
assert device=={p["sd"]["device"]!r}, "Use the same runtime device as the original run"
{gen}
raw=L.generate(pipe,prompts[0],L.SEEDS[0])
raw.save(OUT/"independent_A1_raw.png")
del pipe
gc.collect()
if device=="cuda": torch.cuda.empty_cache()
{finish}
final, metrics, history=finish(raw,settings["A"])
final.save(OUT/"independent_A1_final.png")
observed=dict(raw=pixel_hash(raw),final=pixel_hash(final))
receipt=dict(utc=now(),python=platform.python_version(),torch=torch.__version__,
             torchvision=torchvision.__version__,diffusers=diffusers.__version__,
             transformers=transformers.__version__,threads=THREADS,device=device,
             gpu=torch.cuda.get_device_name() if device=="cuda" else None,
             expected=expected,observed=observed,match={{k:observed[k]==expected[k] for k in expected}})
write("independent_repeat.json",receipt)
print(json.dumps(receipt,indent=2))
'''
cells=[]
def add(kind,source):
    c=dict(cell_type=kind,id=f'repeat-{len(cells)}',metadata={},source=source.splitlines(True))
    if kind=='code': c.update(outputs=[],execution_count=None)
    cells.append(c)
add('markdown',f'# Независимое воспроизведение A1\n\nЛР15–16, вариант 3. Выполните в своей сессии Colab. Исходная среда: Python {p["python"]}, torch {p["torch"]}, torchvision {p["torchvision"]}, GPU {p["GPU"]}. Сохраните фактическое совпадение или расхождение. Возвращайте JSON и оба PNG организатору с псевдонимом и датой. Сначала завершите слепую оценку и передайте заполненный бланк.')
add('code','%pip install -q "diffusers==0.32.2" "transformers==4.57.6" accelerate safetensors')
add('code',f'from pathlib import Path\nimport os\np=Path("/content/lr1516_repeat");p.mkdir(exist_ok=True)\nos.chdir(p)\nfor filename, data in {files!r}.items(): Path(filename).write_text(data)')
add('code',code)
add('code','import zipfile\nfrom google.colab import files as colab_files\npath="/content/LR1516_independent_A1.zip"\nwith zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:\n    for name in ("independent_repeat.json","independent_A1_raw.png","independent_A1_final.png"): z.write(OUT/name,name)\ncolab_files.download(path)')
nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(name='python3',language='python',display_name='Python 3'),accelerator='GPU',colab=dict(gpuType='T4')),cells=cells)
(r/'notebooks/LR1516_repeat_A1.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1))

# -*- coding: utf-8 -*-

import json
from pathlib import Path
r=Path(__file__).resolve().parents[1]
cells=[]
def md(s): cells.append(dict(cell_type='markdown',metadata={},source=s.splitlines(True)))
def code(s): cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True)))
md('''# ЛР14. Перенос художественного стиля\nВласюк Данил Витальевич, Т26ИИКТ-МИК11. Вариант 3.\n\nИсследуем слой содержания: relu4_2 → relu2_2, пара «робототехника × Хокусай». Оптимизируются пиксели, веса VGG19 фиксированы. Все метрики измеряются одинаковыми слоями для A и B.\n\nГипотеза до запуска: B лучше сохранит локальные края, SSIM увеличится более чем на 0.03; content_dist на relu4_2 может вырасти более чем на 0.03. Предполагаем изменение style_dist менее 0.03, color_dist менее 0.005. Для времени допускаем 30% (описательная оценка). Повтор A должен дать те же пиксели. Это практические допуски, а не статистические критерии.\n\nВыполнять в Colab CPU, сверху вниз. Подготовка SD-Turbo требует памяти и скачивания весов.''')
code('!pip -q install "diffusers==0.32.2" "transformers<5" accelerate safetensors\n')
sources={p.name:p.read_text() for p in (r/'src').glob('*.py')}
code('from pathlib import Path\nimport os, json\nos.environ["LAB_THREADS"]="3"\nPath("/content/lr14").mkdir(exist_ok=True)\nos.chdir("/content/lr14")\nSOURCES='+repr(sources)+'\nfor name, text in SOURCES.items(): Path(name).write_text(text)\n')
code('''import torch, torchvision, platform, hashlib, time, urllib.request
import lab14_lib as L
from prep14 import BRIEFS
from PIL import Image, ImageDraw
from datetime import datetime, timezone
start=datetime.now(timezone.utc).isoformat()
pre=dict(time_utc=start,variant=3,hypothesis="SSIM +>0.03; content_dist +>0.03; abs(style_dist delta)<0.03; abs(color_dist delta)<0.005",tolerances=dict(content_dist=.03,style_dist=.03,ssim=.03,color_dist=.005),A=L.variant_settings(3)[2],B=L.variant_settings(3)[3])
Path("pre_run.json").write_text(json.dumps(pre,indent=2))
print("PRE-RUN",pre)
# Подготовка только назначенной пары; остальные пары не нужны варианту 3.
url="https://upload.wikimedia.org/wikipedia/commons/0/0a/The_Great_Wave_off_Kanagawa.jpg"
try:
    open("style_hokusai.jpg","wb").write(urllib.request.urlopen(urllib.request.Request(url+"?download=1",headers={"User-Agent":"Mozilla/5.0"})).read())
    Image.open("style_hokusai.jpg").verify()
except Exception:
    url="https://upload.wikimedia.org/wikipedia/commons/a/a5/Tsunami_by_hokusai_19th_century.jpg"
    open("style_hokusai.jpg","wb").write(urllib.request.urlopen(urllib.request.Request(url+"?download=1",headers={"User-Agent":"Mozilla/5.0"})).read())
from diffusers import AutoPipelineForText2Image
pipe=AutoPipelineForText2Image.from_pretrained("stabilityai/sd-turbo",revision="b261bac6fd2cf515557d5d0707481eafa0485ec2",torch_dtype=torch.float32)
pipe(prompt=BRIEFS[0],num_inference_steps=1,guidance_scale=0.,height=512,width=512,generator=torch.Generator("cpu").manual_seed(101)).images[0].save("content_c1.png")
del pipe
import gc; gc.collect()
print("DATA READY",url)
# Разогрев исключает скачивание VGG из измерений A.
L.vgg()
cp,sp,A,B=L.variant_settings(3)
results={}; histories={}
for tag,cfg in [("A",A),("B",B),("A_repeat",A)]:
    results[tag],histories[tag]=L.run(cp,sp,cfg,tag+".png")
    results[tag]["pixel_sha256_full"]=hashlib.sha256(Image.open(tag+".png").convert("RGB").tobytes()).hexdigest()
    print(tag,results[tag],flush=True)
assert results['A']['pixel_sha256_full']==results['A_repeat']['pixel_sha256_full']
# Центральные кропы точно совпадают с входом VGG.
L.save(L.load(cp,192),"content_crop.png"); L.save(L.load(sp,192),"style_crop.png")
sheet=Image.new("RGB",(768,216),"white"); draw=ImageDraw.Draw(sheet)
for i,(label,path) in enumerate([("content","content_crop.png"),("A: relu4_2","A.png"),("B: relu2_2","B.png"),("style","style_crop.png")]):
    sheet.paste(Image.open(path),(i*192,24)); draw.text((i*192+4,4),label,fill="black")
sheet.save("comparison.png")
passport=dict(start_utc=start,end_utc=datetime.now(timezone.utc).isoformat(),platform=platform.platform(),python=platform.python_version(),torch=torch.__version__,torchvision=torchvision.__version__,threads=torch.get_num_threads(),device="cpu",weights="VGG19 IMAGENET1K_V1",style_scale=L.STYLE_SCALE,A=A,B=B,content_prompt=BRIEFS[0],content_seed=101,content_model_revision="b261bac6fd2cf515557d5d0707481eafa0485ec2",style_url=url,input_file_sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in [cp,sp]},source_sha256=hashlib.sha256(Path("lab14_lib.py").read_bytes()).hexdigest())
for name,obj in [("results.json",results),("histories.json",histories),("passport.json",passport)]: Path(name).write_text(json.dumps(obj,indent=2,ensure_ascii=False))
from IPython.display import display
display(sheet)
print("DONE: repeat identical",results)
''')
md('''## Интерпретация\nСравните B−A с допусками из pre_run.json. content_dist всегда измеряется на relu4_2: его рост при обучении по relu2_2 не противоречит сохранению локальных краёв и росту SSIM. Матрицы Грама описывают корреляции каналов без расположения объектов. Низкая style_dist не гарантирует художественное качество. Проверка повтором относится только к зафиксированным версиям и числу потоков.\n\nКартина: Кацусика Хокусай, «Большая волна в Канагаве», около 1830–1832, общественное достояние. Содержание: SD-Turbo, seed 101, бриф робототехнической афиши; условия модели требуют отдельного соблюдения лицензии, см. карточку stabilityai/sd-turbo.\n\n## Экспорт\nСкачайте архив и сам выполненный ноутбук через File → Download → .ipynb.''')
code('''import zipfile
from google.colab import files
with zipfile.ZipFile("/content/LR14_cloud.zip","w",zipfile.ZIP_DEFLATED) as z:
    for p in Path(".").iterdir():
        if p.is_file(): z.write(p,p.name)
files.download("/content/LR14_cloud.zip")
''')
nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(name='python3',display_name='Python 3',language='python')),cells=cells)
(r/'notebooks/LR14_3.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1))

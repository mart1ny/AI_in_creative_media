"""Cloud experiment for rubric variant 3. Run in Colab with a GPU."""
from datetime import datetime, timezone
from pathlib import Path
import gc
import hashlib
import json
import platform
import time

import torch
import torchvision
import diffusers
import transformers
import PIL
import numpy as np
from PIL import Image
import lab14_lib as S
import lab1516_lib as L

ROOT = Path(".")
OUT = ROOT / "artifacts"
OUT.mkdir(exist_ok=True)
THREADS = 3
torch.set_num_threads(THREADS)
torch.backends.cudnn.benchmark = False
torch.backends.cudnn.deterministic = True
torch.backends.cuda.matmul.allow_tf32 = False

def now():
    return datetime.now(timezone.utc).isoformat()

def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2))

def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def pixel_hash(image):
    return hashlib.sha256(image.convert("RGB").tobytes()).hexdigest()

prompts = json.loads((ROOT / "prompts.json").read_text())
client = L.CLIENTS[1]
assert len(prompts) == len(L.SEEDS) == 6
for prompt in prompts:
    assert all(term in prompt.lower() for term in
               ["arm", "deep blue", "amber", "no text", "no logo", "no people"])

style_file = ROOT / "style_hokusai.jpg"
if not style_file.exists():
    import urllib.request
    url = "https://upload.wikimedia.org/wikipedia/commons/0/0a/The_Great_Wave_off_Kanagawa.jpg?download=1"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    style_file.write_bytes(urllib.request.urlopen(request, timeout=60).read())
assert file_hash(style_file) == "44a8486abdf0330a3fe6b586e407506e738fe075fe0b5dfc43961e358fda7206"

settings = {"A": dict(S.BASE, ratio=.01), "B": dict(S.BASE, ratio=.001)}
assert [key for key in settings["A"] if settings["A"][key] != settings["B"][key]] == ["ratio"]
device = "cuda" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if device == "cuda" else torch.float32
passport = dict(
    variant=3, client=1, protocol_utc=now(), spec_sha256=file_hash(ROOT / "spec.md"),
    prompts_sha256=file_hash(ROOT / "prompts.json"), prompts=prompts, themes=client["themes"],
    brief=client["brief"], authorship_prompts="Черновик Codex, редактура и проверки в журнале. Общие для A и B.",
    label="Изображения созданы с применением ИИ.",
    platform=platform.platform(), python=platform.python_version(), torch=torch.__version__,
    torchvision=torchvision.__version__, diffusers=diffusers.__version__,
    transformers=transformers.__version__, pillow=PIL.__version__, numpy=np.__version__,
    cuda=torch.version.cuda, cudnn=torch.backends.cudnn.version(),
    GPU=torch.cuda.get_device_name() if device=="cuda" else None,
    sd=dict(model=L.MODEL_ID,revision=L.REVISION,device=device,dtype=str(dtype),
            seeds=L.SEEDS,noise_device="cpu",size=512,threads=THREADS,steps=1,guidance=0,
            cudnn_deterministic=True, cudnn_benchmark=False, cuda_matmul_tf32=False),
    style=dict(file=style_file.name,sha256=file_hash(style_file),
               source="https://commons.wikimedia.org/wiki/File:The_Great_Wave_off_Kanagawa.jpg",
               vgg="VGG19_Weights.IMAGENET1K_V1", weight_file="vgg19-dcbb9e9d.pth",
               threads=THREADS,device="cpu",normalization="ImageNet",scale=S.STYLE_SCALE,
               optimizer="LBFGS, strong_wolfe, history_size=50, lr=1",settings=settings),
    post=dict(order="after_style",amount=1.0,sigma=1.0,device="cpu",threads=THREADS),
    clip=dict(model=L.CLIP_ID, revision=L.CLIP_REV,device="cpu",threads=THREADS),
    src_sha256={p.name:file_hash(p) for p in ROOT.glob("*.py")},
)
write("pre_run.json", passport)
print("PROTOCOL",passport["protocol_utc"],passport["spec_sha256"],device,flush=True)

pipe = diffusers.AutoPipelineForText2Image.from_pretrained(
    L.MODEL_ID, revision=L.REVISION, torch_dtype=dtype,
    **({"variant": "fp16"} if device=="cuda" else {})).to(device)
pipe.set_progress_bar_config(disable=True)
passport["sd"]["scheduler"]=type(pipe.scheduler).__name__
raw=[]
raw_runs=[]
for index, (prompt, seed) in enumerate(zip(prompts,L.SEEDS),1):
    before=time.perf_counter()
    picture=L.generate(pipe,prompt,seed)
    raw.append(picture)
    picture.save(OUT/f"raw_{index}.png")
    raw_runs.append(dict(id=index,seed=seed,seconds=round(time.perf_counter()-before,3),sha256=pixel_hash(picture)))
    print("RAW",raw_runs[-1],flush=True)

before=time.perf_counter()
repeat_raw=L.generate(pipe,prompts[0],L.SEEDS[0])
repeat_raw.save(OUT/"repeat_A1_raw.png")
repeat=dict(raw_original=pixel_hash(raw[0]),raw_repeat=pixel_hash(repeat_raw),
            gen_seconds=round(time.perf_counter()-before,3))
del pipe
gc.collect()
if device=="cuda": torch.cuda.empty_cache()

S.vgg()
style=S.load(style_file,192)
L.to_pil(style).save(OUT/"style_crop.png")

def finish(picture,cfg):
    before=time.perf_counter()
    content=L.to_tensor(picture,192)
    styled,hist=S.stylize(content,style,cfg)
    final=L.to_pil(L.unsharp(styled,amount=1,sigma=1))
    elapsed=time.perf_counter()-before
    # Evaluate the quantized image that is actually exported.
    evaluated=L.to_tensor(final,192)
    metrics=S.metrics(evaluated,content,style)
    metrics.update(edge=round(L.edge(evaluated),5), seconds=round(elapsed,3),
                   evaluations=len(hist), losses_first=hist[0],losses_last=hist[-1],
                   sha256=pixel_hash(final))
    return final,metrics,hist

finals={"A":[],"B":[]}
rows=[]
histories={}
for i,picture in enumerate(raw,1):
    for series,cfg in settings.items():
        name=f"{series}{i}"
        final,metrics,hist=finish(picture,cfg)
        final.save(OUT/f"{name}_final.png")
        finals[series].append(final)
        rows.append(dict(id=name,theme=client["themes"][i-1],raw_sha256=raw_runs[i-1]["sha256"],**metrics))
        histories[name]=hist
        print("FINAL",name,metrics,flush=True)

repeated, repeat_metrics, histories["repeat_A1"]=finish(repeat_raw,settings["A"])
repeated.save(OUT/"repeat_A1_final.png")
repeat.update(final_original=rows[0]["sha256"],final_repeat=repeat_metrics["sha256"],
              post_seconds=repeat_metrics["seconds"])
repeat["raw_equal"]=repeat["raw_original"]==repeat["raw_repeat"]
repeat["final_equal"]=repeat["final_original"]==repeat["final_repeat"]
write("repeat.json",repeat)
write("histories.json",histories)
print("REPEAT",repeat,flush=True)

# Raw and paired final features share the same CLIP model and evaluation.
for bucket in [raw,finals["A"],finals["B"]]:
    assert len(bucket)==6
text=L.clip_embed(texts=[client["brief"],*client["themes"]])["txt"]
def evaluate(images):
    vectors=L.clip_embed(images=images)["img"]
    sim=(vectors@text.T)*100
    div=(1-vectors@vectors.T)[~torch.eye(6,dtype=torch.bool)].mean()
    return sim, float(div)
raw_sim,raw_div=evaluate(raw)
for series,images in finals.items():
    scores,div=evaluate(images)
    for i,row in enumerate(x for x in rows if x["id"].startswith(series)):
        row.update(clip_brief_raw=float(raw_sim[i,0]),clip_brief_final=float(scores[i,0]),
                   clip_theme_raw=float(raw_sim[i,i+1]),clip_theme_final=float(scores[i,i+1]))
    L.sheet(raw+images,[f"{series}{i} raw" for i in range(1,7)]+
            [f"{series}{i} final" for i in range(1,7)],OUT/f"sheet_{series}.png")
    passport.setdefault("diversity",{})[series]=dict(raw=raw_div,final=div)
blind_seed=int.from_bytes(__import__("secrets").token_bytes(8),"big")
ids=[f"{label}{i}" for label in ["A","B"] for i in range(1,7)]
key=L.blind_sheet(finals["A"]+finals["B"],OUT/"blind_sheet.png",seed=blind_seed)
write("blind_key.json",{n:ids[index] for n,index in key.items()})
passport.update(raw_runs=raw_runs, repeat=repeat, blind_seed=blind_seed,
                final_hashes={row["id"]:row["sha256"] for row in rows},finished_utc=now())
write("metrics.json",rows)
write("passport.json",passport)
print("DONE",flush=True)

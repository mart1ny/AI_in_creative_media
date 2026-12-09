"""Run variant 3 and the sample-size experiment in Engee."""
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = os.environ.get("LAB_THREADS", "4")
os.environ["MKL_NUM_THREADS"] = os.environ.get("LAB_THREADS", "4")
import numpy as np
import torch
from PIL import Image
import lab13_lib as lab

# The supplied GAN trainer uses CPU tensors. Inception can use CUDA independently.
lab.G.DEVICE = "cpu"
lab.L.DEVICE = "cpu"
feature_device = "cuda" if torch.cuda.is_available() else "cpu"
original_features = lab.features

def extract_features(images, resize, batch):
    lab.inception().to(feature_device)
    return original_features(images.to(feature_device), resize, batch)


root = Path(__file__).resolve().parents[1]
os.chdir(root)
art = Path("artifacts")
art.mkdir(exist_ok=True)
kind, cfg_a, cfg_b = lab.variant_settings(3)
seeds = list(lab.SEEDS)

def save(name, value):
    (art / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))

passport = {
    "started": datetime.now(timezone.utc).isoformat(),
    "python": sys.version, "platform": platform.platform(),
    "torch": torch.__version__, "numpy": np.__version__,
    "pytorch_fid": importlib.metadata.version("pytorch-fid"),
    "torchvision": importlib.metadata.version("torchvision"),
    "threads": torch.get_num_threads(), "training_device": "cpu", "feature_device": feature_device,
    "checkpoint": 3000, "training_seed": 101, "subsample_seeds": seeds,
    "A": cfg_a, "B": cfg_b, "pool_size_both_modes": 2048,
    "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("src").glob("*.py")},
}
save("passport.json", passport)
print("ENV", passport["torch"], passport["pytorch_fid"], flush=True)
lab.inception()
print("INCEPTION READY", flush=True)

pool_path = Path("gen13_disc.npz")
if not pool_path.exists():
    print("TRAINING BASE", flush=True)
    train = lab.L.dataset(kind)[0]
    cfg = dict(lab.G.BASE, steps=lab.STEPS)
    generator, _ = lab.G.train_gan(train, cfg, 101)
    pool = (lab.G.sample(generator, lab.POOL, 3500).clamp(0, 1) * 255).round().byte().numpy()
    np.savez_compressed(pool_path, base_3000=pool)
    print("BASE READY", flush=True)

with np.load(pool_path) as data:
    pool = data["base_3000"]
real = lab.L.dataset(kind)[0][:lab.POOL]
fake = torch.from_numpy(pool).float() / 255
feature_pools = {}
for resize in ("bilinear", "nearest"):
    for name, images in (("real_train", real), ("base_3000", fake)):
        key = f"{name}_{resize}"
        chunks = []
        for offset in range(0, len(images), 256):
            part = Path("cache") / f"{key}_{offset}.npy"
            part.parent.mkdir(exist_ok=True)
            if not part.exists():
                features = extract_features(images[offset:offset+256], resize, batch=32)
                with part.with_suffix(".tmp").open("wb") as file:
                    np.save(file, features.astype(np.float32))
                part.with_suffix(".tmp").replace(part)
            chunks.append(np.load(part))
            print("FEATURES", key, min(offset+256, len(images)), flush=True)
        feature_pools[key] = np.concatenate(chunks)
np.savez(lab.feat_path(kind), **feature_pools)
lab._FEATS[kind] = feature_pools

control = {}
for size in (500, 2000):
    rng = np.random.default_rng(2026 + size)
    control[str(size)] = lab.frechet(rng.standard_normal((size, 2048)), rng.standard_normal((size, 2048)))
    print("GAUSSIAN", size, control[str(size)], flush=True)
save("gaussian_control.json", control)

series = {"A": [], "B": []}
for seed in seeds:
    for label, config in (("A", cfg_a), ("B", cfg_b)):
        data = lab.measure(kind, config, seed)
        series[label].append(dict(seed=seed, **data))
        print("MEASURE", label, seed, data, flush=True)
save("per_seed.json", series)
a, b = [{metric: [r[metric] for r in series[label]] for metric in lab.METRICS} for label in ("A", "B")]
save("summary.json", {"variant": 3, "rows": lab.G.summarize(a, b)})

curve = []
for size in (125, 250, 500, 1000, 2000):
    values = []
    for seed, row in zip(seeds, series["A"]):
        if size == 1000:
            values.append(row["fid"])
            continue
        rng = np.random.default_rng(seed)
        r, g = (feature_pools[key] for key in ("real_train_bilinear", "base_3000_bilinear"))
        values.append(lab.frechet(r[rng.choice(len(r), size, replace=False)].astype(np.float64),
                                  g[rng.choice(len(g), size, replace=False)].astype(np.float64)))
    curve.append(dict(n=size, values=values, mean=float(np.mean(values)), sd=float(np.std(values, ddof=1))))
    print("CURVE", size, curve[-1], flush=True)
save("curve.json", curve)

indices = np.random.default_rng(101)
indices.choice(len(real), 1000, replace=False)
indices = indices.choice(len(fake), 1000, replace=False)[:32]
for resize in ("bilinear", "nearest"):
    options = dict(align_corners=False) if resize == "bilinear" else {}
    images = torch.nn.functional.interpolate(fake[indices], size=(299, 299), mode=resize, **options)
    tiles = (images.permute(0, 2, 3, 1).numpy() * 255).round().astype(np.uint8)
    tiles = [np.asarray(Image.fromarray(x).resize((96, 96), Image.Resampling.BOX)) for x in tiles]
    sheet = np.concatenate([np.concatenate(tiles[i:i+8], axis=1) for i in range(0, 32, 8)])
    Image.fromarray(sheet).save(art / f"samples_{resize}.png")
print("COMPLETE", flush=True)

from datetime import datetime
import hashlib
import json
from pathlib import Path

import nbformat
from PIL import Image

root = Path(__file__).resolve().parents[1]
art = root / "artifacts"
passport = json.loads((art/"passport.json").read_text())
assert passport["pool_size_both_modes"] == 2048
assert passport["training_seed"] == 101 and passport["checkpoint"] == 3000
assert passport["subsample_seeds"] == list(range(101, 106))
assert passport["pytorch_fid"] == "0.3.0"
assert set(k for k in passport["A"] if passport["A"][k] != passport["B"][k]) == {"resize"}
assert datetime.fromisoformat((root/"journal.md").read_text().splitlines()[2]) < datetime.fromisoformat(passport["started"])
for name, digest in passport["source_sha256"].items():
    assert hashlib.sha256((root/"src"/name).read_bytes()).hexdigest() == digest, name
for mode in ["bilinear", "nearest"]:
    with Image.open(art/f"samples_{mode}.png") as image:
        assert image.size == (768, 384)
        image.verify()
log = (root/"run.log").read_text()
assert log.strip().endswith("COMPLETE")
assert sum(line.startswith("FEATURES ") for line in log.splitlines()) == 32
notebook = nbformat.read(root/"notebooks/LR13_3.ipynb", as_version=4)
nbformat.validate(notebook)
assert not any(o.output_type == "error" for cell in notebook.cells if cell.cell_type == "code" for o in cell.outputs)
assert any("COMPLETE" in o.get("text", "") for cell in notebook.cells if cell.cell_type == "code" for o in cell.outputs)
print("PASS: fixed A/B configuration, protocol precedes run, source hashes, complete cloud log, samples and notebook outputs.")

# -*- coding: utf-8 -*-
from pathlib import Path
import hashlib
import json
import zipfile

root = Path(__file__).resolve().parents[1]
manifest_path = root / "reports" / "manifest.json"
archive = root / "ЛР13_Вариант_3_Сдача.zip"
paths = [
    path for path in sorted(root.rglob("*"))
    if path.is_file() and path not in (manifest_path, archive)
    and path.name != ".DS_Store"
    and not {"tmp", "cache", "__pycache__", ".ipynb_checkpoints"}.intersection(path.relative_to(root).parts)
]
manifest = {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
    for path in paths + [manifest_path]:
        bundle.write(path, "LR13/" + path.relative_to(root).as_posix())
with zipfile.ZipFile(archive) as bundle:
    assert bundle.testzip() is None
    for name, digest in manifest.items():
        assert hashlib.sha256(bundle.read("LR13/" + name)).hexdigest() == digest
print(f"Verified {len(manifest)} files in {archive.name}")

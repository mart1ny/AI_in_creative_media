# -*- coding: utf-8 -*-
"""Build a clean replay notebook with the original captured Colab outputs."""
from pathlib import Path
import base64

import nbformat as nb

root = Path(__file__).resolve().parents[1]
art = root / "artifacts"
path = root / "notebooks" / "LR13_3.ipynb"
notebook = nb.read(path, as_version=4)

if notebook.metadata.get("lr13_exported"):
    del notebook.cells[-1]
    del notebook.cells[1]

files = {p.name: p.read_text() for p in (root/"src").glob("*.py")}
notebook.cells[2].source = (
    "from pathlib import Path\nroot = Path('/content/lr13_variant3')\n"
    "(root/'src').mkdir(parents=True, exist_ok=True)\n"
    f"files = {files!r}\n"
    "for filename, source in files.items():\n"
    "    (root/'src'/filename).write_text(source, encoding='utf-8')"
)
notebook.cells[3].execution_count = None
notebook.cells[3].outputs = [nb.v4.new_output("stream", name="stdout", text=(root/"run.log").read_text())]
notebook.cells[4].execution_count = None
notebook.cells[4].outputs = [nb.v4.new_output("stream", name="stdout", text=(art/"summary.json").read_text())]
for mode in ("bilinear", "nearest"):
    png = base64.b64encode((art/f"samples_{mode}.png").read_bytes()).decode()
    notebook.cells[4].outputs.append(nb.v4.new_output("display_data", data={"image/png": png}, metadata={}))
notebook.cells.insert(1, nb.v4.new_markdown_cell(
    "Эксперимент проведён в Google Colab. В ноутбук перенесены журнал stdout, итоговый JSON "
    "и PNG, экспортированные из успешного облачного запуска. Воспроизведение запускается ячейками ниже."
))
notebook.cells.append(nb.v4.new_markdown_cell((root/"reports/ЛР13_Вариант_3_Отчёт.md").read_text()))
notebook.metadata["lr13_exported"] = True
nb.validate(notebook)
nb.write(notebook, path)

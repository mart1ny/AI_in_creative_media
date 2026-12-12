# -*- coding: utf-8 -*-
"""Build a new order and a reviewer packet without the answer key."""
import json
from pathlib import Path
import random
import secrets
import zipfile
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
artifacts = root / 'artifacts'
review = root / 'review'
metadata = artifacts / 'blind_round2_key.json'
images = sorted(f'{s}{i}' for s in 'AB' for i in range(1, 7))
if metadata.exists():
    order = json.loads(metadata.read_text())['order']
else:
    seed = secrets.randbits(64)
    order = images[:]
    random.Random(seed).shuffle(order)
    metadata.write_text(json.dumps({'seed': seed, 'order': order}, indent=2))
assert sorted(order) == images
sheet = Image.new('RGB', (768, 642), 'white')
draw = ImageDraw.Draw(sheet)
for i, name in enumerate(order):
    x, y = (i % 4) * 192, (i // 4) * 214
    with Image.open(artifacts / f'{name}_final.png') as image:
        sheet.paste(image.convert('RGB'), (x, y + 22))
    draw.text((x + 4, y + 4), str(i + 1), fill='black')
sheet_path = review / 'blind_sheet_round2.png'
sheet.save(sheet_path)
form = review / 'Бланк_Раунд_2.md'
examples = '''
## Якоря для повторного раунда

Ориентиры описывают условные примеры вне набора. Применяйте те же веса и правила приёмки.

- **К1:** 3 — сюжет угадывается, но силуэт руки или гамма выражены частично. 4 — тема и рука читаются, оба цвета различимы, небольшая деталь требует исправления. 5 — рука сразу отделяется от фона, тема и палитра ясны.
- **К2:** 3 — локальная волнистая фактура есть, но влияние референса частичное. 4 — несколько видимых признаков референса, например волнистые линии и фактура воды. 5 — узнаваемые контуры и фактура согласованы по всему изображению.
- **К3:** 3 — предмет можно распознать, но фон перегружен или артефакт мешает. 4 — предмет читается с первого взгляда, небольшие дефекты не отвлекают. 5 — чёткий центр композиции, формы и фон без заметных помех.
- **Допуски:** оценщик ставит «да» для руки, если видит отдельный механический манипулятор и может отделить его от корпуса или фона. Для палитры видны оба цвета, оттенок металла сам по себе не считается янтарным. «Без текста, логотипа и людей» означает, что ни одного из запрещённых элементов оценщик не обнаружил.
- Оценивайте каждый номер отдельно. Сохраните честные отказы, даже если отказов много. Не сверяйте баллы и комментарии с другим оценщиком. Заполняйте оригинальный текст комментариев самостоятельно.
'''
original = (review / 'Бланк.md').read_text().replace('Раунд: 1', 'Раунд: 2')
form.write_text(original.replace('| № |', examples + '\n| № |', 1))
import reviewer_form

with zipfile.ZipFile(root / 'ЛР15-16_Слепая_оценка_Раунд_2.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(reviewer_form.output, reviewer_form.output.name)
    z.write(sheet_path, 'blind_sheet_round2.png')
    z.write(form, form.name)
    z.write(artifacts / 'style_crop.png', 'style_crop.png')
    z.write(review / 'ratings_template.csv', 'ratings_template.csv')

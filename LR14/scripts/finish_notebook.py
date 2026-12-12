# -*- coding: utf-8 -*-
from pathlib import Path
import json,ast
r=Path(__file__).resolve().parents[1];p=r/'notebooks/LR14_3.ipynb';nb=json.loads(p.read_text())
for c in nb['cells']:
 s=''.join(c['source'])
 if c['cell_type']=='code' and s.strip().startswith('exec('):
  c['source']=ast.literal_eval(ast.parse(s).body[0].value.args[0]).splitlines(True)
 if c['cell_type']=='markdown' and s.startswith('## Интерпретация'):
  c['source']=['## Полученные результаты и интерпретация\n\nSSIM: 0.8065 → 0.9423 (+0.1358), content_dist: 0.3632 → 0.6684 (+0.3052). Изменения выше допуска 0.03. style_dist: 0.4961 → 0.4780 (−0.0181), color_dist: 0.0086 → 0.0087 (+0.0001): ниже соответствующих допусков. Время 44.3 → 45.3 с; повтор A совпал по полному SHA-256 пикселей.\n\nВ B лучше сохранены контуры и заливки механической руки. В A сильнее волнистая текстура на руке и фоне. content_dist всегда измеряется на relu4_2: его рост при оптимизации по relu2_2 совместим с повышением SSIM. Для читаемой технической афиши этой пары предпочтителен B. Одна пара, 192 px и 40 итераций ограничивают обобщение.\n\nКартина получена из https://commons.wikimedia.org/wiki/File:The_Great_Wave_off_Kanagawa.jpg : современная перегравированная копия по Хокусаю (авторы копии неизвестны), указанная Commons как репродукция произведения в общественном достоянии. Это другая цифровая копия, чем в prep14.py; URL и SHA-256 сохранены. Содержание сгенерировано заново по брифу и seed 101. Лицензия модели: https://huggingface.co/stabilityai/sd-turbo/blob/b261bac6fd2cf515557d5d0707481eafa0485ec2/LICENSE.md .\n\nОблачный прогон: https://colab.research.google.com/drive/18anv-WLZmkV0Vz3Th-3IMvfGcLgeV275 . Текст заключения добавлен после экспорта; код и выводы вычислений сохранены. Представление exec в основной ячейке раскрыто для чтения без изменения исполняемого кода.\n\n## Экспорт\nПоследняя ячейка сохраняет архив исходных результатов.']
p.write_text(json.dumps(nb,ensure_ascii=False,indent=1))

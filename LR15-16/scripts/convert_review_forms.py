# -*- coding: utf-8 -*-
"""Transfer directly comparable observations to the frozen review template."""
import csv
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
review = root / 'review'
output = review / 'converted'
output.mkdir(exist_ok=True)
template = (review / 'Бланк.md').read_text(encoding='utf-8')
header, _ = re.split(r'^\|\s*1\s*\|', template, maxsplit=1, flags=re.MULTILINE)
with (review / 'ratings_template.csv').open(encoding='utf-8', newline='') as stream:
    fields = next(csv.reader(stream))
for tour in (1, 2):
    for evaluator in (1, 2):
        stem = f'ratings_{evaluator}_round{tour}'
        with (review / 'supplement' / f'{stem}.csv').open(encoding='utf-8-sig', newline='') as stream:
            source = list(csv.DictReader(stream))
        if [int(record['id']) for record in source] != list(range(1, 13)):
            raise ValueError(f'Unexpected image IDs in {stem}')
        converted = []
        for record in source:
            forbidden = int(record['forbidden'])
            if forbidden not in (0, 1):
                raise ValueError(f'Invalid forbidden flag in {stem}')
            comment = (
                f"Исходные баллы: силуэт и тема {record['k1']}, "
                f"гамма {record['k2']}, чистота {record['k3']}, "
                f"стиль {record['k4']}."
            )
            if record['note'].strip():
                comment += ' ' + record['note'].strip()
            converted.append({
                'id': record['id'],
                'k1': '',
                'k2': record['k4'],
                'k3': '',
                'arm': '',
                'palette': '',
                'clean': str(1 - forbidden),
                'comment': comment,
            })
        with (output / f'{stem}.csv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(converted)
        origin = f'Перенос из `review/supplement/{stem}.csv`. Номера исходного листа сохранены. Пустые ячейки требуют отдельных ответов по шкале исходного протокола.\n\n'
        heading = header.replace('Раунд: 1', f'Раунд: {tour}')
        heading = heading.replace('Псевдоним оценщика: ____________', f'Оценщик по исходным файлам: {evaluator}')
        heading = heading.replace('Заказчик —', origin + 'Заказчик —')
        lines = [
            '| ' + ' | '.join(row[field].replace('|', '\\|') for field in fields) + ' |'
            for row in converted
        ]
        form_path = output / f'Бланк_{evaluator}_тур_{tour}.md'
        form_path.write_text(heading + '\n'.join(lines) + '\n', encoding='utf-8')

# -*- coding: utf-8 -*-
"""Transcribe the supplied Markdown forms, preserving their original values."""
import csv
import hashlib
import json
from pathlib import Path
import re
from score_blind import read_form, agreement

root = Path(__file__).resolve().parents[1]
fields = ['id', 'k1', 'k2', 'k3', 'arm', 'palette', 'clean', 'comment']
forms = []
metadata = []
for number in (1, 2):
    original = root / 'review' / f'Бланк_Оценщик_{number}.md'
    csv_path = root / 'review' / f'round1_rater{number}.csv'
    source = original.read_text()
    if not re.search(r'^Раунд: 1\s*$', source, flags=re.MULTILINE):
        raise ValueError(f'Unexpected round in {original.name}')
    records = []
    for line in source.splitlines():
        if re.match(r'^\|\s*\d+\s*\|', line):
            record = [column.strip() for column in line.strip('|').split('|')]
            if len(record) != len(fields):
                raise ValueError(f'Invalid columns in {original.name}: {line}')
            records.append(record)
    with csv_path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(fields)
        writer.writerows(records)
    forms.append(read_form(csv_path))
    metadata.append({'file': original.name, 'sha256': hashlib.sha256(original.read_bytes()).hexdigest()})

left, right = forms
result = agreement([left[n]['accept'] for n in range(1, 13)],
                   [right[n]['accept'] for n in range(1, 13)])
result['round'] = 1
result['source_forms'] = metadata
result['identical_comments'] = sum(left[n]['comment'] == right[n]['comment'] for n in left)
result['blind_scores'] = {n: [left[n], right[n]] for n in range(1, 13)}
result['observations'] = {
    criterion: sum(not left[n]['gates'][i] and not right[n]['gates'][i] for n in left)
    for i, criterion in enumerate(['arm_missing_both', 'palette_missing_both', 'clean_failed_both'])
}
assert result['repeat_required'], 'Complete aggregation via score_blind.py after the repeat rule is reviewed'
(root / 'artifacts' / 'human_scores.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
print({k:v for k,v in result.items() if k != 'blind_scores'})

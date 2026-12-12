# -*- coding: utf-8 -*-
"""Verify the paired four-criterion forms and analyze them separately."""
import csv
import hashlib
import json
from pathlib import Path
import re
from statistics import mean

from score_blind import agreement

root = Path(__file__).resolve().parents[1]
folder = root / 'review' / 'supplement'
keys = ['id', 'k1', 'k2', 'k3', 'k4', 'forbidden', 'note']

def load(number, tour):
    csv_file = folder / f'ratings_{number}_round{tour}.csv'
    md_file = folder / f'бланк_оценки_{number}_тур{tour}.md'
    with csv_file.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != keys:
            raise ValueError(f'Unexpected schema in {csv_file.name}')
        csv_values = [[row[key].strip() for key in keys] for row in reader]
    md_values = [
        [cell.strip() for cell in line.strip().strip('|').split('|')]
        for line in md_file.read_text().splitlines()
        if re.match(r'^\s*\|\s*\d+\s*\|', line)
    ]
    if csv_values != md_values:
        raise ValueError(f'MD and CSV disagree for rater {number}, round {tour}')
    scores = [list(map(int, row[:6])) for row in csv_values]
    if [row[0] for row in scores] != list(range(1,13)):
        raise ValueError('Expected exactly one row for each of the 12 images')
    if any(not all(1 <= x <= 5 for x in row[1:5]) or row[5] not in (0,1) for row in scores):
        raise ValueError('Score or forbidden flag outside scale')
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (csv_file,md_file)}
    return scores, hashes

rounds = {}
for tour in (1,2):
    first, first_hashes = load(1,tour)
    second, second_hashes = load(2,tour)
    def accept(row):
        return min(row[1:5]) >= 4 and row[5] == 0
    rounds[str(tour)] = {
        'files_sha256': {**first_hashes, **second_hashes},
        'ratings': {'1':first, '2':second},
        'means': {str(i): [mean(row[k] for row in scores) for k in range(1,5)] for i,scores in ((1,first),(2,second))},
        'exploratory_acceptance': agreement([accept(row) for row in first], [accept(row) for row in second]),
        'by_criterion': {f'k{k}': agreement([row[k]>=4 for row in first], [row[k]>=4 for row in second]) for k in range(1,5)},
    }
payload = {
    'status': 'supplementary_protocol_deviation',
    'sheet_key_verified': False,
    'acceptance_rule': 'Exploratory: all four criterion scores >= 4 and forbidden=0',
    'rounds': rounds,
}
(root / 'artifacts' / 'supplementary_scores.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2))
for tour, data in rounds.items():
    print(tour, data['exploratory_acceptance'],[(k,v['kappa']) for k,v in data['by_criterion'].items()])

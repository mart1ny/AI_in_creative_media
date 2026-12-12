"""Aggregate two human rating CSV files, supplied after the blind round."""
import argparse
import csv
import hashlib
from collections import Counter
import json
from pathlib import Path
from statistics import mean

def read_form(path):
    rows = {}
    with open(path, newline='', encoding='utf-8-sig') as source:
        for record in csv.DictReader(source):
            index = int(record['id'])
            if index in rows:
                raise ValueError(f"{path}: duplicate number {index}")
            scores = []
            gates = []
            for fields, values in ((('k1', 'k2', 'k3'), scores),
                                   (('arm', 'palette', 'clean'), gates)):
                for field in fields:
                    try:
                        values.append(int(record[field]))
                    except (KeyError, TypeError, ValueError) as error:
                        raise ValueError(f"{path}: image {index}, field {field} requires an integer") from error
            if any(not 1 <= s <= 5 for s in scores) or any(g not in (0,1) for g in gates):
                raise ValueError(f"{path}: invalid scores at {index}")
            score_tenths = 5*scores[0]+2*scores[1]+3*scores[2]
            rows[index] = dict(scores=scores,gates=gates,weighted=score_tenths/10,
                               accept=score_tenths>=40 and scores[0]>=4 and scores[2]>=4 and all(gates),
                               comment=record.get('comment',''))
    if set(rows) != set(range(1,13)):
        raise ValueError(f"{path}: expected numbers 1 through 12")
    return rows

def agreement(first,second):
    n=len(first)
    counts=Counter(zip(first,second))
    po=(counts[True,True]+counts[False,False])/n
    p=sum(first)/n
    q=sum(second)/n
    pe=p*q+(1-p)*(1-q)
    kappa=(po-pe)/(1-pe) if pe<1 else None
    return dict(n=n,table=dict(both_accept=counts[True,True],only_1=counts[True,False],
                              only_2=counts[False,True],both_reject=counts[False,False]),
                po=po,pe=pe,kappa=kappa,repeat_required=kappa is None or kappa<.4)

def submission_metadata(path, sheet_hash):
    """Match the two exports to the distributed blind form."""
    with path.open(newline='', encoding='utf-8-sig') as source:
        records = list(csv.DictReader(source))
    keys = ('round', 'sheet_sha256', 'reviewer', 'completed_utc', 'independent')
    items = {tuple(row.get(key, '') for key in keys) for row in records}
    if len(items) != 1:
        raise ValueError(f"{path}: inconsistent form metadata")
    metadata = dict(zip(keys, items.pop()))
    if (metadata['round'] != '2' or metadata['sheet_sha256'] != sheet_hash
            or metadata['independent'] != 'yes'
            or not metadata['reviewer'].strip() or not metadata['completed_utc'].strip()):
        raise ValueError(f"{path}: wrong blind sheet or missing independent assessment confirmation")
    metadata['source_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    return metadata


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('rater1',type=Path);cli.add_argument('rater2',type=Path)
    cli.add_argument('--key',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    cli.add_argument('--sheet',type=Path,help='Verify both exports against the distributed round 2 sheet')
    args=cli.parse_args()
    first,second=read_form(args.rater1),read_form(args.rater2)
    result=agreement([r['accept'] for r in first.values()],[second[i]['accept'] for i in first])
    result['blind_scores']={i:[first[i],second[i]] for i in first}
    if args.sheet:
        sheet_hash=hashlib.sha256(args.sheet.read_bytes()).hexdigest()
        submissions=[submission_metadata(path,sheet_hash) for path in (args.rater1,args.rater2)]
        if len({x['reviewer'].strip().casefold() for x in submissions})!=2:
            cli.error('The two exports must identify different reviewers')
        result.update(round=2, sheet_sha256=sheet_hash, submissions=submissions,
                      identical_comments=sum(bool(first[i]['comment']) and first[i]['comment']==second[i]['comment'] for i in first),
                      observations={criterion:sum(not first[i]['gates'][j] and not second[i]['gates'][j] for i in first)
                                    for j,criterion in enumerate(('arm_missing_both','palette_missing_both','clean_failed_both'))})
    if not result['repeat_required']:
        key=json.loads(args.key.read_text())
        if 'order' in key:
            key={str(i):name for i,name in enumerate(key['order'],1)}
        if set(key)!={str(i) for i in first} or set(key.values())!={f"{s}{i}" for s in "AB" for i in range(1,7)}:
            raise ValueError("Invalid blind key")
        result['series']={}
        for s in 'AB':
            ids=[int(i) for i,name in key.items() if name.startswith(s)]
            all_rows=[rater[i] for i in ids for rater in (first,second)]
            result['series'][s]=dict(
                means=[mean(row['scores'][j] for row in all_rows) for j in range(3)],
                accepted_both=sum(first[i]['accept'] and second[i]['accept'] for i in ids),
                all_gates_all_six=all(all(row['gates']) for row in all_rows))
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))

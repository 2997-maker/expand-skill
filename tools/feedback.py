"""Opt-in, local-only feedback. No prompts or answers are collected."""
from pathlib import Path
import argparse, json, datetime, collections, re
from catalog import ROOT,catalog

def append(path,task,question,outcome,effect,condition):
    base,variants=catalog()
    if question not in base and question not in variants:
        raise ValueError("unknown question")
    if not re.fullmatch(r"[\w-]{1,40}",task): raise ValueError("use a short anonymous alias")
    if outcome not in ['adopt','defer','reject']: raise ValueError("invalid outcome")
    if not all(0<len(s.strip())<=180 and '\n' not in s for s in [effect,condition]):
        raise ValueError("Use short single-line notes (1-180 characters)")
    path.parent.mkdir(parents=True,exist_ok=True)
    entry=dict(date=datetime.date.today().isoformat(),task=task,id=question,base=variants[question][1] if question in variants else question,outcome=outcome,effect=effect,condition=condition)
    with path.open('a',encoding='utf-8') as f: f.write(json.dumps(entry,ensure_ascii=False)+'\n')

def stats(path):
    counts=collections.defaultdict(collections.Counter)
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            row=json.loads(line)
            for key in {row['id'],row['base']}:
                counts[key][row['outcome']]+=1
    return dict(counts)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument('--file',type=Path,default=ROOT/'feedback/observations.jsonl')
    sp=p.add_subparsers(dest='op',required=True)
    sp.add_parser('stats')
    a=sp.add_parser('add')
    for name in ['task','question','outcome','effect','condition']: a.add_argument(name)
    args=vars(p.parse_args())
    path=args.pop('file')
    if args.pop("op")=='add': append(path,**args)
    print(json.dumps(stats(path),ensure_ascii=False,indent=2))

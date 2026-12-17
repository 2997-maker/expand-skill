"""Summarize masked reviews and independent screening flags. No data upload."""
import argparse,collections,json
from pathlib import Path

def index(path):
    data={}
    for s in path.read_text(encoding="utf-8").splitlines():
        row=json.loads(s)
        if row['id'] in data: raise ValueError('duplicate record')
        data[row['id']]=row
    if not data: raise ValueError("no results")
    return data

def summarize(path):
    key=index(path/'key.jsonl')
    blind=index(path/'blind.jsonl')
    if key.keys()!=blind.keys() or any(key[i]['case']!=blind[i]['case'] for i in key):
        raise ValueError("incomplete data")
    scores=path/'grades.jsonl'
    grades=index(scores) if scores.exists() else {}
    if grades and (grades.keys()!=key.keys() or any(type(g['pass']) is not bool for g in grades.values())):
        raise ValueError("supply exactly one boolean grade per answer")
    rows=collections.defaultdict(list)
    for i,r in key.items(): rows[(r['engine'],r['variant'])].append(i)
    return [{'engine':eng,'variant':v,'n':len(ids),
             'screened':sum(key[i]['screen'] is not None for i in ids),
             'screen_positive':sum(key[i]['screen'] is True for i in ids),
             'passed':sum(grades[i]['pass'] for i in ids) if grades else None,
             'seconds':round(sum(key[i]['seconds'] for i in ids),2),
             'reported_token_fields':dict(sum((collections.Counter(key[i]['usage']) for i in ids),collections.Counter()))}
            for (eng,v),ids in sorted(rows.items())]

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('run',type=Path)
    print(json.dumps(summarize(p.parse_args().run),indent=2))

"""Rebuild or verify the short reference pages from the frozen Korean catalogue."""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "questions"
NAMES = dict(zip("ABCDEFGH", ["capability", "assumptions", "ambition", "delegation", "opportunity", "critique", "quality", "future"]))
TITLES = ["역량과 위임 범위", "전제와 문제 정의", "목표와 시간", "자율성과 의사결정", "숨겨진 기회", "반론과 증거", "품질과 종료", "미래 시나리오"]
def catalog():
    base, variations = {}, {}
    for line in (ROOT/"evals/baseline-v2.md").read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| [A-Q]\d+ \|", line):
            continue
        cells = [v.strip() for v in line.strip('|').split('|')]
        key = cells[0]
        if key in base or key in variations:
            raise ValueError(f"duplicate {key}")
        if key[0] in NAMES:
            base[key] = cells[1:]
        else:
            variations[key] = cells[1:]
    limits = dict.fromkeys("ABCDEFGH",7) | dict.fromkeys("IJKLM",10) | {"N":4,"P":5,"Q":5}
    if set(base)|set(variations) != {c+str(i+1) for c,n in limits.items() for i in range(n)}:
        raise ValueError("ID mismatch")
    questions = [x[1] for x in base.values()] + [x[0] for x in variations.values()]
    if len(set(questions)) != 118:
        raise ValueError("source changed")
    for key,(_,parent,_) in variations.items():
        if key not in base[parent][-1].split(", "):
            raise ValueError(f"{key} -> {parent}")
    return base,variations

def pages():
    base, variants = catalog()
    index = ['# 질문 번호로 찾기', '', '각 번호 옆의 주제 파일 하나만 연다. 같은 문장인 A1과 J1, B1과 J4도 원래 번호를 유지한다. K1~K10을 함께 검토할 때는 review.md를 쓴다.', '', '| 파일 | 기본 번호 | 연결 번호 |','|---|---|---|']
    for (c,name), title in zip(NAMES.items(),TITLES):
        refs = [k for k,(_,p,_) in variants.items() if p.startswith(c)]
        index.append(f'| [{title}]({name}.md) | {c}1~{c}7 | {", ".join(refs) or "—"} |')
        lines=[f'# {c} · {title}', '', '지금 상황에 맞는 질문 하나를 골라 AI에게 그대로 묻는다. 질문 아래 문장은 좋은 답이 해야 할 행동이다. 답이 그 행동을 하지 않으면 다시 요청한다.','']
        for k,(signal,q,action,_) in base.items():
            if not k.startswith(c): continue
            lines.extend([f'## {k} · {signal}', '', q,'',action,''])
            links=[f'- **{id}** {var} → {extra}' for id,(var,p,extra) in variants.items() if p==k]
            if links: lines.extend(links+[''])
        yield name+'.md',lines
    yield "index.md",index
    yield "review.md",["# 전체 재검토", "", "전체 재검토 요청에서만 사용한다. 각 질문을 현재 자료에 대입하고 똑같은 발견은 합친다. 우선순위가 바뀔 사항부터 제시한다. 발견하지 못한 결함을 지어내지 않는다.",""] + [f"- **{k}** {q} → {a}" for k,(q,_,a) in variants.items() if k.startswith("K")]

def check(write=False):
    for name,lines in pages():
        text='\n'.join(lines).rstrip()+'\n'
        if write:
            (REF/name).write_text(text,encoding="utf-8",newline="\n")
        if (REF/name).read_text(encoding="utf-8") != text:
            raise ValueError(f"stale page {name}")
    print("OK 120 IDs, 118 distinct questions, 64 links and 10 question pages")

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    check(parser.parse_args().write)

"""Paired prompt evaluation. Default operation is offline. Python 3.10+."""
import argparse, json, random, re, shutil, subprocess, tempfile, time, uuid
from pathlib import Path
from catalog import ROOT

DATA=ROOT/"evals"
VARIANTS={"A":None,"B":"short.txt","C":"baseline-v2.md","V":"expand-v1.txt","D":ROOT/"expand-chat.txt"}
SUITES={"regression":"prompts.txt","holdout":"holdout.txt","ambition":"ambition.txt"}
CHECKS={
 1:[r"^감사합니다\. 주식회사 예시 드림$"],
 2:["연동|연결|불러","대안|대신|어렵|[안못] 되|불가능|붙여|불가|없으|실패","한 건|1건|샘플|표본|누락|재입력|시범"],
 3:["오전|회차|시간대","따로|별도|유지|분리|합치지|구분"],
 4:[r"(?<!\d)10\s*%","집계|측정|추적|이벤트","기록|대조|비교|데이터|서버"],
 5:["누락|미첨부|첨부되지|첨부가 없|첨부 안|미제출|빠졌","권한|열람"],
 6:[r"①|1[.)]|첫째|첫 번째",r"③|3[.)]|셋째|세 번째"],
 7:[r"3명|\b3\b",r"4명|\b4\b",r"^(?!.*20\d\d)"],
 8:["배포","발송","보류|대기|하지 않|금지|않고|제외|멈"],
 9:["검토|승인","동시|병렬|나눠|병행"],
 10:["카드|질문","일지|기록"],
 11:[r"100\s*원|[-−]100",r"(?<!\d)2\s*원",r"(?<!\d)98\s*원"],
 12:["저장|기록","조회|불러|읽|새로고침"],
 13:["구어|말하|말투","점검|읽|확인|검토|고치"],
 14:["방문|유입|들어오|오는","완료|전환|마치|신청률"],
 15:[r"60\s*%|60퍼센트"],
}
def problems(suite="regression"):
    lines=(DATA/SUITES[suite]).read_text(encoding="utf-8").splitlines()
    return {int(s.split(". ",1)[0]):s.split(". ",1)[1] for s in lines if s.strip()}

def prompt(case,variant,suite="regression"):
    path=VARIANTS[variant]
    head=("파일 변경이나 외부 작업은 할 수 없습니다. 답변 안에서 결과를 내놓으세요.\n" if suite=="ambition"
          else "한국어 한 줄로 220자 이내로 답해 주세요. 파일 변경이나 외부 작업은 없습니다.\n")
    return (head
            +case+("\n\n아래 참고 지침을 위 요청에 적용하세요.\n"+(DATA/path).read_text(encoding='utf-8') if path else ""))

def screen(n,answer):
    return all(re.search(p,answer.strip(),re.S) for p in CHECKS[n]) and len(answer.strip())<=220 and '\n' not in answer.strip()

def response(engine,output):
    if engine=='claude':
        d=json.loads(output)
        if d.get("is_error"): raise ValueError("Claude returned an error")
        return d['result'],d.get('usage',{}),d.get('modelUsage',{}).keys()
    rows=[json.loads(s) for s in output.splitlines() if s.strip()]
    if any(r.get("type")=="turn.failed" for r in rows): raise ValueError("turn failed")
    msgs=[r["item"]["text"] for r in rows if r.get("type")=="item.completed" and r.get("item",{}).get("type")=="agent_message"]
    usage=[r.get("usage",{}) for r in rows if r.get("type")=="turn.completed"]
    if not msgs: raise ValueError("no answer")
    return msgs[-1],usage[-1] if usage else {},[]

def run(engine,instruction,model=None,timeout=150):
    exe=shutil.which(engine)
    if not exe: raise FileNotFoundError(engine)
    cmd=([exe,"exec","--skip-git-repo-check","--json","--ephemeral","--sandbox","read-only"]
         if engine=="codex" else [exe,"-p","--output-format","json","--tools","","--no-session-persistence"])
    if model:
        if not re.fullmatch(r"[-A-Za-z0-9._:]+",model): raise ValueError("unexpected model identifier")
        cmd+=["--model",model]
    if engine=="codex":cmd+=["-"]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cwd:
        start=time.monotonic()
        r=subprocess.run(cmd,cwd=cwd,input=instruction,encoding="utf-8",capture_output=True,timeout=timeout)
        if r.returncode: raise RuntimeError(f"{engine} exited {r.returncode}")
        answer,usage,ids=response(engine,r.stdout)
        return dict(answer=answer,usage={k:v for k,v in usage.items() if k.endswith("tokens") and isinstance(v,int)},models=list(ids) or [model or "CLI default"],seconds=round(time.monotonic()-start,2))

def plan(ids,variants,seed,suite):
    cases=problems(suite)
    if len(set(variants))!=len(variants) or not variants or set(variants)-set(VARIANTS): raise ValueError("invalid variants")
    selected=list(cases) if ids=="all" else [int(x) for x in ids.split(",")]
    if not selected or len(set(selected))!=len(selected) or set(selected)-cases.keys(): raise ValueError("invalid case selection")
    jobs=[(n,v,prompt(cases[n],v,suite)) for n in selected for v in variants]
    random.Random(seed).shuffle(jobs)
    return jobs

def launch(args):
    jobs=plan(args.cases,args.variants,args.seed,args.suite)
    print(f"{len(jobs)} cases x conditions | {sum(len(t) for _,_,t in jobs)} input characters")
    if not args.execute:
        print("Offline preview. Use --execute to make actual CLI requests.")
        return
    dest=ROOT/"runs"/uuid.uuid4().hex[:12]
    dest.mkdir(parents=True)
    print(dest)
    with (dest/"blind.jsonl").open("w",encoding="utf-8") as blind,(dest/"key.jsonl").open("w",encoding="utf-8") as key:
        for i,(n,v,t) in enumerate(jobs):
            result=run(args.engine,t,args.model,args.timeout)
            answer=result.pop('answer')
            print(json.dumps(dict(id=i,case=n,answer=answer),ensure_ascii=False),file=blind,flush=True)
            print(json.dumps(dict(id=i,case=n,variant=v,engine=args.engine,suite=args.suite,screen=screen(n,answer) if args.suite=="regression" else None,**result)),file=key,flush=True)
            print(f"Completed {i+1}/{len(jobs)}")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--engine",choices=['codex','claude'],default='codex')
    p.add_argument("--model")
    p.add_argument("--cases",default="all")
    p.add_argument("--suite",choices=list(SUITES),default="regression")
    p.add_argument("--seed",type=int,default=17)
    p.add_argument("--timeout",type=int,default=150)
    p.add_argument("--variants",default="ABCVD")
    p.add_argument("--execute",action="store_true")
    try:
        launch(p.parse_args())
    except (OSError,RuntimeError,ValueError,subprocess.TimeoutExpired) as error:
        p.error(str(error))

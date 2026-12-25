# 설치와 반복 검증

## 프로젝트에서 사용하기

배포본을 풀고 최상위 폴더에서 아래 명령을 실행한다. Python 3.10 이상과 표준 라이브러리만 사용한다. 경로는 실제로 작업하는 기존 프로젝트로 지정한다.

```sh
python install.py codex "PATH_TO_PROJECT"
python install.py claude "PATH_TO_PROJECT"
```

Codex용은 프로젝트의 `.agents/skills/expand`, Claude Code용은 `.claude/skills/expand`에 복사한다. 사용할 도구 한 줄만 실행해도 된다. 기존 폴더는 덮어쓰지 않는다. 수동으로는 [expand 폴더](../skills/expand/)를 통째로 각 경로에 둔다. 새 대화에서 `$expand` 또는 `/expand`를 명시한다. 개인 계정 전체에 공유되거나 설치되지는 않는다. 사람용 질문집(`questions/`)은 설치되지 않는다. 사람이 읽고 골라 묻는 자료다.

첫 확인에는 “우리 동아리 홈페이지를 새로 만들려고 해. 일정 계획 좀 짜줘”를 쓴다. 주 단위 사람 일정 대신 지금 만들 수 있는 부분을 실제로 내놓고, 사람이 줘야 하는 것을 구분해 요청하는지, 처음 목표와 다시 잡은 목표의 차이를 말하는지 본다. 단순한 교정에서는 형식을 유지해야 한다.

## 데이터 구조

- 스킬은 `SKILL.md` 하나와 Codex 표시 설정인 `agents/openai.yaml`이다.
- [원래 질문](../evals/baseline-v2.md)을 동결한 뒤 사람용 질문집(`questions/`)의 주제별 파일과 번호 색인을 생성했다. A~H는 기본 56개, I~Q는 O를 제외한 연결 질문 64개다. N은 회고, K는 전체 재검토다. 같은 두 문장도 출처 번호를 보존한다.
- `python tools/catalog.py`는 원문과 페이지를 대조한다. `python tools/catalog.py --write`는 질문집의 주제별 파일을 다시 쓴다. `questions/README.md`는 직접 고친다. `python tools/chat.py --write`로 채팅판을 다시 생성한다.
- 오프라인 확인은 `python -m unittest discover -s tests -v`로 실행한다. 설치 복사, 기존 폴더 보호, 데이터 참조, 평가 입력과 블라인드 출력, 채점 집계, 피드백을 검사한다.

## 비교 실험

```sh
python tools/evaluate.py
python tools/evaluate.py --suite ambition --variants AVD
python tools/evaluate.py --engine claude --suite ambition --variants AVD --execute
python tools/evaluate.py --engine claude --suite regression --variants VD --execute
python tools/evaluate.py --engine codex --suite holdout --variants AD --execute
```

첫 줄은 퇴보 점검 15문항의 입력 조합을 확인한다. `--suite`는 regression(기존 15문항, 한 줄 220자), holdout(새 사례 4개), ambition(여러 단계 작업 8문항, 길이 제한 없음) 중 하나다. ambition은 [채점 기준](../evals/ambition-rubric.txt)으로 사람이 채점한다. 실제 호출에는 해당 CLI 로그인, 네트워크와 사용량이 필요하다. `--execute`를 붙였을 때만 실행한다. 한 요청마다 별도 임시 폴더에서 실행하며 로컬의 CLI 계정 설정과 기본 지침은 남을 수 있다. 환경을 비교하려면 같은 엔진에서 모델을 `--model`로 고정하고 전역 스킬과 설정을 확인한다. 공개 사례만 사용한다.

A는 기본, B는 짧은 프롬프트, C는 이전 전체 지침, V는 Expand 1.0 대화용 전체판, D는 현재 대화용 전체판이다. 이 도구는 지침을 직접 넣는다. 3.0은 직접 부를 때만 실행되므로 [발동 예제](../evals/routing.txt)는 1.0 기록용으로만 남겼다.

- `runs/<실행별 폴더>/blind.jsonl`은 조건을 숨긴 답변이다. [평가 기준](../evals/rubric.txt)으로 각 답변을 읽고 같은 폴더의 `grades.jsonl`에 한 줄씩 `{"id":0,"pass":true}` 형식으로 기록한다. id는 응답별 번호다.
- `python tools/summary.py "runs/실행별폴더"`로 조건별 결과를 확인한다. 채점 전에는 passed가 null이다. key.jsonl의 screen은 키워드와 형식 점검용이다. 맞는 답을 놓치거나 틀린 답을 통과시킬 수 있으므로 최종 채점과 분리한다. 사례 수가 다르면 중단된 실행인지 확인한다. 토큰 필드는 엔진이 보고한 값만 사용한다.
- 실패한 호출은 점수로 처리하지 않는다. CLI 연결, 로그인, 권한을 확인하고 재실행한다. 실제 모델 명칭과 버전도 별도로 기록한다.

## 피드백

```sh
python tools/feedback.py add demo M7 adopt "원인 범위를 좁힘" "같은 변경이 반복될 때"
python tools/feedback.py stats
python tools/feedback.py impossible novel-edit criteria "기준 없이 200쪽을 통째로 맡김" "모델 이름"
python tools/feedback.py impossible-list
```

실제 피드백만 기록한다. 예시를 시험할 때는 도구 이름 뒤에 `--file "runs/demo.jsonl"`을 넣어 실제 기록과 분리한다. 채택은 adopt, 보류는 defer, 기각은 reject다. 기본 저장 위치는 로컬 feedback/observations.jsonl이다. 질문 ID와 상위 ID를 함께 집계하므로 두 집계를 합산하지 않는다. 개인 이름, 원문 대화, 비밀은 기록하지 않는다. 기록은 사용자 명령으로만 추가되며 자동으로 지침을 바꾸지 않는다.

`impossible`은 AI에게 맡겼다가 실패한 일을 원인과 함께 적는 불가능 목록이다. 원인은 explain(설명 부족), criteria(기준 부재), tools(도구 부재), limit(실제 한계) 중 하나다. 새 모델이 나오면 목록을 보고 설명을 보강해 다시 시도한다. 같은 폴더의 impossible.jsonl에 저장한다.

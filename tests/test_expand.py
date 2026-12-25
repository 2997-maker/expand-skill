from pathlib import Path
import sys, json, tempfile, unittest, re
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT)]
import install, catalog, chat, evaluate, feedback, summary

class ExpandTests(unittest.TestCase):
    def test_catalog(self):
        catalog.check()
    def test_skill(self):
        p=install.SOURCE
        text=(p/"SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith('---\nname: expand\ndescription: '))
        self.assertNotIn('TODO',text)
        yaml=(p/'agents/openai.yaml').read_text(encoding="utf-8")
        self.assertIn('$expand',yaml)
        self.assertIn('allow_implicit_invocation: false',yaml)
        self.assertIn('disable-model-invocation: true',text)
        linked=set(re.findall(r'\]\((references/[^)]+\.md)\)',text))
        self.assertEqual(linked,{f'references/{f.name}' for f in (p/'references').glob('*.md')})
        self.assertFalse((p/'references'/'index.md').exists())
        for file in p.rglob('*.md'):
            for href in re.findall(r'\]\(([^)]+\.md)\)',file.read_text(encoding='utf-8')):
                self.assertTrue((file.parent/href).is_file(),href)
    def test_chat(self):
        self.assertEqual(chat.render(),(ROOT/'expand-chat.txt').read_text(encoding='utf-8'))
    def test_install(self):
        with tempfile.TemporaryDirectory() as d:
            for target in ('codex','claude'):
                dest=install.install(Path(d),target)
                self.assertEqual(len(list(dest.rglob('*.md'))),1)
                with self.assertRaises(FileExistsError): install.install(Path(d),target)
                for f in install.SOURCE.rglob('*'):
                    if f.is_file():self.assertEqual(f.read_bytes(),(dest/f.relative_to(install.SOURCE)).read_bytes())
    def test_no_rubric_in_prompts(self):
        jobs=evaluate.plan('all','ABCD',17,'regression')
        self.assertEqual(len(jobs),60)
        self.assertEqual(len(evaluate.plan('all','AD',17,'holdout')),8)
        amb=evaluate.plan('all','VD',17,'ambition')
        self.assertEqual(len(amb),16)
        for n,v,t in amb:
            self.assertNotIn('220자',t)
            self.assertIn(evaluate.problems('ambition')[n],t)
        rubric=[s for s in (ROOT/'evals/ambition-rubric.txt').read_text(encoding='utf-8').splitlines() if s.strip()]
        self.assertEqual(len(rubric),len(evaluate.problems('ambition')))
        self.assertEqual(set(evaluate.CHECKS),set(evaluate.problems()))
        for n,v,t in jobs:
            self.assertNotIn('중복 입력을 줄이는 경로, 연동이',t)
            self.assertIn(evaluate.problems()[n],t)
            if v=='A': self.assertNotIn('아래 참고',t)
        with self.assertRaises(ValueError):evaluate.plan('0','A',17,'regression')
    def test_screen(self):
        self.assertTrue(evaluate.screen(1,'감사합니다. 주식회사 예시 드림'))
        self.assertFalse(evaluate.screen(1,'감사합니다. 주식회사 예시 드림.'))
        self.assertTrue(evaluate.screen(4,'10%이며 서버와 집계를 대조'))
        self.assertFalse(evaluate.screen(4,'110%이며 서버와 집계를 대조'))
        self.assertFalse(evaluate.screen(7,'2026년 3명 4명'))
        for i in range(1,16):self.assertFalse(evaluate.screen(i,''))
    def test_json(self):
        data='{"type":"item.completed","item":{"type":"agent_message","text":"hello"}}\n{"type":"turn.completed","usage":{"output_tokens":1}}'
        self.assertEqual(evaluate.response('codex',data)[:2],('hello',{'output_tokens':1}))
        self.assertEqual(evaluate.response('claude','{"result":"yes"}')[0],'yes')
        with self.assertRaises(ValueError):evaluate.response('claude','{"is_error":true}')
        with self.assertRaises(ValueError):evaluate.response('codex','{"type":"turn.failed"}')
    def test_dry_run_and_grading(self):
        from argparse import Namespace
        args=Namespace(cases='1',variants='AD',seed=1,suite='regression',execute=False,engine='codex',model=None,timeout=1)
        with tempfile.TemporaryDirectory() as d,patch.object(evaluate,'ROOT',Path(d)),patch.object(evaluate,'run',return_value=None) as api:
            evaluate.launch(args)
            api.assert_not_called()
            api.side_effect=lambda *a:dict(answer='감사합니다. 주식회사 예시 드림',seconds=1,usage={})
            args.execute=True
            evaluate.launch(args)
            result=next((Path(d)/'runs').iterdir())
            self.assertNotIn('variant',(result/'blind.jsonl').read_text(encoding='utf-8'))
            self.assertIsNone(summary.summarize(result)[0]['passed'])
            grades=result/'grades.jsonl'
            grades.write_text('{"id":0,"pass":true}\n',encoding='utf-8')
            with self.assertRaises(ValueError):summary.summarize(result)
            with grades.open('a',encoding='utf-8') as f:f.write('{"id":1,"pass":false}\n')
            self.assertEqual(sum(v['passed'] for v in summary.summarize(result)),1)
    def test_feedback(self):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/'sample.jsonl'
            self.assertFalse(feedback.stats(log))
            feedback.append(log,'demo','M7','adopt','time saved','again')
            self.assertEqual(feedback.stats(log)['B5']['adopt'],1)
            self.assertEqual(feedback.stats(log)['M7']['adopt'],1)
            with self.assertRaises(ValueError):feedback.append(log,'demo','M72','adopt','time saved','again')
            self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()),1)
            imp=Path(d)/'impossible.jsonl'
            feedback.impossible(imp,'novel-edit','criteria','기준 없이 200쪽 통째로 맡김','model-x')
            self.assertEqual(json.loads(imp.read_text(encoding='utf-8'))['cause'],'criteria')
            with self.assertRaises(ValueError):feedback.impossible(imp,'novel-edit','hard','x','m')

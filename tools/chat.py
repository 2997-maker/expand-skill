"""Produce one plain-text copy for chat clients without file-based skills."""
from pathlib import Path
from argparse import ArgumentParser
ROOT=Path(__file__).resolve().parents[1]
def render():
    root=ROOT/'skills/expand'
    return '\n'.join(f"\n## {p.relative_to(root).as_posix()}\n{p.read_text(encoding='utf-8').rstrip()}\n" for p in sorted(root.rglob('*.md'))).lstrip()
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--write',action='store_true')
    target=ROOT/'expand-chat.txt'
    if p.parse_args().write:
        target.write_text(render(),encoding='utf-8',newline='\n')
    if render()!=target.read_text(encoding='utf-8'):
        raise SystemExit("Run python tools/chat.py --write")
    print('OK chat edition')

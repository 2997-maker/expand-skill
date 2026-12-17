"""Install a clean, non-overwriting project copy. No network or credentials."""
import argparse
from pathlib import Path
import shutil
import tempfile
SOURCE=Path(__file__).resolve().parent/"skills"/"expand"

def install(project, target):
    if not project.is_dir():
        raise ValueError("Pass an existing project directory")
    parent=project/{"codex":".agents","claude":".claude"}[target]/"skills"
    if not parent.resolve().is_relative_to(project.resolve()):
        raise ValueError("Skill path escapes project")
    dest=parent/"expand"
    if dest.is_symlink() or dest.exists():
        raise FileExistsError(f"Already present, no files changed: {dest}")
    parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        staging=Path(tmp)/"expand"
        shutil.copytree(SOURCE,staging)
        if not (staging/"SKILL.md").is_file():
            raise ValueError("SKILL.md missing")
        if dest.exists() or dest.is_symlink(): raise FileExistsError(dest)
        staging.rename(dest)
    return dest

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("target",choices=["codex","claude"])
    parser.add_argument("project",type=Path)
    a=parser.parse_args()
    try: print(install(a.project,a.target))
    except (OSError,ValueError) as e: parser.error(str(e))

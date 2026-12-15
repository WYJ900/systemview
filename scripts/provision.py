"""Install pinned upstream trees in a per-user directory. No admin or MCP registration."""

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

BASE = Path.home() / ".local/share/systemview"
PINS = {
    "native": (
        "6535c/systemview5-automation",
        "885b49d81abc234da15e166dd6060b2bab82109c",
        (
            "LICENSE",
            "NOTICE",
            "docs",
            "recipes",
            "bin",
            "svapi",
            "sv.py",
            "svsettings.py",
            "svmodel.py",
            "svctl.py",
            "tests",
        ),
    ),
    "ui": (
        "xiazhuo123456789/systemview-automation",
        "dc09d96d8b108401f62fce7a2380f3b83cd311a9",
        (
            "LICENSE",
            "docs",
            "references",
            "scripts",
            "systems",
            "config.json",
            "requirements.txt",
        ),
    ),
}


def engine(name):
    return BASE / (name + "-" + PINS[name][1][:12])


def run(folder, *args):
    return subprocess.check_output(
        ["git", "-C", str(folder), *args], text=True, encoding="utf-8"
    ).strip()


def hashes(folder):
    return {
        p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and p != folder / "integrity.json"
    }


def verify(name):
    folder = engine(name)
    manifest = json.loads((folder / "integrity.json").read_text(encoding="utf-8"))
    if manifest["commit"] != PINS[name][1] or hashes(folder) != manifest["files"]:
        raise ValueError(f"Local {name} tree changed. Review {folder}.")
    return manifest["commit"]


def install(name, source):
    repo, commit, selected = PINS[name]
    dest = engine(name)
    if dest.exists():
        return verify(name)
    BASE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BASE) as tmp:
        root = Path(tmp)
        if source:
            src = source / name
        else:
            src = root / "checkout"
            src.mkdir()
            run(src, "init", "-q")
            run(
                src, "fetch", "--depth=1", "https://github.com/" + repo + ".git", commit
            )
            run(src, "checkout", "--detach", commit)
        if run(src, "rev-parse", "HEAD") != commit or run(
            src, "status", "--porcelain", "--untracked-files=no"
        ):
            raise ValueError("Require clean tracked sources at pinned revision")
        target = root / "files"
        for rel in run(src, "ls-files").splitlines():
            if rel.split("/")[0] not in selected:
                continue
            out = target / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src / rel, out)
        if not (target / "LICENSE").is_file():
            raise ValueError("Missing upstream license")
        (target / "integrity.json").write_text(
            json.dumps(dict(repo=repo, commit=commit, files=hashes(target)), indent=2),
            encoding="utf-8",
        )
        target.rename(dest)
    return verify(name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--from-checkouts",
        type=Path,
        help="Parent of already pinned native/ and ui/ checkouts",
    )
    opt = parser.parse_args()
    for item in PINS:
        print(item, install(item, opt.from_checkouts), engine(item))

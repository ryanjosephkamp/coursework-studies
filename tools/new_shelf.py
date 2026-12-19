"""Start a new shelf: copy the kit into a new folder, with a starter shelf.toml to fill in.

    python3 tools/new_shelf.py ~/Projects/next-school-coursework-studies
    python3 tools/new_shelf.py ~/Projects/independent-studies --kind independent-study

Copies build.py, palettes.toml, assets/, tools/, starter/, GUIDE.md, DESIGN.md, and LICENSE, and writes shelf.toml
from the starter for the kind of shelf (coursework, the default, or independent-study). It won't write into a
folder that already has files in it. Then fill in shelf.toml (GUIDE.md) and run `python3 build.py` there.
"""
import argparse
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FILES = ["build.py", "palettes.toml", "GUIDE.md", "DESIGN.md", "LICENSE"]
FOLDERS = ["assets", "tools", "starter"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", type=Path, help="the new shelf's folder (made if it doesn't exist)")
    ap.add_argument("--kind", choices=["coursework", "independent-study"], default="coursework")
    a = ap.parse_args()
    dest = a.folder.expanduser().resolve()
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"{dest} already has files in it; pick an empty or new folder")
    dest.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        shutil.copy2(KIT / f, dest / f)
    for d in FOLDERS:
        shutil.copytree(KIT / d, dest / d, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(KIT / "starter" / f"{a.kind}.toml", dest / "shelf.toml")
    print(f"Started a new shelf ({a.kind}) in {dest}.\n"
          f"Next: fill in {dest / 'shelf.toml'} (every FILL), then run `python3 build.py` there. GUIDE.md has the rest.")


if __name__ == "__main__":
    main()

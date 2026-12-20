"""Check or fetch pinned reference sources next to the Majorsmaskfa checkout."""

import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2] / "majora-references"
SOURCES = {
    "fzurita/mupen64plus-ae": "f3c381bcc58e4adce897aba323193d3f407e30e3",
    "zeldaret/mm": "c632c7afa7c1501e44cff42e5f45f8ef14d40b69",
    "Maroc-rh/Majora-s-Mask-REDUX": "ce57d0cbd0c3493e7cabc8fcd1bbaf9f65f373e7",
    "ShadowOne333/Zelda64-Redux-Documentation": "4ff5f2f8dc24cef117f25bea6aa055b4f9698cbc",
    "ZoeyZolotova/mm-rando": "60be102cd32fcd9aa9ae50c235ccca1738cff9a3",
    "krimtonz/kz": "30a965bc8f230f64d8c14b851d6f2707c2fcfe0b",
    "glankk/n64": "5d35e3aa505080250b4f3eec0edafb0d24365da8",
    "Kingcom/armips": "62adab4ef30da765f5cf22a451eb08a59c54dc8b",
    "Alcaro/Flips": "ff216a75df0987047a67d7923567dc4482ce07ac",
    "HarbourMasters/2ship2harkinian": "99a989d7a697ee551b2ba8bcc12f6624ad2eabf0",
    "Zelda64Recomp/Zelda64Recomp": "b65c482ed672258eb684ab94a4e8c8aa662615ee",
    "rastikerdar/vazirmatn": "6e553e33489a8f9dfaccc76860a2e3f3c1e66de7",
    "MohamadDarvishi/Arad": "ae7c35e3fa28eca3b1bdcce932205006186c905e",
    "Haj-amirreza/ootfa-helper": "cb61ded3cafe9784c5122bc0a3f21c37a42ecf88",
    "Haj-amirreza/ootfa-translation": "bad2c83e0cd1699e5a65916bea12538435e13ca6",
    "Haj-amirreza/zelda": "5020bfa67c2f1ca2cadce2943e6ca8aa4fecd617",
    "jik06518-bot/Ootbugfix": "0977c9a2bac7c0d8d73982161d5a6be9dfe575cc",
}


def fetch(repo, commit, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as scratch:
        checkout = Path(scratch) / "source"
        subprocess.run(["git", "init", "-q", checkout], check=True)
        git = ["git", "-C", checkout]
        subprocess.run([*git, "remote", "add", "origin", f"https://github.com/{repo}.git"], check=True)
        subprocess.run([*git, "fetch", "-q", "--depth=1", "origin", commit], check=True)
        subprocess.run([*git, "checkout", "-q", "--detach", commit], check=True)
        if dest.exists():
            raise FileExistsError(dest)
        checkout.rename(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--fetch", action="store_true", help="Download missing repositories.")
    parser.add_argument("--only", nargs="+", choices=sorted(SOURCES))
    args = parser.parse_args()
    errors = 0
    for repo in args.only or SOURCES:
        commit = SOURCES[repo]
        dest = args.root / repo.split("/")[1]
        try:
            if args.fetch and not dest.exists():
                fetch(repo, commit, dest)
            if not (dest / ".git").exists():
                raise FileNotFoundError(f"Missing checkout at {dest}")
            actual = subprocess.check_output(["git", "-C", dest, "rev-parse", "HEAD"], text=True).strip()
            if actual != commit:
                raise ValueError(f"expected {commit}, found {actual}")
            print(repo, actual[:10])
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            print(f"{repo}: {error}")
            errors += 1
    if errors:
        parser.exit(1, f"{errors} reference check(s) failed.\n")


if __name__ == "__main__":
    main()

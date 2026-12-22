"""Regenerate the ACoRD contacts spanning bass changes in a temporary alignment directory."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from lab13 import PLAYER, check, digest, study
from keys13 import extract

ARCHIVE = "4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if digest(args.archive) != ARCHIVE:
        parser.error("Use the original ACoRD archive specified in the credits.")
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        shutil.copyfile(PLAYER / "align.py", base / "align.py")
        shutil.copyfile(args.archive, base / "acord.zip")
        subprocess.run([sys.executable, "-B", "align.py"], cwd=base, check=True)
        previous = Path.cwd()
        try:
            os.chdir(base)
            for name in ("train", "dev", "test"):
                extract(name)
        finally:
            os.chdir(previous)
    check("before-fit")
    study.verify("data/test.json.gz")


if __name__ == "__main__":
    main()

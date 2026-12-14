"""Build a portable Python application without bundling local test results."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipapp import create_archive

from dashboard import ASSETS


def build():
    root = Path(__file__).resolve().parent
    target = root / "PingAzma.pyz"
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        (folder / "ui").mkdir()
        names = ["ping.py", "dashboard.py", "ui/__init__.py"]
        names.extend("ui/" + name for name, _ in ASSETS.values())
        for name in names:
            copyfile(root / name, folder / name)
        create_archive(folder, target, interpreter="/usr/bin/env python3",
                       main="ping:entrypoint", compressed=True)
    print(target)


if __name__ == "__main__":
    build()

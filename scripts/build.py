"""Run on Windows x64 with requirements-build.txt installed."""

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    parser.add_argument("--iscc", default="ISCC.exe")
    args = parser.parse_args()
    version = args.version.removeprefix("v")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        parser.error("Expected vX.Y.Z")
    os.chdir(ROOT)
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    sys.path.insert(0, str(ROOT / "desktop"))
    from PySide6.QtWidgets import QApplication

    from meadow import mailbox

    app = QApplication([])
    Path("build").mkdir(exist_ok=True)
    icon = ROOT / "build/mailbox.ico"
    if not mailbox().save(str(icon), "ICO"):
        raise RuntimeError("Cannot create icon")
    app.quit()
    data = []
    for file in ("qq_preview.ps1", "tick.svg", "chevron.svg"):
        data.extend(["--add-data", f"{ROOT / 'desktop' / file}:."])
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--noupx",
            "--onedir",
            "--windowed",
            "--name",
            "Shixin",
            "--specpath",
            "build",
            "--icon",
            str(icon),
            *data,
            "desktop/receiver.py",
        ],
        check=True,
    )
    folder = ROOT / "dist/Shixin"
    shutil.copy("LICENSE", folder)
    notices = folder / "licenses"
    notices.mkdir()
    for name in ("NOTICES.md", "LGPL-3.0-only.txt", "GPL-3.0-only.txt"):
        shutil.copy(Path("packaging") / name, notices)
    shutil.copy(Path(sys.base_prefix) / "LICENSE.txt", notices / "Python.txt")
    dist = distribution("pyinstaller")
    license_file = next(
        p for p in dist.files if str(p).endswith("licenses/COPYING.txt")
    )
    shutil.copy(dist.locate_file(license_file), notices / "PyInstaller.txt")
    subprocess.run([folder / "Shixin.exe", "--smoke-test"], check=True, timeout=45)
    archive = Path(
        shutil.make_archive(f"dist/Shixin-{version}-win-x64", "zip", "dist", "Shixin")
    )
    subprocess.run(
        [args.iscc, "/Qp", f"/DAppVersion={version}", "packaging/Shixin.iss"],
        check=True,
    )
    setup = Path(f"dist/Shixin-Setup-{version}-win-x64.exe")
    with Path("dist/SHA256SUMS.txt").open("w", encoding="ascii", newline="\n") as sums:
        for path in (setup, archive):
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            print(digest, path.name, sep="  ", file=sums)


if __name__ == "__main__":
    main()

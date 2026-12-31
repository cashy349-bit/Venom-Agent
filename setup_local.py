"""Create a local, isolated environment. All network installs are opt-in."""

import argparse, os, sys, tempfile, subprocess, venv
from pathlib import Path

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--extras",
    action="store_true",
    help="Install tools listed in requirements-extras.txt.",
)
parser.add_argument(
    "--desktop", action="store_true", help="Install tray and keyboard shortcut support."
)
parser.add_argument(
    "--speech", action="store_true", help="Install local speech transcription."
)
parser.add_argument(
    "--studio",
    action="store_true",
    help="Install image, backup, QR, compatibility and resource tools.",
)
parser.add_argument(
    "--browser",
    action="store_true",
    help="Install Playwright and its Chromium browser.",
)
args = parser.parse_args()
if sys.version_info < (3, 10):
    raise SystemExit("Use Python 3.10 or newer.")
target = root / ".venv"
if not target.exists() or not (target / "pyvenv.cfg").is_file():
    venv.EnvBuilder(with_pip=True).create(target)
python = str(target / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
extras = []
if args.extras:
    extras += ["-r", str(root / "requirements-extras.txt")]
if args.desktop:
    extras += ["pystray>=0.19,<1", "pynput>=1.7,<2", "Pillow>=10"]
if args.speech:
    extras += ["faster-whisper>=1.1,<2"]
if args.studio:
    extras += [
        "Pillow>=10",
        "cryptography>=42",
        "qrcode>=8,<9",
        "packaging>=23",
        "psutil>=5.9",
    ]
if args.browser:
    extras += ["playwright>=1.48"]
if extras:
    subprocess.run([python, "-m", "pip", "install", *extras], check=True)
if args.browser:
    subprocess.run([python, "-m", "playwright", "install", "chromium"], check=True)
with tempfile.TemporaryDirectory() as scratch:
    subprocess.run(
        [
            python,
            "-c",
            'from venom import engine,store;store.init();assert store.one("PRAGMA quick_check")["quick_check"]=="ok"',
        ],
        cwd=root,
        env=dict(os.environ, VENOM_HOME=scratch, VAULT_KEYS="", BACKUP_DAYS="0"),
        check=True,
    )
print('Workspace test passed. Start with "' + python + '" run.py')

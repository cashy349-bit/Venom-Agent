"""Guided practice or an optional, separate model session for Venom Agent 1.3."""

import getpass
import os
from pathlib import Path
import socket
import sys
import tempfile


def free_port(preferred):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", preferred))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    if sys.version_info < (3, 10):
        sys.exit("Venom Agent needs Python 3.10 or later.")
    os.chdir(Path(__file__).resolve().parent)
    if sys.argv[1:] == ["--chat"]:
        import run

        print("Venom Agent  /  Optional OpenRouter session")
        print(
            "Your normal workspace will be used. New model messages go to your provider."
        )
        model = input("Exact model ID from your account > ").strip()
        if not model or "," in model:
            sys.exit("Choose one model ID.")
        if not sys.stdin.isatty():
            sys.exit("Use an interactive terminal for your private key.")
        key = getpass.getpass("OpenRouter key (hidden) > ").strip()
        if not key:
            sys.exit("No key supplied. Practice mode needs no key.")
        os.environ.update(OPENROUTER_API_KEY=key, OPENROUTER_MODELS=model)
        sys.argv = ["run.py", "--no-browser"]
        run.main()
        return
    if sys.argv[1:]:
        sys.exit(
            "Run python start.py for the practice tour or python start.py --chat for a model session."
        )
    with tempfile.TemporaryDirectory(prefix="venom-practice-") as directory:
        companion = free_port(8791)
        keep = (
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "PATHEXT",
            "LANG",
            "LC_ALL",
            "LC_CTYPE",
            "TEMP",
            "TMP",
            "TMPDIR",
            "USERPROFILE",
            "HOME",
            "LOCALAPPDATA",
            "PREFIX",
            "ANDROID_ROOT",
            "ANDROID_DATA",
            "LD_LIBRARY_PATH",
            "LD_PRELOAD",
            "TZ",
        )
        for name in tuple(os.environ):
            if name not in keep and not name.startswith("TERMUX_"):
                os.environ.pop(name, None)
        os.environ.update(
            VENOM_GUIDE="1",
            VENOM_TEMP="1",
            VENOM_HOME=directory,
            BACKUP_DAYS="0",
            COMPANION_PORT=str(companion),
            TELEGRAM_LISTEN="0",
            TRAY="0",
            GLOBAL_KEYS="0",
        )
        import run

        print("\nVENOM   /   LIVE TOUR    1.3\n")
        print("Practice session. Your existing workspace stays separate.")
        print("Open the entire private link below in the browser on this device.")
        print("Ctrl+C ends practice and removes its temporary files.")
        sys.argv = ["run.py", "--no-browser", "--port", "0"]
        run.main()


if __name__ == "__main__":
    main()

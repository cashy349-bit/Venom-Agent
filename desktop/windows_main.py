"""Console entry point for Venom-Agent.exe."""

from pathlib import Path
import os
import runpy
import sys


def launch():
    root = Path(sys.argv[0]).resolve().parent
    script = root / "run.py"
    if not script.is_file() or not (root / "ui" / "index.html").is_file():
        raise FileNotFoundError(
            "Extract the whole ZIP and keep the launcher next to run.py."
        )
    os.chdir(root)
    python = root / ".venv" / "Scripts" / "python.exe"
    if python.is_file() and python.resolve() != Path(sys.executable).resolve():
        import subprocess

        return subprocess.call([str(python), str(script), *sys.argv[1:]])
    sys.path.insert(0, str(root))
    sys.argv[0] = str(script)
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(launch())
    except KeyboardInterrupt:
        pass
    except (Exception, SystemExit) as exc:
        if isinstance(exc, SystemExit) and exc.code in (0, None):
            raise
        print(f"Venom Agent could not start. {exc}", file=sys.stderr)
        if sys.stdin.isatty():
            input("Press Enter to close.")
        sys.exit(1)

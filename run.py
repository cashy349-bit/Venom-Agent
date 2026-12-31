import argparse
import sys
import threading
import webbrowser
import os


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or later.")
    if hasattr(os, "umask"):
        os.umask(0o077)
    if "--temporary" in sys.argv:
        import tempfile

        temp = tempfile.TemporaryDirectory(prefix="venom-guest-")
        os.environ["VENOM_HOME"] = temp.name
        os.environ.update(
            VENOM_TEMP="1", BACKUP_DAYS="0", TELEGRAM_LISTEN="0", COMPANION_PORT="0"
        )
    from venom import config, store, engine, server

    parser = argparse.ArgumentParser(description="Start Venom Agent locally")
    parser.add_argument("--port", type=int, default=int(config.env("PORT", "8790")))
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--backup", action="store_true", help="Back up all project data to VENOM_HOME"
    )
    parser.add_argument(
        "--temporary",
        action="store_true",
        help="Open a disposable, isolated workspace.",
    )
    args = parser.parse_args()
    if args.backup:
        import sqlite3, time

        store.init() if not store.DB.exists() else None
        dest = config.HOME / time.strftime("backup-%Y%m%d-%H%M%S.sqlite")
        with store.transaction() as con, sqlite3.connect(dest) as target:
            con.backup(target)
        print("Backup:", dest)
        return
    try:
        http = server.bind(args.port)
    except OSError:
        raise SystemExit(
            "Port unavailable. Close the first instance, or choose --port 0 with a separate VENOM_HOME."
        )
    lock = open(config.HOME / "service.lock", "a+b")
    try:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        http.server_close()
        raise SystemExit(
            "This workspace is already open. Use the existing terminal link."
        )
    store.init()
    stop = engine.start()
    from venom import bridge

    companion = bridge.launch(stop)
    tour = "?tour" if config.env("VENOM_GUIDE") == "1" else ""
    link = f"http://127.0.0.1:{http.server_port}/{tour}#{server.KEY}"
    print(
        "\nVenom Agent   /   Private launch link\n\n"
        + link
        + "\n\nKeep this terminal open. Ctrl+C stops the service.\n",
        flush=True,
    )
    if config.env("TRAY") == "1" or config.env("GLOBAL_KEYS") == "1":
        from venom import tray

        tray.setup(link, stop)
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, args=(link,)).start()
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        if companion:
            companion.shutdown()
            companion.server_close()
        http.server_close()
        lock.close()


if __name__ == "__main__":
    main()

"""Restore a Venom encrypted snapshot into a new workspace directory."""

import argparse, getpass, os, sqlite3
from pathlib import Path


def restore(backup, folder, key):
    from venom.plusdata import decrypt
    from cryptography.fernet import InvalidToken

    try:
        data = decrypt(Path(backup).read_bytes(), key)
    except InvalidToken:
        raise ValueError("Wrong passphrase or damaged backup.") from None
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False, mode=0o700)
    dest = folder / "workspace.sqlite"
    try:
        with dest.open("xb") as target:
            target.write(data)
        con = sqlite3.connect(dest)
        try:
            if con.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Database integrity check failed.")
            con.execute("SELECT id FROM projects LIMIT 1")
            import json, secrets

            con.execute(
                "UPDATE meta SET val=? WHERE p=0 AND k='workspaceId'",
                (json.dumps(secrets.token_hex(16)),),
            )
            con.execute("DELETE FROM clients")
            if con.execute(
                "SELECT name FROM sqlite_master WHERE name='invitations'"
            ).fetchone():
                con.execute("DELETE FROM invitations")
            con.execute("UPDATE schedules SET active=0")
            con.execute(
                "UPDATE jobs SET status='paused' WHERE status IN ('queued','running')"
            )
            con.commit()
        finally:
            con.close()
    except Exception:
        dest.unlink(missing_ok=True)
        folder.rmdir()
        raise
    return dest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("backup", type=Path)
    p.add_argument("new_folder", type=Path)
    args = p.parse_args()
    if hasattr(os, "umask"):
        os.umask(0o077)
    try:
        print(
            "Restored and checked",
            restore(
                args.backup,
                args.new_folder.resolve(),
                getpass.getpass("Backup passphrase > "),
            ),
        )
    except (OSError, ValueError, sqlite3.DatabaseError) as e:
        raise SystemExit(str(e))

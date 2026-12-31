"""Optional system keyring for operator credentials and small private notes."""

import argparse
import getpass
import os
import re

SERVICE = "VenomAgent.local"
KEYS = (
    "OPENROUTER_API_KEY",
    "MODEL_KEY",
    "GITHUB_TOKEN",
    "MCP_TOKEN",
    "GOOGLE_TOKEN",
    "MS_TOKEN",
    "NOTION_TOKEN",
    "GITLAB_TOKEN",
    "DISCORD_WEBHOOK",
    "TELEGRAM_TOKEN",
    "HA_TOKEN",
)


def backend():
    import keyring

    obj = keyring.get_keyring()

    def choices(k):
        if k.__class__.__module__ == "keyring.backends.chainer":
            for sub in k.backends:
                yield from choices(sub)
        elif k.__class__.__module__ in (
            "keyring.backends.Windows",
            "keyring.backends.macOS",
            "keyring.backends.SecretService",
            "keyring.backends.kwallet",
        ):
            yield k

    selected = next(choices(obj), None)
    if not selected:
        raise RuntimeError(
            "No supported OS keyring. Set up a secure system keyring first."
        )
    return selected


def load(names):
    store = backend()
    for key in names.split(","):
        key = key.strip()
        if key not in KEYS:
            raise ValueError("Unknown VAULT_KEYS variable: " + key)
        if not os.environ.get(key):
            value = store.get_password(SERVICE, key)
            if not value:
                raise ValueError("Missing keyring entry for " + key)
            os.environ[key] = value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["set", "delete", "read-note"])
    parser.add_argument("name", help="Supported key or note.NAME")
    args = parser.parse_args()
    note = bool(re.fullmatch(r"note\.[A-Za-z0-9._-]{1,60}", args.name))
    if not note and args.name not in KEYS:
        raise SystemExit("Choose note.NAME or one of " + ", ".join(KEYS))
    store = backend()
    if args.action == "set":
        value = getpass.getpass("Value (hidden): ")
        if not value:
            raise SystemExit("Empty input.")
        store.set_password(SERVICE, args.name, value)
    elif args.action == "delete":
        store.delete_password(SERVICE, args.name)
    elif note:
        print(store.get_password(SERVICE, args.name) or "Note not found.")
    else:
        raise SystemExit("Only note entries can be displayed.")


if __name__ == "__main__":
    main()

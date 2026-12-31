"""All model endpoints and credentials are supplied by the person running the server."""

import json
import os
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
for line in (
    (ROOT / ".env").read_text(encoding="utf-8").splitlines()
    if os.environ.get("VENOM_GUIDE") != "1" and (ROOT / ".env").exists()
    else []
):
    if "=" in line and not line.lstrip().startswith("#"):
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def env(name, default=""):
    return os.environ.get(name, default).strip()


if env("VAULT_KEYS"):
    import vault

    vault.load(env("VAULT_KEYS"))

HOME = Path(env("VENOM_HOME") or Path.home() / ".venom-agent").expanduser()
HOME.mkdir(exist_ok=True, parents=True, mode=0o700)
LIMIT = 8 * 1024 * 1024
WORKERS = max(1, min(6, int(env("WORKERS", "2"))))
MAX_CALLS = max(1, min(24, int(env("MAX_CALLS", "8"))))
MAX_INPUT = max(4000, min(200000, int(env("CONTEXT_CHARS", "24000"))))
MAX_OUTPUT = max(128, min(16000, int(env("OUTPUT_TOKENS", "2000"))))
DAILY = max(0, int(env("DAILY_CALLS", "100")))
DOMAINS = {d.lower().strip() for d in env("WEB_HOSTS").split(",") if d.strip()}
MODELS = {}
for alias, url, models, key in [
    (
        "Ollama",
        env("OLLAMA_URL", "http://127.0.0.1:11434/v1"),
        env("OLLAMA_MODELS"),
        "",
    ),
    (
        "OpenRouter",
        "https://openrouter.ai/api/v1",
        env("OPENROUTER_MODELS"),
        env("OPENROUTER_API_KEY"),
    ),
    ("Custom", env("MODEL_URL"), env("MODEL_IDS"), env("MODEL_KEY")),
]:
    if alias == "OpenRouter" and not key:
        continue
    if not url or not models:
        continue
    p = urlsplit(url)
    if (
        not p.hostname
        or p.username
        or p.query
        or p.fragment
        or not (
            p.scheme == "https"
            or p.scheme == "http"
            and p.hostname in ("127.0.0.1", "localhost", "::1")
        )
    ):
        raise ValueError(f"Check the base URL for {alias}. Use HTTPS or local HTTP.")
    for model in models.split(","):
        if model.strip():
            MODELS[alias + " / " + model.strip()] = (
                url.rstrip("/"),
                model.strip(),
                key,
            )

PRICES = json.loads(env("PRICES_JSON") or "{}")
ROUTES = json.loads(env("ROUTES_JSON") or "{}")
DISABLED = set(env("DISABLE_TOOLS").replace(" ", "").split(","))
ROLE = {
    "Atlas": "Coordinate the task. Deliver the requested result and check requirements.",
    "Nexus": "Resolve assumptions, dependencies and conflicting instructions. Produce a clear handoff.",
    "Orion": "Research using evidence. Attribute claims to available sources and identify gaps.",
    "Forge": "Engineer maintainable software. Include tests and runnable setup steps.",
    "Sentinel": "Defensively review supplied code for unsafe defaults, secrets and missing controls. Give remediation.",
    "Vision": "Examine images and documents, separate observations from uncertain inferences.",
    "Echo": "Write natural, concise dialogue designed to be spoken aloud.",
    "Nova": "Design original visual concepts, copy, storyboards and layouts.",
    "Chronos": "Plan work by milestones, deadlines, owners and dependencies.",
    "Vault": "Curate knowledge, merge duplicates, preserve sources and flag conflicting facts.",
    "Phantom": "Design repeatable, bounded workflows including a recovery path.",
    "Titan": "Analyze numbers, verify units and use the calculator where appropriate.",
    "Apollo": "Test claims and deliverables against explicit acceptance criteria. Identify unverified items.",
    "Quantum": "Compare alternatives, costs, time and limitations with evidence.",
    "Ares": "Diagnose errors using logs. Prioritize reversible steps and explain how to verify recovery.",
}

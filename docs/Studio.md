# Venom Agent 1.3 · Studio

Start with `use.txt`. Open the printed owner link, then **Studio**. The core requires Python 3.10 or later with SQLite and a modern browser. Use Python 3.11 or later with SQLite serialization for encrypted backups. Keep 8790 private. No provider keys, paid accounts, server hosting or model weights are bundled.

## Try the built-in mission

1. Open **Master → Dry run**. Check the order, estimated duration, model calls, staged writes and impact. The estimate includes default timings when no historical data exists.
2. Choose **Run mission**. Wait for the approval card and review the final step. Choose **Approve**.
3. In Files open `Reports/review.txt`. Expect the result 294 and the results for 1 × 7, 2 × 7 and 3 × 7. Each step also has an Activity event. A repeated run with unchanged content reuses the existing file version.
4. Try **Workspace → Templates → Development** for a project with dependencies. Open Overview to explore the dependency tree. Change the visible widgets or select an animated background. Use the split-window button to detach a Studio panel.

## Design a mission

A Master mission is a JSON object with one to 32 steps. Here is a second local example for the mission designer.

```json
{
  "steps": [
    {"id": "total", "tool": "calc", "input": "12 * 7", "must": "84"},
    {"id": "check", "tool": "verify", "input": "12 * 7 = 84", "after": ["total"], "must": "100%"},
    {"id": "file", "tool": "write", "input": "Reports/total.md\n{{total}}\n{{check}}", "checkpoint": true}
  ]
}
```

| Setting | Effect |
| --- | --- |
| `id`, `tool` and `input` | Give the step a short identifier, registered operation and input. Use `{{id}}` for an earlier result. |
| `after` and `priority` | Wait for prerequisite step IDs. Higher priorities run first among ready steps. The maximum is 10. |
| `when` | Use `{"step":"total","contains":"84"}` to run only when a result contains the given string. |
| `repeat` | Run up to eight times per step, up to 64 total. Use `{{index}}` in repeated filenames. |
| `requiresFile`, `require` and `must` | Require an existing project file, required input text or required output text. These are literal tests. |
| `fallback` and `retries` | Specify another supported read-only operation and up to three retries for transient failures. |
| `agent` and `role` | For an `ask` step select a configured model, name an agent and optionally supply a temporary role prompt. Local tool steps have deterministic behavior. |
| `checkpoint` | Pause for approval before acting. Avoid putting credentials in step definitions. |

The designer also accepts required **mission** IDs, a deadline and an elapsed timeout. Time spent waiting for an approval counts toward the timeout. Set it to zero to disable it. Deadlines stop later actions. A call already in progress may finish. Impact ratings are fixed categories for planning. They do not measure actual harm or cost.

Master commits staged text changes together once the checks pass. If another writer changes a destination, the commit stops. External model calls and logs are outside the file transaction. Recover safe failed or cancelled runs from Activity. Check any operation interrupted mid-flight before restarting it. For unrelated commands use Independent mode. For sequential slash commands use Workflow.

## Quality, routing and cost

- In Agent mode try `/verify 21 * 2 = 42`. Attach a source and use `/lookup delivery` or `/verify` followed by one short claim per line. In Verified mode attach a file and ask a question. Local mode returns supporting lines. Configured models are prompted to quote the source. The checker uses word overlap, negations, numeric matching and arithmetic. It can miss meaning, so inspect the cited lines before relying on them.
- Verified caches fully matched answers for 24 hours using normalized phrases and a small synonym list. Revisions isolate different sources. Auto can try a correction and escalate through up to three configured models. Model policies still apply. Quality shows the match rate and prior checks.
- In Knowledge, enable adaptive routing to rank Auto choices by previous response success and latency. Explicit `ROUTES_JSON` preferences lead. Fusion needs at least two configured models and Auto. It ranks up to four answers by evidence or agreement, then asks the highest-ranked model to combine them. This uses multiple calls.
- Privacy supports literal phrase masking in outgoing model text, per-project blocked commands such as `open` or `app:editor`, and exact destination hostnames. Apply global `WEB_HOSTS` restrictions as well. Screen images require manual review. Budget checks use the configured prices per million tokens, estimated input and maximum output. Provider billing is authoritative. Under an active spending limit, calls with unknown pricing or image input are blocked.
- Attach a CSV and try `/reportdata sum amount by category`. Code → Inspect tables accepts lowercase CSV headers or a JSON table map. Try `/query average amount from sales by category`. The limited grammar builds read-only SQLite queries against temporary data. Foreign-key diagrams infer links such as `sales.user_id → users.id`.
- `/forecast 10` estimates ten runs from history. Try `/decide [{"name":"A","chance":0.8,"gain":20,"loss":5}]` or `/solve {"budget":4,"items":[{"name":"A","cost":3,"value":8},{"name":"B","cost":2,"value":7}]}`. Values and probabilities come from you.
- Edit the Quality shopping list to compare supplied coupon rules in a single currency. `/webcompare` takes two to five permitted URLs. Schedule `/stock` with an approved URL and optionally a phrase to watch. It reads page text, so dynamic sites and ambiguous labels can be missed. No purchase is made.

## Workspace, notes and agent packages

Memory tracking supports origin, rank, expiry and role visibility. Record two values such as `Region = North` and `Region = South` to see a conflict. Choose **Use this value** to keep the other record available for inspection. Reopen a superseded note to reconsider. Revision history is removed on deletion. Automatic context ignores conflicting, superseded and stale notes. Agent restrictions affect note retrieval, while the owner can view all project data. Old job receipts can still contain earlier values.

Knowledge includes a local agent marketplace. Review a starter or imported JSON role, then install or export it. Publish custom roles within the workspace. Add a style mapping such as `{"Forge":"Keep changes focused.","Forge / Chat":"Start with a one-line summary."}`. The marketplace exchanges text instructions. It does not load executable plug-ins or publish to a public directory.

A workspace snapshot restores files, tasks, notes, roles and selected preferences into a **new project**. The Files ZIP contains current project files. A database backup covers all projects and the entire database. Keep these scopes separate. The health score averages available task completion, mission success and note freshness measures.

## Code and media

Code → Save stores a revision. Compare and preview multi-file renames before applying. Python renames use identifiers. Other supported source types use word boundaries, which may also match comments or strings. The local Git repository lives under `VENOM_HOME/repos/<project ID>`. Checkpoint files first, then create a branch and commit further edits. Restore adds tracked versions back to the workspace and keeps extra files. Git ownership reflects local commit authors.

- `/qa` checks supported source files and optional rules such as `src/ui ! backend`. `/buildfix` accepts a traceback. `/testgen` generates Python tests from a selected source. `/develop` needs a compatible model, one attached source file and edit instructions. It proposes a candidate with a diff and attempts a correction if static checks fail. Review and run tests before applying. It does not deploy your code.
- Dependency status reads Python requirements. Install `packaging` for constraint checking. Code also creates keyed local JSON mock endpoints. Anyone with the generated address can read the fixture locally. Keep secrets out of mock responses.
- With Pillow, try `/storyboard Mist | Wide city | Close face at night`, `/brand Cedar`, `/palette`, `/thumbnail Weekly update`, `/cutout 40`, `/scan` or `/regression 1`. The storyboard uses a consistent stylized character and programmatic layouts. Attach the appropriate input images, including two screenshots for regression. For `/cutout ai` separately install rembg, its inference runtime and required weights.
- `/infographic` accepts a two-column CSV with a header and nonnegative numbers. Download the HTML and expand a row. `/scenes 0.27` needs FFmpeg on PATH. `/captions` and Telegram voice need faster-whisper and an installed compatible local model. Set `WHISPER_PATH` to its directory. Outputs go to Files under Runs.

## Desktop, mobile and Telegram

See [the 1.3 guide](Version13.md) for the new QR pairing flow, optional control permission, mission cards, file delivery and private daily reports.

Run `python setup_local.py --studio` for image and encrypted backup libraries. Add `--browser` for Playwright and Chromium, `--desktop` for tray and key bindings, `--speech` for faster-whisper, or `--extras` for the optional requirements file. The desktop launchers pick up the new .venv. Only use extras supported by your platform.

1. Copy `.env.example` to `.env`. Restart after changes. For tray integration use `TRAY=1`. Set `GLOBAL_KEYS=1` for Ctrl Alt V to open the owner link or Ctrl Alt D to open VenomDive. These need a compatible graphical desktop and OS permissions. In the browser Alt K opens the command wheel, Alt T opens the registered-command terminal and Alt V opens VenomDive.
2. Set `COMPANION_PORT=8791` to serve a separate local Mini App and device API. Issue expiring project keys in Devices. See [Android setup](../Android/README.md). A paired browser with collaborate access can share the Canvas. The shared clipboard is manual and expires for reads after ten minutes. The project device feed shows recent events and handoffs.
3. Optionally set `TELEGRAM_LISTEN=1`, `TELEGRAM_TOKEN`, `TELEGRAM_OWNER` to your numeric account ID and `TELEGRAM_PROJECT` to the project ID. Use a dedicated bot with no conflicting webhook or poller. Send `/start` to that bot in your private owner chat. The opt-in listener sends mission status and short approval details there. Long actions must be reviewed locally. The older outbound `/telegram` tool uses `TELEGRAM_CHAT_ID` separately.
4. For the Telegram Mini App, route an HTTPS origin to **8791 only** and set `MINI_APP_URL` to that origin. Reopen `/start`. Telegram owner launches are signed and time-checked. Paired device keys are a separate login method. No public service is included or required for same-device use.
5. Device submissions allow `/calc`, `/plan`, `/summarize`, `/notify`, `/redact`, `/help`, `/decide` and `/solve`. Other plain text becomes a plan. For Telegram voice say “calculate” followed by an expression that transcribes as arithmetic, or describe a plan. Check Activity for transcription or parsing failures.
6. Optional Linux personal desktop instructions are in [cloud/README.md](../cloud/README.md). This takes a Docker host you control.

## Isolation and recovery

Use `python run.py --temporary --port 0` for a clean database that is removed on normal exit. It still uses the installation's provider settings. The owner launch link grants access to all projects. Idle locking clears this tab's session. Other tabs with a valid launch key remain open. Stop and restart the host to rotate the owner key.

To export an encrypted backup, open Privacy and use a passphrase of at least 12 characters. Store it separately. Restore offline to a **new directory** with the same Python environment.

```bash
python restore.py venom-backup.v12 ./recovered
```

Enter the passphrase at the prompt. The restore checks database integrity, rotates the queue identifier, removes old paired devices, pauses queued or running jobs and disables schedules. Set `VENOM_HOME` to the absolute recovered directory and start Venom Agent. Review pending work, re-enable selected schedules and pair devices again. The local Git directory, .env, model files, OS keyring and cloud desktop files are outside the SQLite backup. The separate `--backup` command and automatic SQLite copies are unencrypted.

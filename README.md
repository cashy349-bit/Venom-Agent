<div align="center">

<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:020806,50:005C38,100:00FF99&height=240&section=header&text=VENOM%20AGENT&fontSize=65&fontColor=FFFFFF&animation=fadeIn&desc=Intelligence%20Beyond%20Conversation&descSize=18&descAlignY=75"/>

<img src="ui/venom.svg" width="100" alt="Venom Agent"/>

# Venom Agent

**An open-source, cross-platform AI agent and automation workspace.**

[![Stars](https://img.shields.io/github/stars/cashy349-bit/Venom-Agent?style=for-the-badge&color=00C982)](https://github.com/cashy349-bit/Venom-Agent/stargazers)
[![Forks](https://img.shields.io/github/forks/cashy349-bit/Venom-Agent?style=for-the-badge&color=00C982)](https://github.com/cashy349-bit/Venom-Agent/network/members)
[![License](https://img.shields.io/github/license/cashy349-bit/Venom-Agent?style=for-the-badge&color=00C982)](LICENSE)
[![Issues](https://img.shields.io/github/issues/cashy349-bit/Venom-Agent?style=for-the-badge)](https://github.com/cashy349-bit/Venom-Agent/issues)

![Version](https://img.shields.io/badge/Version-1.3-00C982?style=flat-square)
![Python](https://img.shields.io/badge/Python-Backend-3776AB?style=flat-square)
![JavaScript](https://img.shields.io/badge/JavaScript-Frontend-F7DF1E?style=flat-square)

[Getting Started](START-HERE.txt) ·
[Features](FEATURES.md) ·
[Documentation](docs/) ·
[Report a Bug](https://github.com/cashy349-bit/Venom-Agent/issues)

</div>

---

# Venom Agent 1.3 · Full source and apps

[Start with your device](OPEN-FIRST.txt) · [Desktop launchers](desktop/README.md) · [Android companion](Android/README.md) · [Watch the guided walkthrough](docs/Venom-Tour.mp4)

**Start here** — [Android and desktop setup](START-HERE.txt). Run `python start.py` to launch 13 guided steps in a temporary workspace. The tool exercises and local web companion work without an account. Press Ctrl+C to clear practice data. The regular commands below open your persistent workspace.

Independent, single-operator AI agent with a local Python runtime and a browser dashboard. Start with **use.txt**. No dependency installation is needed for the core beyond Python 3.10+ with SQLite and a recent browser.

Run **python run.py** from this folder. On macOS or Linux, use **python3 run.py**. Open the private link printed in your terminal. Press **Analyze data** to verify the local worker, file storage and results without connecting an account.

## Open Venom OS

Select **Venom OS** in the sidebar. The [1.3 guide](docs/Version13.md) covers features **476–525**, including the eight dock apps, mobile preview, QR pairing, Telegram cards and the browser extension. Try **/calc 12*7** in Mission control, open **Replay** and select **Devices** in the dock. The Android companion requires an active host. See the [companion guide](Android/README.md) before replacing a previous preview.

## Try VenomDive

Open **VenomDive → Open controller** and enter `Type Launch plan into Title then Click Save note`. Confirm each step and inspect the saved Markdown note in Files. The integrated controller works in the dashboard. See [VenomDive](docs/VenomDive.md) for screen marking, model guidance and the optional desktop tab extension.

Choose **Independent** in the mission mode picker for batches of unrelated slash commands. A failed command preserves earlier receipts and can be reviewed separately. Choose **Workflow** for dependent actions that must stop on errors. Model providers can still decline a request.

## Studio and coverage

Open **Studio → Master** and dry-run the default three-step example. Start the workflow, approve the write and open **Reports/review.txt**. This runs locally with no model. The [Studio guide](docs/Studio.md) explains verified answers, workflow syntax, the editor, personal cloud desktop, connected devices and backups. For the native client, see [Android setup](Android/README.md).

The [feature inventory](FEATURES.md) describes the scope of all 525 entries. In **476–525**, 32 are built in and 18 depend on optional capabilities. Across the whole inventory 206 are included, 107 optional, 132 partial and 80 planned. The prior entries retain their 1.2 status. See [verification](docs/verification.md) for tested environments and limits.

## Source guide

| Location | Purpose |
| --- | --- |
| ui/hub.js, ui/hub.css | Studio panels, editor, devices, canvas and local command terminal |
| venom/master.py, venom/insight.py | Mission graphs, claim checks, multi-model synthesis and decision tools |
| venom/desk.py, venom/plusdata.py | Studio API, note history, device records, snapshots and backup encryption |
| venom/forge.py, venom/commerce.py, venom/studio.py | Development, comparison and creative tools |
| venom/bridge.py, companion, Android | Separate companion service, Mini App, signed APK and source |
| cloud, venom/tray.py | Optional personal desktop, tray and global shortcuts |
| setup_local.py, restore.py | Environment setup and encrypted database restoration |
| run.py | Loopback launcher and manual backup |
| venom/server.py | Local JSON API, file handling and static UI |
| venom/engine.py | Queue, state transitions, model client, budget checks, workflow runner and schedules |
| venom/store.py | SQLite schema, file history, notes, roles, jobs and automatic backups |
| venom/tools.py | Command registry, CSV, text, source and project operations |
| venom/progress.py | Expense reports, deterministic follow-ups, preflight and recovery |
| ui/os.js, ui/os.css | Desktop, core, previews, themes, replay and device pairing |
| venom/workspace13.py, venom/mind.py | Desktop service, context review, model preferences and prompt evaluation |
| venom/buildlab.py | Design conversion, release checks, SQL analysis and API drafts |
| venom/messenger.py, venom/bridge.py | Owner cards, scheduled digest and device scopes |
| ui/dive.js, ui/studio.js | Tab controller, guidance, practice notes and capture |
| VenomDive-Extension | Optional MV3 tab controller. Keep its dive.js identical to ui/dive.js |
| venom/projects.py | Task dependencies, workflow drafting, statistics and source mapping |
| venom/lab.py | Structured outputs, debate and source quotation checks |
| venom/connections.py | Approved HTTPS reads and optional connectors |
| venom/desktop.py | Optional app launches, local test browser, Ollama and telemetry |
| venom/extras.py | Optional document, image, transcription and container tools |
| venom/quality.py | Diagnostic checks, data indicators and SQLite migration tests |
| venom/config.py, vault.py | Runtime preferences, roles and OS credential storage |
| ui | Local assets, styles, command palette, dashboard and particle renderer |
| docs/map.txt, rebuild.py | Source inventory and compiler for the dashboard and FEATURES.md |
| examples, tests | Sample inputs, Python tests and browser smoke tests |

The dashboard uses Inter under the SIL Open Font License and Lucide icons under their included licenses in ui. No CDN, package manager or JavaScript build step is needed to start the UI.

---

<div align="center">

**Built by VenomGTG**

If you find this project useful, consider giving it a star.

<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:020806,100:00FF99&height=120&section=footer"/>

</div>

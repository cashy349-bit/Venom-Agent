# Venom Agent 1.3

This update covers #476–525. The [feature map](../FEATURES.md) lists the scope and dependencies of all 525 ideas. The new range has 32 built-in features and 18 that need a compatible browser, native device, package, service or model.

## First run

Keep the old workspace backup. Stop the old service, extract the full ZIP to a new directory and follow [use.txt](../use.txt). Copy an existing private .env only when you want the same settings. Run the launcher and open the entire private URL printed in the terminal. A new workspace needs no account to try local tools.

1. In Mission control enter `/calc 12*7`. Expect **84**. Open **Context** and **Replay** from the mission.
2. Open **Venom OS** in the sidebar. The status pill shows live and recent missions. The core reacts to work, voice, review and results.
3. Open **Agents** from the dock. Drag the view or use the arrow keys, choose a role and select **New mission**. An active role glows. The list includes the 100 most recently updated missions.
4. Desktop windows can be dragged by their title bar and resized from the corner. Minimize with the minus button and reopen from the dock. Leaving Venom OS closes its windows and discards unsaved preview edits. On a phone, tap the dock to switch apps.
5. In **Themes**, select a palette or choose three colors. Export JSON to share it or import a previously exported palette. The marketplace is local. **Save startup** stores your text, effect, duration, home view, face and particle settings in this browser. Reduced-motion and low-battery settings reduce animation.

CPU and RAM need psutil. GPU displays the first utilization reading from nvidia-smi when available. A dash means no sensor data. The token ring uses reported usage for the current project over the last 24 hours. TOKEN_TARGET sets a visual target, independent of model spending limits. The desktop wallpaper follows the pointer and the completion fraction of recent missions.

## VenomDive · #476–485

Open VenomDive in the sidebar, then open the controller. For other websites, load the included desktop extension and activate it on each desired tab. See the [controller guide](VenomDive.md). The extension's options page manages profiles and cross-tab steps. Profiles share the browser's login state.

| Command | Result |
| --- | --- |
| `Ghost Title then Save note` | Watch the pointer travel without executing anything. `Path` is an alias. Press Escape to dismiss. |
| `Teach Publish` | Click the control, choose Remember and later use `Click Publish`. A changed target may require choosing a replacement. |
| `Wait ready` or `Wait for Title` | Wait up to 15 seconds for readiness or a stable match. |
| `Landmarks` or `Next heading` | Choose a page region or focus the next heading. |
| `Export table 1` | Review a visible HTML table and download a plain-text XLSX. Limits are 3,000 rows and 2.5 million characters. |

**Mini browser** in Venom OS uses your browser's display picker. Select a single tab. Audio is disabled and the live stream is displayed locally. Stop viewing, close the window or leave the desktop to end capture. Minimize keeps the view connected.

## Intelligence · #486–495

Click the brain button on a draft to see missing inputs, freshness hints and a difficulty estimate before starting. Open **Context** on a completed task. Conversation modes that use the standard model input show matches from memory with retrieval scores. Scores explain selection. They cannot establish which passages caused an answer. Freshness flags are wording and date checks. They do not fetch current evidence.

- **Intelligence** allows per-project length preferences, routing by difficulty with Auto, vocabulary definitions and review of old or conflicting notes. A configured agent route takes precedence. Settings affect future requests.
- Choose **Read catalog** to contact a configured provider's models endpoint. Unknown fields stay unknown. MODEL_CAPABILITIES_JSON may set explicit facts, keyed by provider model ID. Auto skips known incompatible Vision options.
- Test 2–5 variants with a configured model and a budget of at least one call per variant. Scoring counts required and excluded phrases, ignoring case. Review the replies in the result or prompt-results.json.
- Select 2–6 completed missions to draft `/merge 2 5`. Each branch contributes up to 32 linked turns. The merge keeps unique answer lines and creates merged-branches.md. Review differences and follow up on that mission. Original histories are preserved.

```text
/assess Compare this spreadsheet with the latest report
/prompttest {"variants":["What is TCP?","Describe TCP reliability."],"include":["reliable"],"exclude":["wireless"]}
```

## Development tools · #496–505

Upload source to **Files** before analysis. Workspace scans use the latest project sources up to 1.5 MB each and skip Runs and Generated. Use **Release** to view checks, estimated complexity, unused candidates, sizes and version compatibility. Click **Refresh checks** after a change. Test history reports the last 12 relevant mission results and cannot guarantee the current build passes.

| Command or app | Inputs and outputs |
| --- | --- |
| `/figma Card` | Attach one Figma document or file-nodes JSON export. Use a frame name or ID, or omit it for the first frame. Produces HTML with inline CSS plus a JSON layer summary. Text, basic layout and colors are supported. Replace flagged vector or image placeholders manually. |
| **Preview** | Select a project HTML file, including a generated component, or edit the scratch HTML. Change between Android, phone, tablet and landscape widths. Local edits pause revision tracking. Scripts, external images, forms, page navigation and embedded documents are blocked. This previews layout only. |
| `/apidocs` | Discover common Python HTTP decorators and literal Express routes. Review paths in endpoints.md and complete response schemas in openapi.json. |
| `/sqlplan SELECT * FROM products WHERE name = ?` | Attach a schema file such as `CREATE TABLE products(id INTEGER, name TEXT);`. Explain a single SQLite SELECT in memory. Parameter placeholders use nulls. Validate suggested indexes against real row counts. |
| `/designkit #71f4c1` | Generate design-tokens.css, tokens.json and design-kit.html. The accent is optional. |
| `/sizes` | Report project file bytes. Compressed entries inside supported packages are listed separately and excluded from project totals. |
| `/unused` | Review statically unreferenced Python functions, imports and asset names. Reflection and dynamic references can produce false positives. |
| `/compat` | Compare Python requirements and local package metadata for 3.10–3.15. No installations or runtime tests are performed. |
| `/release` | Summarize source checks, test history, version rules, open tasks and pending missions. The command never deploys anything. |

## Devices and Telegram · #506–515

1. Install the optional packages in the same Python environment as the server. Desktop setup is `python setup_local.py --studio`. For just QR codes use `python -m pip install "qrcode>=8,<9"`. Control the port with COMPANION_PORT=8791 and restart.
2. In **Venom OS → Devices** select monitor for the feed, submit for commands, notify for events, and control if you need pause and resume. Select other permissions only as needed. The default address works for a host and phone on the same device. For another device use a reachable private HTTPS companion origin. Never enter the owner launch link.
3. Generate a QR, open Android **Pair device → Scan pairing QR**, use Camera or Select screenshot, verify the displayed host and connect. Codes last two minutes, are single-use and are replaced by another invitation for the same name. A device key from Studio also works without any QR software.
4. The Devices window shows a client as online for 85 seconds after a successful authenticated contact. This is a recent sync indicator. The Android app refreshes while open. See the [companion guide](../Android/README.md) for the shortcut, notification controls, reading answers aloud and tablet layout.
5. Follow the [Telegram setup](Studio.md) for a private owner chat. The bot must be running and able to poll. Use `/mission 1` to request the current card for mission 1. Status actions depend on the current job state. Stale buttons are rejected. Use **Send** to request one of the most recent six generated outputs or **Voice reply** for a short spoken rendering. Voice output needs FFmpeg with flite and libopus. It uses up to 1,100 characters and 90 seconds. Incoming voice transcription remains optional and separate.
6. Request `/daily` or set TELEGRAM_DAILY_UTC to a 24-hour UTC time such as `15:30`. The summary covers missions updated in the previous 24 hours, waiting IDs and open tasks. The first active poll after the configured time sends the report once per UTC date. Leave it blank to disable scheduled reports.

## Visual desktop · #516–525

The liquid core, wallpaper, 3D agent view, resource rings, status pill, face settings, launch animation, mission replay, theme gallery and desktop are available from Mission control and Venom OS. Replay displays up to 160 stored events per mission. It never submits work. Themes and launch settings are local to the browser origin and may differ if you change ports.


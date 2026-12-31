# Release checks for 1.3

The [feature inventory](../FEATURES.md) maps numbers to executable behavior. An Included entry has a local implementation. An Optional entry needs software, a configured provider, a device or a browser capability. These labels describe implementation scope. A feature can depend on a service that was unavailable for testing.

## Reproducing the checks

Use an extracted copy, Python 3.11 or newer, SQLite, Git and FFmpeg. For the expanded Python and browser tests, install the desktop extras with `python setup_local.py --extras --browser`, then activate the virtual environment. `QA_CHROMIUM` can point to a compatible browser executable.

| Check | Coverage |
| --- | --- |
| `python -m unittest discover -s tests -v` | 84 tests. Store and scheduler, model fixtures, verification, privacy, workflow recovery, encrypted restore, Git, source changes, documents, image and video tools, companion HTTP, Telegram signatures and approvals. Optional checks skip without the corresponding software. |
| `python tests/browser_smoke.py` | Core dashboard, file history, scheduling, memory, role creation, task board and desktop and mobile widths. |
| `python tests/dive_smoke.py` | Screen capture using a generated stream, masking, marker controls, Vision draft, guided text edits, undo, consent and error recovery. |
| `python tests/studio_smoke.py` | Wheel, dry run, approval, staged output, code preview, mock HTTP response, shopping list, notes, keys, canvas, snapshot, storyboard, lock, launch shortcut and all ten sections at 360 pixels. |
| `python tests/extension_smoke.py` | Injected VenomDive scripts on a local fixture. Recorded actions, reviewed forms, translation, ghost preview, teaching and changed labels, XLSX, tab profiles, cross-tab orchestration and session restoration. Browser extension APIs are simulated. |
| `python tests/companion_smoke.py` | Two browser clients using the companion HTTP server and a local worker. Mission, result, handoff, clipboard and canvas. |
| `python tests/os_smoke.py` | Desktop and 360 px dock apps, file revisions, isolated mobile preview, QR display, replay, themes, agent roles and simulated tab capture. |
| `python rebuild.py` | Recompile the dashboard inventory and FEATURES.md from the 525 ordered entries in docs/map.txt. |

For the extra QR decode test install zxing-cpp in the test environment. The QR tests use a generated invitation and a loopback HTTP service. Voice rendering uses FFmpeg with flite and libopus. Telegram message and attachment delivery are mocked. The version matrix uses local package metadata. GPU readings depend on suitable hardware.

The release checks used Linux, Python 3.12 and headless Chromium. The native Android client was compiled for API level 35 with a minimum API of 26. The APK passed the Android platform tooling's v2 and v3 signature checks. The preview key was temporary.

## Verification limits

No physical Android, native desktop session, Bluetooth peripheral or live Telegram bot was used. The chat providers, website responses and Telegram callbacks in the automated tests are fixtures. Tests check the calling behavior and output handling. They cannot establish model accuracy, service availability or third-party compatibility.

The Docker scripts were syntax checked. The desktop image was not launched. Microphone input, local speech weights, optional segmentation weights, operating system keyring, actual browser extension installation, hosted model providers and deployment behind a real HTTPS endpoint need testing in their target environment. No paid service was activated or deployed.

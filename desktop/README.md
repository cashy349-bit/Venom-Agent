# Desktop launchers

Keep the full extracted folder together. The launchers start the Python runtime and open the local dashboard in your normal browser. Python 3.10 or later with SQLite must be available. No standalone Python installation is bundled.

## Windows x64

Venom-Agent.exe is a console launcher. The Python entry point is windows_main.py. The launcher uses the standard x64 distlib stub distributed with pip 26.3. The included LICENSE-distlib.txt applies to that component. To rebuild from the project root using Python with pip installed, run `python desktop/build_windows.py`. If python.exe is unavailable on PATH, use Start-Windows.bat or `py -3 run.py`. For an existing virtual environment the batch file can start its Python directly.

## macOS

The Finder launcher is an application bundle. Its readable shell entry point lives in Venom-Agent.app/Contents/MacOS/VenomAgent. It opens Start-Mac.command in Terminal. For the metadata and icon, run `python3 desktop/build_macos.py` with Inkscape on PATH. The source mark is ui/venom.svg. If a desktop policy or a moved bundle stops the launcher, open Terminal in the project folder and run `python3 run.py`.

## Linux and Termux

Start-Linux.sh and Start-Termux.sh are shell launchers. Start-Android.sh enables the local companion listener in addition to the dashboard. The default companion port is 8791. Choose a different port for a single run with `COMPANION_PORT=8792 bash Start-Android.sh`, then enter the same port in the app.

The launchers for Windows and macOS are unsigned. The Windows Python entry point and the shell startup paths were checked on Linux. Native Windows and Finder execution still need testing on their respective systems.

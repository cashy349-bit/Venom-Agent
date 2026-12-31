"""Build the unsigned Windows x64 Python launcher using pip's vendored distlib."""

import io
import zipfile
from pathlib import Path
from pip._vendor import distlib

desktop = Path(__file__).resolve().parent
stub = Path(distlib.__file__).with_name("t64.exe").read_bytes()
buffer = io.BytesIO()
with zipfile.ZipFile(buffer, "w") as package:
    entry = zipfile.ZipInfo("__main__.py", date_time=(2026, 12, 31, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    package.writestr(entry, (desktop / "windows_main.py").read_bytes())
output = desktop.parent / "Venom-Agent.exe"
output.write_bytes(stub + b"#!/usr/bin/env python.exe\n" + buffer.getvalue())
print(output.name)

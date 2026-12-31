"""Package the existing vector mark and Finder launcher. Requires Inkscape."""

from pathlib import Path
import plistlib
import struct
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
app = root / "Venom-Agent.app" / "Contents"
entry = app / "MacOS" / "VenomAgent"
entry.chmod(0o755)
(app / "Resources").mkdir(exist_ok=True)
data = bytearray()
with tempfile.TemporaryDirectory() as folder:
    for kind, size in [(b"ic07", 128), (b"ic08", 256), (b"ic09", 512), (b"ic10", 1024)]:
        png = Path(folder) / f"venom-{size}.png"
        subprocess.run(
            [
                "inkscape",
                str(root / "ui" / "venom.svg"),
                "--export-type=png",
                "--export-area=0:-1:48:47",
                f"--export-width={size}",
                f"--export-filename={png}",
            ],
            check=True,
        )
        blob = png.read_bytes()
        assert struct.unpack_from(">II", blob, 16) == (size, size)
        data.extend(struct.pack(">4sI", kind, len(blob) + 8) + blob)
(app / "Resources" / "Venom.icns").write_bytes(
    struct.pack(">4sI", b"icns", len(data) + 8) + data
)
(app / "Info.plist").write_bytes(
    plistlib.dumps(
        dict(
            CFBundleName="Venom Agent",
            CFBundleDisplayName="Venom Agent",
            CFBundleIdentifier="io.venom.agent.launcher",
            CFBundleExecutable="VenomAgent",
            CFBundlePackageType="APPL",
            CFBundleShortVersionString="1.3.0",
            CFBundleVersion="13",
            CFBundleIconFile="Venom.icns",
            CFBundleInfoDictionaryVersion="6.0",
            NSHighResolutionCapable=True,
        )
    )
)
print(app.parent.name)

"""Optional, explicit workstation features. Dependencies load only on request."""

import io
import csv
import shutil
import json
import subprocess
import tempfile
import os
import re
from pathlib import Path
from . import config as c
from .tools import tool, extract, summary


def bitmap(f):
    from PIL import Image, ImageOps

    src = Image.open(io.BytesIO(f["data"]))
    if src.width * src.height > 20000000:
        raise ValueError("Use an image under 20 megapixels.")
    return ImageOps.exif_transpose(src).convert("RGB")


def save_image(ctx, image, name):
    b = io.BytesIO()
    image.save(b, "PNG")
    return "Saved " + ctx.output(name + ".png", b.getvalue())


@tool(
    "image",
    "Transform an image: grayscale, contrast, sharpen, thumbnail, or resize WIDTH",
    True,
    False,
)
def image(ctx, a):
    from PIL import ImageOps, ImageFilter

    src = bitmap(ctx.first())
    if a == "grayscale":
        src = ImageOps.grayscale(src)
    elif a == "contrast":
        src = ImageOps.autocontrast(src, cutoff=1)
    elif a == "sharpen":
        src = src.filter(ImageFilter.SHARPEN)
    elif a == "thumbnail":
        src.thumbnail((320, 320))
    elif a.startswith("resize "):
        size = max(1, min(4000, int(a[7:])))
        src.thumbnail((size, size))
    else:
        raise ValueError("Use grayscale, contrast, sharpen, thumbnail or resize WIDTH.")
    return save_image(ctx, src, "edited")


@tool(
    "visualdiff",
    "Compare two same-size screenshots, output a difference map",
    True,
    False,
)
def visualdiff(ctx, a):
    from PIL import ImageChops, ImageOps

    if len(ctx.files) != 2:
        raise ValueError("Attach two screenshots.")
    x, y = map(bitmap, ctx.files)
    if x.size != y.size:
        raise ValueError("Image dimensions differ.")
    diff = ImageChops.difference(x, y)
    mask = ImageChops.lighter(
        ImageChops.lighter(diff.getchannel(0), diff.getchannel(1)), diff.getchannel(2)
    )
    pct = 100 * (1 - sum(mask.histogram()[:11]) / (x.width * x.height))
    return f"{pct:.2f}% of pixels changed by more than 10 levels. " + save_image(
        ctx, ImageOps.autocontrast(diff), "difference"
    )


@tool("ocr", "Read an attached screenshot using local Tesseract", True, False)
def ocr(ctx, a):
    im = bitmap(ctx.first())
    b = io.BytesIO()
    im.save(b, format="PNG")
    if not shutil.which("tesseract"):
        raise ValueError("Install Tesseract and place it on PATH.")
    res = subprocess.run(
        ["tesseract", "stdin", "stdout"],
        input=b.getvalue(),
        capture_output=True,
        timeout=35,
        check=True,
    )
    return res.stdout.decode("utf-8", "replace").strip() or "No text detected."


@tool("tables", "Extract PDF tables as CSV files", True, False)
def tables(ctx, a):
    import pdfplumber

    names = []
    with pdfplumber.open(io.BytesIO(ctx.first()["data"])) as doc:
        for page in doc.pages[:12]:
            for t in page.extract_tables()[:3]:
                out = io.StringIO()
                csv.writer(out).writerows(t)
                names.append(ctx.output(f"table-{len(names)+1}.csv", out.getvalue()))
    return "\n".join(names) or "No tables detected."


@tool(
    "slides",
    "Make a PPTX from headings and paragraphs separated by blank lines",
    True,
    False,
)
def slides(ctx, a):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor

    out = Presentation()
    out.slide_width = Inches(13.333)
    for i, para in enumerate(re.split(r"\n\s*\n", ctx.text(a))[:24]):
        slide = out.slides.add_slide(out.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor(9, 20, 25)
        title, _, body = para.partition("\n")
        for txt, pos, size, color in [
            (f"VENOM     /     {i+1:02}", 0.54, 14, "73FDD0"),
            (title[:70], 1.35, 34, "FFFFFF"),
            (body[:540], 3, 19, "BECBD2"),
        ]:
            tf = slide.shapes.add_textbox(
                Inches(0.8), Inches(pos), Inches(11.7), Inches(7 - pos)
            ).text_frame
            tf.word_wrap = True
            tf.text = txt
            for par in tf.paragraphs:
                par.font.size = Pt(size)
                par.font.color.rgb = RGBColor.from_string(color)
    data = io.BytesIO()
    out.save(data)
    return "Saved " + ctx.output("slides.pptx", data.getvalue())


@tool(
    "convert",
    "Convert an attached document to txt or docx, or CSV to json",
    True,
    False,
)
def convert(ctx, a):
    body = extract(ctx.first())
    if a == "txt":
        data = body
    elif a == "docx":
        from docx import Document

        buf = io.BytesIO()
        doc = Document()
        doc.add_paragraph(body)
        doc.save(buf)
        data = buf.getvalue()
    elif a == "json":
        data = json.dumps(
            list(csv.DictReader(io.StringIO(body))), ensure_ascii=False, indent=2
        )
    else:
        raise ValueError("Choose txt, docx or json.")
    return "Saved " + ctx.output("converted." + a, data)


@tool(
    "media",
    "Create a muted MP4 preview or a contact sheet from attached video: clip or sheet",
    True,
    False,
)
def media(ctx, a):
    f = ctx.first()
    if a not in ("clip", "sheet") or not f["name"].lower().endswith(
        (".mp4", ".mov", ".webm", ".mkv")
    ):
        raise ValueError(
            "Use /media clip or /media sheet with an MP4, MOV, WebM or MKV."
        )
    if not shutil.which("ffmpeg"):
        raise ValueError("Install FFmpeg first.")
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "input"
        src.write_bytes(f["data"])
        dst = Path(folder) / ("preview.mp4" if a == "clip" else "frames.jpg")
        args = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-nostdin",
            "-protocol_whitelist",
            "file",
            "-format_whitelist",
            "mov,matroska,webm",
            "-i",
            str(src),
            "-an",
            "-sn",
            "-t",
            "12",
        ]
        args += (
            [
                "-vf",
                "scale=640:-2",
                "-c:v",
                "libx264",
                "-crf",
                "25",
                "-pix_fmt",
                "yuv420p",
            ]
            if a == "clip"
            else ["-vf", "fps=1,scale=240:-2,tile=4x3", "-frames:v", "1"]
        )
        subprocess.run(args + [str(dst)], capture_output=True, check=True, timeout=40)
        return "Saved " + ctx.output(dst.name, dst.read_bytes())


@tool(
    "test",
    "Run Python unittest discovery in a disposable offline Docker container",
    True,
    False,
)
def test(ctx, a):
    if c.env("ENABLE_DOCKER") != "1" or not shutil.which("docker"):
        raise ValueError(
            "Optional. Install Docker, pull python:3.12-slim, and set ENABLE_DOCKER=1."
        )
    ctx.first()
    with tempfile.TemporaryDirectory() as temp:
        for f in ctx.files:
            target = Path(temp) / f["name"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f["data"])
            target.chmod(0o644)
        os.chmod(temp, 0o755)
        name = "venom-test-" + os.urandom(6).hex()
        args = [
            "docker",
            "run",
            "--rm",
            "--name",
            name,
            "--pull=never",
            "--read-only",
            "--network=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=32",
            "--memory=192m",
            "--cpus=0.6",
            "--user=65534:65534",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=24m",
            "--mount",
            f"type=bind,source={temp},target=/work,readonly",
            "-w",
            "/work",
            "python:3.12-slim",
            "python",
            "-B",
            "-m",
            "unittest",
            "discover",
            "-v",
        ]
        try:
            proc = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
            )
            from threading import Timer

            timer = Timer(35, proc.kill)
            timer.start()
            try:
                body = proc.stdout.read(50000)
                if len(body) >= 50000:
                    proc.kill()
                proc.wait(timeout=3)
            finally:
                timer.cancel()
        finally:
            subprocess.run(
                ["docker", "rm", "-f", name], capture_output=True, timeout=10
            )
        text = body.decode("utf-8", "replace")
        ctx.log("Test output", text[-5000:])
        if proc.returncode or "Ran 0 tests" in text:
            raise ValueError("Test run did not pass. See test output in the timeline.")
        return text


@tool(
    "transcribe",
    "Transcribe attached audio with a local faster-whisper model",
    True,
    False,
)
def transcribe(ctx, a):
    from faster_whisper import WhisperModel

    model = WhisperModel(
        c.env("WHISPER_PATH") or "tiny",
        device="cpu",
        compute_type="int8",
        local_files_only=True,
    )
    segments, info = model.transcribe(io.BytesIO(ctx.first()["data"]), vad_filter=True)
    body = "\n".join(f"{seg.start:.1f}s · {seg.text}" for seg in segments)
    ctx.output("transcript.txt", body)
    return f"Language: {info.language}\n" + summary(body) + "\n\n" + body

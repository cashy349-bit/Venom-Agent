"""Local design, storyboard, media and screenshot workflows."""

import io, json, hashlib, math, textwrap, tempfile, subprocess, re, html, csv, random
from pathlib import Path
from . import config as c, plusdata as pd
from .tools import tool
from .extras import bitmap, save_image


def font(size, bold=False):
    from PIL import ImageFont

    return ImageFont.truetype(
        str(c.ROOT / "ui" / ("Inter_700Bold.ttf" if bold else "Inter_400Regular.ttf")),
        size,
    )


def colors(image):
    t = image.copy()
    t.thumbnail((256, 256))
    q = t.quantize(6).convert("RGB")
    return [
        "#%02x%02x%02x" % rgb for count, rgb in sorted(q.getcolors(256), reverse=True)
    ]


@tool(
    "palette",
    "Extract up to six dominant image colors and a numbered swatch sheet.",
    True,
    False,
)
def palette(ctx, a):
    from PIL import Image, ImageDraw

    vals = colors(bitmap(ctx.first()))
    w = 180
    im = Image.new("RGB", (len(vals) * w, 202), "#11171c")
    d = ImageDraw.Draw(im)
    for i, v in enumerate(vals):
        d.rectangle((i * w, 0, i * w + w, 148), v)
        d.text((i * w + 15, 160), v, fill="white", font=font(19, True))
    return "  ".join(vals) + "\n" + save_image(ctx, im, "palette")


def identity(name):
    h = hashlib.sha256(name.strip().casefold().encode()).digest()
    import colorsys

    return {
        "name": name,
        "accent": "#%02x%02x%02x"
        % tuple(round(255 * x) for x in colorsys.hsv_to_rgb(h[0] / 256, 0.62, 0.99)),
        "eyes": h[1] % 3,
        "crest": h[2] % 3,
        "visor": h[3] % 2,
    }


@tool(
    "brand",
    "Create a logo, typography sample and color specification from a brand name.",
    True,
    False,
)
def brand(ctx, a):
    from PIL import Image, ImageDraw

    name = a[:48].strip() or "Venom"
    spec = identity(name)
    accent = spec["accent"]
    art = Image.new("RGB", (1240, 610), "#0b121b")
    d = ImageDraw.Draw(art)
    points = [
        (98, 154),
        (190, 195),
        (246, 92),
        (286, 185),
        (388, 146),
        (287, 365),
        (200, 365),
    ]
    logo = Image.new("RGBA", (480, 480))
    ld = ImageDraw.Draw(logo)
    ld.polygon(points, fill=accent)
    ld.text(
        (239, 262), name[0].upper(), font=font(96, True), fill="#0b121b", anchor="mm"
    )
    art.paste(logo, (0, 0), logo)
    d.text((444, 178), "IDENTITY   /   01", font=font(18, True), fill=accent)
    d.text(
        (444, 234),
        name,
        font=font(max(19, min(84, 1240 // max(1, len(name)))), True),
        fill="white",
    )
    d.text((444, 333), "Inter   Regular + Bold", font=font(28), fill="#acc2ce")
    for i, x in enumerate([accent, "#0b121b", "#e7fbf8"]):
        d.rounded_rectangle(
            (64 + i * 396, 461, 434 + i * 396, 548), 14, x, outline="#365060"
        )
        d.text(
            (89 + i * 396, 488),
            x,
            font=font(24, True),
            fill="white" if i == 1 else "#0b121b",
        )
    ctx.output(
        "brand.json",
        json.dumps(
            {**spec, "font": "Inter", "ink": "#0b121b", "paper": "#e7fbf8"}, indent=2
        ),
    )
    return save_image(ctx, logo, "mark") + "\n" + save_image(ctx, art, "identity")


def hero(d, cx, cy, s, ident):
    def rect(l, t, r, b, color):
        d.rounded_rectangle(
            (cx + l * s, cy + t * s, cx + r * s, cy + b * s),
            max(2, int(9 * s)),
            fill=color,
        )

    col = ident["accent"]
    crest = ident["crest"]
    ink = "#091929"
    rect(-24, 6, 24, 55, col)
    rect(-34, 13, -24, 50, col)
    rect(24, 13, 34, 50, col)
    for x in [-15, 7]:
        rect(x, 50, x + 9, 73, col)
    d.line(
        (cx, cy - 18 * s, cx + (crest - 1) * 15 * s, cy - 49 * s),
        fill=col,
        width=max(2, int(s * 3)),
    )
    rect(-5 + (crest - 1) * 15, -53, 5 + (crest - 1) * 15, -44, col)
    rect(-34, -39, 34, 7, col)
    rect(-29, -33, 29, 1, ink)
    if ident["visor"]:
        rect(-20, -20, 20, -14, col)
    else:
        for x in [-16, 11]:
            rect(x, -22, x + 5, -14 + ident["eyes"] * 2, col)
    rect(-9, 23, 9, 32, ink)


@tool(
    "storyboard",
    "Use Character | first scene | next scene. Produces numbered panels and a reusable character card.",
    True,
    False,
)
def storyboard(ctx, a):
    from PIL import Image, ImageDraw

    name, *scenes = [s.strip() for s in a.split("|") if s.strip()]
    if not scenes:
        scenes = [
            "Wide establishing shot",
            "Approach the destination",
            "Close-up at the turning point",
            "Departure",
        ]
    if len(scenes) > 10:
        raise ValueError("Use at most ten beats.")
    profile = identity(name[:50])
    pages = Image.new("RGB", (1320, 60 + 420 * math.ceil(len(scenes) / 2)), "#080f19")
    d = ImageDraw.Draw(pages)
    d.text(
        (28, 14),
        name[:50] + "   /   STORYBOARD",
        font=font(21, True),
        fill=profile["accent"],
    )
    plan = []
    for i, desc in enumerate(scenes):
        lower = desc.lower()
        shot = (
            "Close"
            if re.search("close|face|reveal|detail", lower)
            else (
                "Wide"
                if re.search("wide|sky|city|arriv|establish", lower) or not i
                else "Medium"
            )
        )
        right = "left" in lower or ("right" not in lower and i % 2 == 1)
        x = 404 if right else 209
        if shot == "Close":
            x = 315
        light = (
            "#352647"
            if re.search("night|moon|storm", lower)
            else "#1c5057" if i % 2 == 0 else "#403744"
        )
        panel = Image.new("RGB", (626, 292), light)
        dp = ImageDraw.Draw(panel)
        center = 135 if right else 491
        dp.ellipse((center - 53, 36, center + 53, 142), fill="#ffbb89")
        rng = random.Random(i + 34)
        for j in range(23):
            h = rng.randrange(64, 153)
            dp.rectangle(
                (j * 30, 264 - h, j * 30 + 32, 265), fill=("#153442", "#172d3c")[j % 2]
            )
        dp.polygon([(0, 231), (620, 199), (630, 300), (0, 300)], "#0d212e")
        hero(
            dp,
            x,
            147 if shot == "Close" else 164,
            {"Close": 3.4, "Wide": 0.82, "Medium": 1.45}[shot],
            profile,
        )
        dp.rounded_rectangle((15, 14, 137, 48), 10, fill="#09131e")
        dp.text((25, 22), f"{i+1:02}  {shot}", font=font(15, True), fill="white")
        px = 24 + i % 2 * 650
        py = 65 + i // 2 * 420
        pages.paste(panel, (px, py))
        d.multiline_text(
            (px + 5, py + 308),
            "\n".join(textwrap.wrap(desc, 49)[:3]),
            font=font(20),
            fill="white",
            spacing=4,
        )
        plan.append(
            dict(
                beat=desc,
                framing=shot,
                subjectX=x / 626,
                looks="left" if right else "right",
            )
        )
    ctx.output(
        "shots.json", json.dumps({"character": profile, "scenes": plan}, indent=2)
    )
    return save_image(ctx, pages, "storyboard")


@tool(
    "thumbnail",
    "Compose a 1280 × 720 cover from an image and a title using the quieter side for text.",
    True,
    False,
)
def thumbnail(ctx, a):
    from PIL import Image, ImageOps, ImageDraw, ImageStat

    im = ImageOps.fit(bitmap(ctx.first()), (1280, 720))
    side = min(
        [0, 640],
        key=lambda x: ImageStat.Stat(im.crop((x, 0, x + 640, 720)).convert("L")).stddev[
            0
        ],
    )
    shade = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(shade)
    for i in range(1280):
        alpha = max(0, int(220 - (i if side == 0 else 1279 - i) * 0.23))
        d.line((i, 0, i, 720), fill=(3, 9, 19, alpha))
    im = Image.alpha_composite(im.convert("RGBA"), shade).convert("RGB")
    d = ImageDraw.Draw(im)
    title = "\n".join(textwrap.wrap(a[:85] or "Untitled", 15)[:5])
    x = 60 + side
    d.rectangle((x, 97, x + 95, 110), fill="#71f4c1")
    d.multiline_text((x, 147), title, font=font(62, True), fill="white", spacing=11)
    return save_image(ctx, im, "thumbnail")


@tool(
    "cutout",
    "Remove the edge-connected backdrop. Supply a tolerance from 1 to 140 or use ai with rembg.",
    True,
    False,
)
def cutout(ctx, a):
    from PIL import Image, ImageDraw, ImageChops

    im = bitmap(ctx.first())
    if a == "ai":
        from rembg import remove

        im = remove(im)
    else:
        t = int(pd.finite(a or 44, 1, 140))
        im.thumbnail((1500, 1500))
        w, h = im.size
        im = im.convert("RGBA")
        for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
            if im.getpixel(xy)[3]:
                ImageDraw.floodfill(im, xy, (0, 0, 0, 0), thresh=t)
    return save_image(ctx, im, "cutout")


@tool(
    "scan",
    "Scan a photographed page. Auto contrast or four corners as JSON [[x,y],...] clockwise from top left.",
    True,
    False,
)
def scan(ctx, a):
    from PIL import Image, ImageOps, ImageFilter

    im = bitmap(ctx.first())
    if a:
        pts = json.loads(a)
        if len(pts) != 4:
            raise ValueError("Mark four corners.")
        im = im.transform(
            (1240, 1754),
            Image.Transform.QUAD,
            tuple(i for p in [pts[0], pts[3], pts[2], pts[1]] for i in p),
            Image.Resampling.BICUBIC,
        )
    im = ImageOps.autocontrast(im.convert("L"), cutoff=2).filter(ImageFilter.SHARPEN)
    return save_image(ctx, im, "scan")


@tool(
    "infographic",
    "Create a self-contained interactive bar chart from a two-column CSV. Click any row for details.",
    True,
    False,
)
def infographic(ctx, a):
    data = list(csv.reader(io.StringIO(ctx.first()["data"].decode("utf-8-sig"))))
    bars = [(x[0], pd.finite(x[1], 0, 1e15)) for x in data[1:101]]
    if not bars:
        raise ValueError("Attach label,value rows with a header.")
    high = max(v for k, v in bars) or 1
    total = sum(v for k, v in bars) or 1
    doc = (
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>body{background:#091218;color:#e6faff;font:17px system-ui;max-width:780px;margin:6vw auto;padding:0 22px}details{padding:14px;border-bottom:1px solid #234;font-variant-numeric:tabular-nums}summary{cursor:pointer}b{float:right}i{display:block;background:linear-gradient(90deg,#45cfb1,#9cfbad);height:13px;border-radius:5px;margin:8px 0}</style><h1>'
        + html.escape(a or data[0][1])
        + "</h1>"
    )
    for i, (label, v) in enumerate(bars):
        doc += f'<details><summary><b>{v:,}</b>{html.escape(label)}<i style="width:{100*v/high:.3f}%"></i></summary>Row {i+2} · {100*v/total:.2f}% of displayed total</details>'
    return "Open " + ctx.output("chart.html", doc)


def srt(segments):
    def clock(t):
        s, ms = divmod(round(t * 1000), 1000)
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    return "\n\n".join(
        f"{i}\n{clock(x.start)} --> {clock(x.end)}\n{x.text.strip()}"
        for i, x in enumerate(segments, 1)
    )


@tool(
    "captions",
    "Transcribe an audio or video attachment to timed SRT with a locally installed faster-whisper model.",
    True,
    False,
)
def captions(ctx, a):
    from faster_whisper import WhisperModel

    model = WhisperModel(
        c.env("WHISPER_PATH") or "tiny",
        device="cpu",
        compute_type="int8",
        local_files_only=True,
    )
    seq, lang = model.transcribe(io.BytesIO(ctx.first()["data"]), vad_filter=True)
    body = srt(seq)
    if not body:
        raise ValueError("No speech detected.")
    return (
        "Timed subtitle file · " + ctx.output("captions.srt", body) + "\n" + body[:1600]
    )


@tool(
    "scenes",
    "Detect video cuts with FFmpeg. Optional threshold between 0.01 and 0.99.",
    True,
    False,
)
def scenes(ctx, a):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "input"
        f.write_bytes(ctx.first()["data"])
        v = pd.finite(a or 0.27, 0.01, 0.99)
        proc = subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-protocol_whitelist",
                "file",
                "-format_whitelist",
                "mov,matroska,webm,avi,mpeg,mpegvideo,gif,mp4",
                "-i",
                str(f),
                "-an",
                "-vf",
                f"scale=320:-2,select='gt(scene,{v})',showinfo",
                "-t",
                "600",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            timeout=65,
        )
        if proc.returncode:
            raise ValueError("Unable to decode the supplied video with FFmpeg.")
        times = [0.0] + [
            float(t)
            for t in re.findall(
                r"pts_time:([\d.]+)", proc.stderr.decode(errors="replace")
            )
        ]
        ctx.output(
            "cuts.csv",
            "scene,start_seconds\n"
            + "\n".join(f"{i},{v}" for i, v in enumerate(times, 1)),
        )
        return "Scene starts (seconds) · " + ", ".join(map(str, times))


@tool(
    "regression",
    "Compare two screenshots. Fail when the percentage of changed pixels exceeds the given percentage.",
    True,
    False,
)
def regression(ctx, a):
    from .extras import visualdiff

    out = visualdiff(ctx, "")
    ctx.log("Pixel difference", out)
    if float(out.split("%")[0]) > pd.finite(a or 1, 0, 100):
        raise ValueError("Visual regression · " + out)
    return "Visual test passed · " + out

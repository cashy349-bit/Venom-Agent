"""Opt-in desktop tray and two fixed launch bindings."""

import threading, webbrowser
from . import config


def setup(link, stop):
    def launch(*_):
        webbrowser.open(link)

    def dive(*_):
        webbrowser.open(link.replace("/#", "/?dive=1#"))

    def keys():
        from pynput.keyboard import GlobalHotKeys

        with GlobalHotKeys({"<ctrl>+<alt>+v": launch, "<ctrl>+<alt>+d": dive}):
            stop.wait()

    def tray():
        from PIL import Image, ImageDraw
        from pystray import Icon, Menu, MenuItem

        img = Image.new("RGBA", (128, 128), (8, 19, 24, 255))
        ImageDraw.Draw(img).polygon(
            [(12, 16), (44, 28), (64, 74), (84, 28), (116, 16), (64, 117)],
            fill="#64fbbd",
        )
        icon = Icon(
            "venom-agent",
            img,
            "Venom Agent",
            Menu(
                MenuItem("Open dashboard", launch, default=True),
                MenuItem("Open VenomDive", dive),
                MenuItem("Hide tray", lambda icon, item: icon.stop()),
            ),
        )

        def cleanup():
            stop.wait()
            icon.stop()

        threading.Thread(target=cleanup, daemon=True).start()
        icon.run()

    def run(name, fn):
        try:
            fn()
        except Exception as exc:
            print(
                f"{name} unavailable on this desktop ({type(exc).__name__}). Check setup and OS permissions."
            )

    for name, fn in [("TRAY", tray), ("GLOBAL_KEYS", keys)]:
        if config.env(name) == "1":
            threading.Thread(target=run, args=(name, fn), daemon=True).start()

#!/usr/bin/env python3
"""Resize gorilla.png to 25% and rotate CCW by 90 degrees. Overwrites in place."""

import os

from PIL import Image

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
PATH = os.path.join(ASSETS_DIR, "gorilla.png")
SCALE = 0.25


def main():
    if not os.path.exists(PATH):
        print("skip gorilla.png (not found)")
        return
    try:
        img = Image.open(PATH).convert("RGBA")
    except Exception as e:
        print(f"skip gorilla.png: {e}")
        return
    w, h = img.size
    nw, nh = max(1, int(w * SCALE)), max(1, int(h * SCALE))
    out = img.resize((nw, nh), Image.LANCZOS)
    out = out.rotate(90, expand=True)  # 90° counter-clockwise
    out.save(PATH)
    fw, fh = out.size
    print(f"ok gorilla.png: {w}x{h} -> resize {nw}x{nh} -> rotate {fw}x{fh}")


if __name__ == "__main__":
    main()

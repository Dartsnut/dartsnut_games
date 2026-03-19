#!/usr/bin/env python3
"""Resize grandma.png and grandpa.png to 25%. Overwrites in place."""

import os

from PIL import Image

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
SCALE = 0.25
FILES = ("grandma.png", "grandpa.png")


def main():
    for filename in FILES:
        path = os.path.join(ASSETS_DIR, filename)
        if not os.path.exists(path):
            print(f"skip {filename} (not found)")
            continue
        try:
            img = Image.open(path).convert("RGBA")
        except Exception as e:
            print(f"skip {filename}: {e}")
            continue
        w, h = img.size
        nw, nh = max(1, int(w * SCALE)), max(1, int(h * SCALE))
        out = img.resize((nw, nh), Image.LANCZOS)
        out.save(path)
        print(f"ok {filename}: {w}x{h} -> {nw}x{nh}")


if __name__ == "__main__":
    main()

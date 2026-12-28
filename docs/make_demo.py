"""Rebuild the README images: uv run python -m docs.make_demo"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from stereogram import load_depth_map, render_stereogram

DOCS = Path(__file__).resolve().parent
WIDTH, HEIGHT = 600, 360


def main() -> None:
    depth = Image.new("L", (WIDTH, HEIGHT), 255)
    draw = ImageDraw.Draw(depth)
    draw.ellipse((170, 50, 430, 310), fill=0)
    draw.ellipse((220, 100, 380, 260), fill=255)
    draw.rectangle((265, 145, 335, 215), fill=0)
    depth.save(DOCS / "demo-depth.png")

    rng = np.random.default_rng(7)
    texture = Image.fromarray(rng.integers(0, 256, (HEIGHT, WIDTH, 3), dtype=np.uint8))
    stereogram = render_stereogram(load_depth_map(DOCS / "demo-depth.png"), texture)
    stereogram.save(DOCS / "demo-stereogram.png")


if __name__ == "__main__":
    main()

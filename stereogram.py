"""Single-image stereograms from a depth map and a texture, kept free of tkinter."""

from pathlib import Path

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageOps

DepthMap = npt.NDArray[np.uint8]


def render_stereogram(
    depth_map: DepthMap,
    texture: Image.Image,
    pattern_width: int = 80,
    depth_strength: int = 20,
) -> Image.Image:
    h, w = depth_map.shape
    texture = texture.resize((w, h), Image.Resampling.LANCZOS)
    pixels = np.array(texture.convert("RGB"))
    # A pixel with no partner to its left keeps its own texture colour.
    sgram = pixels.copy()
    for y in range(h):
        indices = np.arange(w)
        for x in range(pattern_width, w):
            z = int(depth_strength * (1.0 - depth_map[y, x] / 255.0))
            left = x - pattern_width
            if left - z >= 0:
                indices[x] = indices[left - z]
        sgram[y, :pattern_width] = pixels[y, :pattern_width]
        for x in range(pattern_width, w):
            sgram[y, x] = sgram[y, indices[x]]
    return Image.fromarray(sgram)


def load_depth_map(path: Path, max_dim: int = 600) -> DepthMap:
    img = ImageOps.grayscale(Image.open(path))
    scale = min(1.0, max_dim / max(img.size))
    if scale < 1.0:
        size = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
        img = img.resize(size, Image.Resampling.LANCZOS)
    depth = np.array(img)
    # The GUI asks for black shapes on white; flip those so the shape comes forward.
    if np.mean(depth) > 200:
        depth = 255 - depth
    return depth


def load_texture(path: Path) -> Image.Image:
    return Image.open(path).convert("RGB")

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
    """Bright pixels in the depth map come forward, dark ones recede.

    Each pixel copies the colour of the pixel `pattern_width + shift` to its left, where
    the shift grows from 0 (white) to `depth_strength` (black). The eyes fuse those pairs,
    and the varying gap is read as depth.
    """
    h, w = depth_map.shape
    pixels = np.array(texture.convert("RGB").resize((w, h), Image.Resampling.LANCZOS))
    shift = (depth_strength * (1.0 - depth_map / 255.0)).astype(np.intp)
    rows = np.arange(h)
    # source[y, x] is the column whose texture colour pixel (y, x) shows. Columns are
    # resolved left to right, so the partner's source is already final when x reads it.
    # The loop runs over columns only; each step handles every row at once.
    source = np.tile(np.arange(w), (h, 1))
    for x in range(pattern_width, w):
        partner = x - pattern_width - shift[:, x]
        linked = partner >= 0
        source[linked, x] = source[rows[linked], partner[linked]]
    return Image.fromarray(np.take_along_axis(pixels, source[:, :, np.newaxis], axis=1))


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

from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest
from PIL import Image

from stereogram import load_depth_map, load_texture, render_stereogram


def noise_texture(width: int, height: int, seed: int = 0) -> Image.Image:
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(30, 256, (height, width, 3), dtype=np.uint8))


def test_output_has_the_depth_map_size_whatever_the_texture_size() -> None:
    depth = np.full((40, 150), 128, dtype=np.uint8)
    out = render_stereogram(depth, noise_texture(64, 64), pattern_width=50, depth_strength=10)
    assert out.size == (150, 40)
    assert out.mode == "RGB"


@pytest.mark.parametrize("level", [0, 128, 255])
def test_flat_depth_repeats_every_pattern_width_plus_shift(level: int) -> None:
    pattern_width, depth_strength = 60, 20
    depth = np.full((30, 300), level, dtype=np.uint8)
    out = np.array(render_stereogram(depth, noise_texture(300, 30), pattern_width, depth_strength))
    period = pattern_width + int(depth_strength * (1.0 - level / 255.0))
    assert np.array_equal(out[:, period:], out[:, :-period])


def test_a_raised_shape_repeats_at_a_shorter_period_inside_it() -> None:
    pattern_width, depth_strength = 60, 20
    depth = np.zeros((60, 300), dtype=np.uint8)
    depth[20:40, 150:220] = 255
    out = np.array(render_stereogram(depth, noise_texture(300, 60), pattern_width, depth_strength))
    background_row, shape_row, x = out[5], out[30], 200
    assert np.array_equal(background_row[x], background_row[x - pattern_width - depth_strength])
    assert np.array_equal(shape_row[x], shape_row[x - pattern_width])


def test_black_shapes_on_white_are_inverted_so_the_shape_is_bright(tmp_path: Path) -> None:
    img = Image.new("L", (100, 100), 255)
    img.paste(0, (40, 40, 60, 60))
    img.save(tmp_path / "depth.png")
    depth = load_depth_map(tmp_path / "depth.png")
    assert depth[0, 0] == 0
    assert depth[50, 50] == 255


def test_texture_loads_as_rgb_from_a_palette_png(tmp_path: Path) -> None:
    noise_texture(32, 16).convert("P").save(tmp_path / "texture.png")
    assert load_texture(tmp_path / "texture.png").mode == "RGB"


def test_a_file_that_is_not_an_image_raises(tmp_path: Path) -> None:
    path = tmp_path / "notes.png"
    path.write_text("not an image", encoding="utf-8")
    with pytest.raises(OSError):
        load_depth_map(path)


def test_regression_far_areas_have_no_black_bands() -> None:
    # Pixels with no partner to their left were never written and stayed black, so a
    # far background showed a black band after the first pattern strip.
    depth = np.zeros((50, 300), dtype=np.uint8)
    out = np.array(render_stereogram(depth, noise_texture(300, 50), 80, 20))
    assert not (out == 0).all(axis=2).any()


@pytest.mark.parametrize(
    ("size", "expected_shape"),
    [((1200, 300), (150, 600)), ((300, 1200), (600, 150)), ((900, 900), (600, 600))],
)
def test_regression_large_depth_maps_keep_their_aspect_ratio(
    tmp_path: Path, size: tuple[int, int], expected_shape: tuple[int, int]
) -> None:
    # Tall images were cut to 600 rows but kept their full width, which squashed them.
    Image.new("L", size, 0).save(tmp_path / "depth.png")
    assert load_depth_map(tmp_path / "depth.png", max_dim=600).shape == expected_shape


def test_small_depth_maps_are_not_enlarged(tmp_path: Path) -> None:
    Image.new("L", (200, 100), 0).save(tmp_path / "depth.png")
    assert load_depth_map(tmp_path / "depth.png", max_dim=600).shape == (100, 200)


def render_one_row_at_a_time(
    depth: npt.NDArray[np.uint8], pixels: npt.NDArray[np.uint8], pattern_width: int, strength: int
) -> npt.NDArray[np.uint8]:
    """The textbook per-pixel algorithm, kept as an oracle for the vectorised one."""
    h, w = depth.shape
    out = pixels.copy()
    for y in range(h):
        source = list(range(w))
        for x in range(pattern_width, w):
            partner = x - pattern_width - int(strength * (1.0 - depth[y, x] / 255.0))
            if partner >= 0:
                source[x] = source[partner]
        out[y] = pixels[y, source]
    return out


@pytest.mark.parametrize("seed", range(5))
def test_matches_the_per_pixel_algorithm_on_random_depth(seed: int) -> None:
    rng = np.random.default_rng(seed)
    h, w = int(rng.integers(1, 40)), int(rng.integers(1, 250))
    pattern_width, strength = int(rng.integers(1, 90)), int(rng.integers(0, 40))
    depth = rng.integers(0, 256, (h, w), dtype=np.uint8)
    texture = noise_texture(w, h, seed)
    out = np.array(render_stereogram(depth, texture, pattern_width, strength))
    expected = render_one_row_at_a_time(depth, np.array(texture), pattern_width, strength)
    assert np.array_equal(out, expected)


def test_an_image_narrower_than_the_pattern_is_just_the_texture() -> None:
    depth = np.zeros((10, 40), dtype=np.uint8)
    texture = noise_texture(40, 10)
    assert np.array_equal(np.array(render_stereogram(depth, texture, 80, 20)), np.array(texture))

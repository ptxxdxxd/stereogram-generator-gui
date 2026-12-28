# stereogram-generator-gui

A desktop app that turns a grayscale depth map and a texture into a single-image stereogram, the kind where a hidden shape appears when you look through the picture.

![The app with the demo depth map loaded](docs/screenshot.png)

| Depth map | Stereogram |
| --- | --- |
| ![Ring with a square inside, black on white](docs/demo-depth.png) | ![The stereogram built from it](docs/demo-stereogram.png) |

Both images are built by `docs/make_demo.py` with the app's default settings, and CI fails if they drift from what the code produces.

## Install

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer.

```sh
git clone https://github.com/ptxxdxxd/stereogram-generator-gui.git
cd stereogram-generator-gui
uv sync
uv run python stereogram_gui.py
```

The Python builds uv installs include Tk. A system Python on Linux may need its Tk package first (`python3-tk` on Debian and Ubuntu).

## Usage

1. Open a depth map: a black shape on a white background, any size. Larger than 600 px on its longer side, it is scaled down to 600.
2. Open a texture: any image. It is stretched to the depth map's size.
3. Move the sliders. The preview redraws on each change.
   - Pattern width is the distance in pixels between repeats. It has to be smaller than the distance between your eyes, measured on the screen.
   - Depth strength is how many pixels nearer and farther points differ by. Higher values give more depth and more distortion.
4. Save the result as a PNG at full size.

To see the shape, relax your eyes and look through the screen as if at a wall behind it, until the repeats line up.

## How it works

Every pixel takes the colour of the pixel `pattern_width + shift` to its left, where `shift` is `depth_strength` for black in the depth map and 0 for white. When each eye looks at one of a pair of matching pixels, the brain fuses them, and a smaller gap reads as a nearer point. Pixels in the first strip, and pixels whose partner would fall off the left edge, keep the texture's own colour. The image is resolved one column at a time, all rows at once, because each column depends on columns already finished to its left. A 600 x 600 image took 27 ms (median of 5 runs, Linux x86-64, Python 3.13), against 853 ms for the per-pixel loop it replaced.

Depth maps that are mostly white (mean brightness over 200 of 255) are inverted on load, so a black shape on white comes forward.

## Limitations

- Depth is whole pixels, so there are only `depth_strength + 1` depth levels. Slopes show as terraces.
- Pixels link to the left only, and points that one eye can see and the other cannot are not handled. That can leave artefacts at the edges of raised shapes.
- The automatic inversion is a guess based on overall brightness. A depth map that is mostly white because it is mostly near will come out inside out. There is no switch to turn it off.
- Only the leftmost pattern-width strip of the texture repeats across the image. The rest of the texture shows only where a pixel has no partner.
- Output is capped at 600 px on the longer side.
- Rendering runs on the interface thread. With the sizes allowed it is quick enough not to matter, but nothing stops a slow machine from lagging behind the sliders.
- Tested on Linux only. Windows and macOS are untested.
- Only the image code has tests. The window is checked by hand.

## Development

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run python -m docs.make_demo   # rebuild the README images
```

The tests check the stereogram against the per-pixel version of the algorithm on random depth maps, plus regression tests for two bugs in the first version: black bands in far areas and squashed tall images.

## License

MIT. See [LICENSE](LICENSE).

<!-- signature:start -->
```text
   .-------.
  /         \
 |  ()   ()  |
 |     ^     |
  \  |||||  /
   '-.___.-'
    PTisDEV
```
<!-- signature:end -->

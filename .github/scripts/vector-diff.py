"""Write a standalone SVG for each changed KiDiff layer or schematic sheet."""

import base64
import csv
from html import escape
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops


def changed(page):
    # KiDiff keeps skipped pages too. Its red/green comparison is gray on unchanged pages.
    with Image.open(page) as image:
        red, green, _ = image.convert("RGB").split()
        return ImageChops.difference(red, green).getbbox() is not None


def read_plot(cache, key, board, schematic):
    if schematic:
        source = cache / (board + key.removeprefix("Schematic_root") + ".svg")
    else:
        source = cache / (key + ".pdf")
    if not source.exists():  # Layer or sheet exists on only one revision.
        return None

    vector = (source.read_bytes() if schematic else
              subprocess.check_output(["pdftocairo", "-svg", str(source), "-"]))
    # The cache preview supplies only the page size and a tight initial camera frame.
    # All geometry displayed, including at the deepest zoom, comes from the vector plot.
    with Image.open(cache / (key + ".png")) as preview:
        bounds = ImageChops.invert(preview.convert("L")).getbbox()
        return vector, preview.width, preview.height, bounds


def write_thumbnail(path, comparison, bounds):
    # Downsample the finished KiDiff comparison, after old and new ink have been blended.
    with Image.open(comparison) as image:
        thumb = image.crop(bounds).convert("RGB")
        thumb.thumbnail((128, 128), Image.Resampling.LANCZOS)
        thumb.save(path)


def write_overlay(path, title, old, new):
    plots = [plot for plot in (old, new) if plot is not None]
    if not plots:
        raise ValueError(f"No source vector plots for {title}")
    width = max(plot[1] for plot in plots)
    height = max(plot[2] for plot in plots)
    bounds = [plot[3] for plot in plots if plot[3]] or [(0, 0, width, height)]
    x, y = min(b[0] for b in bounds), min(b[1] for b in bounds)
    w, h = max(b[2] for b in bounds) - x, max(b[3] for b in bounds) - y
    pad = max(w, h) * 0.025
    with path.open("w", encoding="utf-8") as svg:
        print(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
              f'viewBox="{x-pad:g} {y-pad:g} {w+2*pad:g} {h+2*pad:g}"><title>{escape(title)}</title>', file=svg)
        # Screen tints the monochrome ink. Darken gives KiDiff's (new, old, min) RGB
        # channels, including neutral gray where the same antialiased edges overlap.
        for plot, color in [(old, "red"), (new, "lime")]:
            if plot is None:
                continue
            data, pw, ph, _ = plot
            url = base64.b64encode(data).decode("ascii")
            print(f'<g style="isolation:isolate;mix-blend-mode:darken">'
                  f'<rect width="{pw}" height="{ph}" fill="white"/>'
                  f'<image width="{pw}" height="{ph}" preserveAspectRatio="none" '
                  f'xlink:href="data:image/svg+xml;base64,{url}"/>'
                  f'<rect width="{pw}" height="{ph}" fill="{color}" style="mix-blend-mode:screen"/></g>', file=svg)
        print("</svg>", file=svg)
    return x, y, x + w, y + h


def main(work, output, board):
    schematic = output.name == "sch"
    caches = [work / "cache" / revision for revision in ("base", "proposed")]
    names = {}
    if not schematic:
        for cache in caches:
            with (cache / "layers.csv").open(newline="", encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    name, alias = row["Layer name"], row["User name"]
                    names[int(row["Layer ID"])] = f"{name} ({alias})" if alias else name

    # KiDiff names its per-layer/sheet PNG after the cache key followed by a zero-based subpage.
    keys = [page.stem[len("diff-"):-1] for page in (work / "pages").glob("diff-*0.png") if changed(page)]
    if not keys and not (work / "pages/no-diff.png").exists():
        raise ValueError(f"Missing KiDiff pages for {output}")
    written = set()
    for number, key in enumerate(sorted(keys, key=None if schematic else layer_id), 1):
        title = (key.removeprefix("Schematic_root").lstrip("-") or "Root sheet") if schematic else names[layer_id(key)]
        old, new = (read_plot(cache, key, board, schematic) for cache in caches)
        path = output / f"page-{number:03}.svg"
        bounds = write_overlay(path, title, old, new)
        thumb_path = path.with_suffix(".png")
        write_thumbnail(thumb_path, work / "pages" / f"diff-{key}0.png", bounds)
        written.update((path, thumb_path))
    for stale in (set(output.glob("page-[0-9]*.svg")) | set(output.glob("page-[0-9]*.png"))) - written:
        stale.unlink()


def layer_id(key):
    # KiDiff appends _1 for true-scale plots when the board bounds changed.
    return int(key.split("_")[0])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])

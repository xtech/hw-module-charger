"""Embed the vector comparisons and gallery controls in a single Actions artifact."""

import base64
import gzip
from html import escape
from pathlib import Path
from xml.etree import ElementTree


def render_sections():
    plots = {}
    sections = [("pcb", "PCB with fills", "Layers"), ("pcb_no_fills", "PCB without fills", "Layers"),
                ("sch", "Schematic", "Sheets")]
    print('<div class="modes" role="radiogroup" aria-label="Diff view">')
    for key, title, _ in sections:
        checked = " checked" if key == "pcb" else ""
        print(f'<input type="radio" name="mode" id="mode-{key}" value="{key}"{checked}>'
              f'<label for="mode-{key}">{title}</label>')
    print('</div></header><main><aside>')
    for key, title, noun in sections:
        directory = Path("diff") / key
        if not directory.is_dir():
            raise SystemExit(f"Missing diff output: {directory}")
        pages = sorted(directory.glob("page-*.svg"))
        hidden = "" if key == "pcb" else " hidden"
        print(f'<section id="{key}"{hidden}><h2>{noun}<small>{len(pages)}</small></h2>'
              f'<div class="items" role="radiogroup" aria-label="{title}">')
        for number, path in enumerate(pages, 1):
            svg = path.read_bytes()
            root = ElementTree.fromstring(svg)
            label = escape(root.findtext("{http://www.w3.org/2000/svg}title"))
            box = escape(root.attrib["viewBox"])
            plot_id = f"{key}-{path.stem}"
            plots[plot_id] = gzip.compress(svg, compresslevel=5, mtime=0)
            thumbnail = base64.b64encode(path.with_suffix(".png").read_bytes()).decode("ascii")
            checked = " checked" if number == 1 else ""
            print(f'<label class="item"><input type="radio" name="page-{key}" data-box="{box}" data-plot="{plot_id}"{checked}>'
                  f'<img class="thumb" src="data:image/png;base64,{thumbnail}" alt=""><span>{label}</span>'
                  f'<small>{number:02}</small></label>')
        print('</div></section>')
    print('</aside>')
    return plots


if __name__ == "__main__":
    template = Path(__file__).with_name("diff-gallery.html").read_text(encoding="utf-8")
    start, rest = template.split("<!-- GALLERIES -->")
    viewer, end = rest.split("<!-- PLOTS -->")
    print(start)
    plots = render_sections()
    print(viewer)
    for plot_id, compressed in plots.items():
        data = base64.b64encode(compressed).decode("ascii")
        print(f'<script id="{plot_id}" type="application/octet-stream">{data}</script>')
    print(end)

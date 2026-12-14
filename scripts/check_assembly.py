"""Cross-check the KiBot assembly exports against KiCad's XML and board."""

import csv
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path


KIT = {
    "U14": "C3130", "U15": "C3130", "U16": "C3130", "U17": "C3130",
    "U74": "C356459", "U75": "C356459",
    "U2": "C100114", "U3": "C100114", "U72": "C20417889", "U73": "C20417886",
}
REQUIRED = {
    "TP1": "C49257", "TP3": "C49257", "U1": "C92717",
    "D3": "C22452", "J4": "C706895",
}


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def read_csv(name):
    parts = {}
    with Path(f"release/hw-charger_{name}.csv").open(newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            refs = row["Designator"].split(",")
            if name == "bom_manual":
                check(row["Quantity"] == str(len(refs)), f"Wrong kit quantity for {refs}")
            if name == "cpl_jlc":
                check(len(refs) == 1, f"Multiple parts at one placement {refs}")
            for ref in refs:
                check(ref and ref not in parts, f"Missing or duplicate reference {ref!r} in {name}")
                parts[ref] = row
    return parts


def read_board():
    # KiCad 10 writes each footprint and its properties at fixed nesting levels.
    text = Path("hw-charger.kicad_pcb").read_text(encoding="utf-8")
    footprints = {}
    for package, body in re.findall(r'(?ms)^\t\(footprint "([^"]+)"\n(.+?)^\t\)$', text):
        fields = dict(re.findall(r'^\t\t\(property "([^"]+)" "([^"]*)"', body, re.M))
        ref = fields["Reference"]
        if re.search(r'^\t\t\(attr .*\bboard_only\b', body, re.M):
            continue
        check(ref not in footprints, f"Duplicate footprint {ref}")
        footprints[ref] = (package, body, fields)
    return footprints


# JLC top-side orientation relative to the KiCad footprint, in degrees.
# These cover the explicit FT offsets and the SOT-23 rule for U1.
JLC_ROTATION = {
    "C5383105": 90, "C706895": 90, "C2910525": 180, "C157991": 180,
    "C92717": 180, "C19272232": -90,
}
# Body centre relative to pin span in unrotated KiCad coordinates.
# See ASSEMBLY.md for drawing dimensions and the J19 estimate.
BODY_Y = {
    "C557665": 10.3 / 2 - 5.2, "C557666": 10.3 / 2 - 5.2,
    "C157991": 5.75 / 2 - 2.35, "C2910525": 5.70 / 2 - 2.35,
}


def check_placement(ref, code, body, row):
    check(re.search(r'^\t\t\(layer "F[.]Cu"\)', body, re.M) and row["Layer"] == "top",
          f"Review assembly side at {ref}")
    at = re.search(r'^\t\t\(at ([^)]+)\)', body, re.M).group(1).split()
    x, y = map(float, at[:2])
    angle = float(at[2]) if len(at) > 2 else 0
    rotation = (angle + JLC_ROTATION.get(code, 0)) % 360
    check(math.isclose(float(row["Rotation"]), rotation, abs_tol=0.000051),
          f"Expected JLC rotation {rotation:g} at {ref}")

    # The SMD footprints are body-centred, including U27 with its thermal vias.
    # For THT independently derive the centre from the local pin coordinates.
    if "\n\t\t(attr through_hole" in body:
        pins = re.findall(r'^\t\t\(pad "[^"]+" thru_hole [^\n]+\n\t\t\t\(at ([^ ]+) ([^ )]+)', body, re.M)
        check(len(pins) >= 2, f"Review through-hole placement at {ref}")
        xs, ys = zip(*[(float(px), float(py)) for px, py in pins])
        dx = (min(xs) + max(xs)) / 2
        dy = (min(ys) + max(ys)) / 2 + BODY_Y.get(code, 0)
        a = math.radians(angle)
        x += dx * math.cos(a) + dy * math.sin(a)
        y += dy * math.cos(a) - dx * math.sin(a)
    check(math.isclose(float(row["Mid X"]), x, abs_tol=0.000051)
          and math.isclose(float(row["Mid Y"]), -y, abs_tol=0.000051),
          f"Expected body centre ({x:.4f}, {-y:.4f}) at {ref}")


def main():
    bom = read_csv("bom_jlc")
    cpl = read_csv("cpl_jlc")
    kit = read_csv("bom_manual")
    board = read_board()
    check(bom.keys() == cpl.keys(), f"BOM/CPL mismatch {bom.keys() ^ cpl.keys()}")
    check(kit.keys() == KIT.keys(), f"Manual kit mismatch {kit.keys() ^ KIT.keys()}")
    check(not bom.keys() & kit.keys(), "Manual parts also ordered for PCB assembly")
    orders = bom | kit
    check(not {"F1", "F2", "TP2"} & orders.keys(), "Unexpected order for fuse pads or TP2")
    for ref, code in (KIT | REQUIRED).items():
        check(ref in orders and orders[ref]["LCSC Part #"] == code, f"Expected {code} at {ref}")
    check(bom["TP3"]["Comment"] == "CE Select", "TP3 selects CE")

    fitted = set()
    for comp in ET.parse("hw-charger.xml").findall("components/comp"):
        ref = comp.attrib["ref"]
        fields = {p.get("name"): p.get("value") for p in comp.findall("property")}
        if "exclude_from_bom" in fields or "dnp" in fields:
            continue
        fitted.add(ref)
        check(ref in orders and ref in board, f"Missing order or footprint for {ref}")
        package, body, pcb = board[ref]
        check(package == comp.findtext("footprint"), f"Footprint mismatch at {ref}")
        for key in ("JLC", "Manufacturer_Name", "Manufacturer_Part_Number", "Part Number"):
            check(fields.get(key, "") == pcb.get(key, ""), f"{key} mismatch at {ref}")
        code = orders[ref]["LCSC Part #"]
        check(re.fullmatch(r"C[0-9]+", code) and code == fields.get("JLC"),
              f"Missing or wrong LCSC part for {ref}")
        value = orders[ref]["Value" if ref in kit else "Comment"]
        check(value == comp.findtext("value") == pcb["Value"], f"Value mismatch at {ref}")
        check(("exclude_from_pos_files" in fields) == (ref in kit),
              f"Check schematic placement flag for {ref}")
        check(("exclude_from_pos_files" in body) == (ref in kit),
              f"Check board placement flag for {ref}")
        if ref in kit:
            continue
        check("\n\t\t(pad " in body, f"Padless placement {ref}")
        row = cpl[ref]
        check(row["Val"] == value and row["Package"] == bom[ref]["Footprint"] == package.split(":")[-1],
              f"Placement mismatch at {ref}")
        check_placement(ref, code, body, row)
    check(fitted == orders.keys(), f"Order/schematic mismatch {fitted ^ orders.keys()}")
    print(f"Verified {len(cpl)} placements and {len(kit)} manual parts per board.")


if __name__ == "__main__":
    main()

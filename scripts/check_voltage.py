#!/usr/bin/env python3
"""Check J2 against a fresh KiCad XML export and print reset CV sensitivities."""

import argparse
import xml.etree.ElementTree as ET


# JLC order code, manufacturer's part number, ohms, absolute TCR in ppm/K.
# All six resistors have 0.1% tolerance. See OPERATING_LIMITS.md for sources.
PARTS = {
    "R33": ("C860252", "RT0603BRB07249KL", 249000, 10),
    "R87": ("C723637", "RT0603BRD0720KL", 20000, 25),
    "R23": ("C728584", "RT0603BRD0716K5L", 16500, 25),
    "R80": ("C278545", "ERA3AEB224V", 220000, 25),
    "R86": ("C2692707", "PTFR0603B15K0N9", 15000, 10),
    "R93": ("C860095", "RT0603BRB0712K1L", 12100, 10),
}
BOTTOMS = ({"R87"}, {"R23"}, {"R80", "R86"}, {"R93"})


def check_netlist(path):
    root = ET.parse(path)
    parts = {p.get("ref"): p for p in root.findall("components/comp")}
    nets = {(p.get("ref"), p.get("pin")): net.get("code")
            for net in root.findall("nets/net") for p in net.findall("node")}
    dnp = {ref for ref, p in parts.items() if p.find("property[@name='dnp']") is not None}
    if not {"R71", "R88", "R94", "R95", "R96", "C11", "C49"} <= dnp:
        raise SystemExit("Unexpected population of optional FB parts")

    for ref, jlc in (("U27", "C19272232"), ("J2", "C5383105")):
        p = parts[ref]
        if (ref in dnp or p.find("property[@name='exclude_from_bom']") is not None
                or p.findtext("fields/field[@name='JLC']") != jlc):
            raise SystemExit(f"Check {ref} is fitted with {jlc}")

    for ref, (jlc, mpn, ohms, _) in PARTS.items():
        p = parts[ref]
        value = p.findtext("value").replace("kR", "k")
        if (ref in dnp or p.find("property[@name='exclude_from_bom']") is not None
                or value != f"{ohms / 1000:g}k 0.1%"
                or p.findtext("fields/field[@name='JLC']") != jlc
                or p.findtext("fields/field[@name='Manufacturer_Part_Number']") != mpn):
            raise SystemExit(f"{ref} must be {ohms} ohms, 0.1%, {mpn} ({jlc})")

    if (parts["JP3"].findtext("value") != "SolderJumper_2_Open"
            or "Open" not in parts["JP3"].findtext("footprint")):
        raise SystemExit("Check JP3 is open")
    fb, fbg, pack = nets["U27", "12"], nets["U27", "11"], nets["J3", "1"]
    if len({fb, fbg, pack}) != 3 or nets["R33", "1"] != pack or nets["R67", "1"] != pack:
        raise SystemExit("Check R33, pack sense and FB wiring")

    def fitted_nodes(net):
        return {key for key, n in nets.items() if n == net and key[0] not in dnp}

    common = {("J2", str(i)) for i in range(1, 8, 2)}
    expected_fb = {("U27", "12"), ("R33", "2"), ("JP3", "2")} | common
    expected_fbg = {("U27", "11")} | {(r, "2") for r in set().union(*BOTTOMS)}
    if fitted_nodes(fb) != expected_fb or fitted_nodes(fbg) != expected_fbg:
        raise SystemExit("Unexpected wiring on FB or FBG")
    for pin, expected in zip(range(2, 9, 2), BOTTOMS):
        branch = nets["J2", str(pin)]
        if fitted_nodes(branch) != {("J2", str(pin))} | {(r, "1") for r in expected}:
            raise SystemExit(f"Unexpected wiring on J2 pair {pin - 1}-{pin}")
    return root


def pack_voltage(bottoms, corner, delta_k):
    """TI BQ25756 SLUSEN5A §5.5 and equation 10. Corner is -1, 0 or +1."""
    def resistance(ref, direction):
        _, _, ohms, ppm = PARTS[ref]
        return ohms * (1 + direction * 0.001) * (1 + direction * delta_k * ppm * 1e-6)

    vfb = 1.536 * (1 + corner * 0.007)
    # FBG is specified at 1 mA. The 0-ohm lower bound is an assumption.
    fbg = {-1: 55, 0: 33, 1: 0}[corner]
    bottom = 1 / sum(1 / resistance(ref, -corner) for ref in bottoms)
    return vfb * (1 + resistance("R33", corner) / (bottom + fbg))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", help="kicad-cli sch export netlist --format kicadxml output")
    check_netlist(parser.parse_args().xml)
    print("J2    Nominal V   V without drift   V with 100 K drift   High V/cell avg")
    for cells, parts in enumerate(BOTTOMS, 5):
        nominal = pack_voltage(parts, 0, 0)
        low, high = (pack_voltage(parts, c, 0) for c in (-1, 1))
        drift_low, drift_high = (pack_voltage(parts, c, 100) for c in (-1, 1))
        print(f"{cells}S    {nominal:9.3f}   {low:.3f}–{high:.3f}     "
              f"{drift_low:.3f}–{drift_high:.3f}         {drift_high / cells:.5f}")
        if drift_high / cells >= 4.20:
            raise SystemExit(f"{cells}S exceeds the 4.20 V average-cell screen")


if __name__ == "__main__":
    main()

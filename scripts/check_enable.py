"""Check the SW inhibit and autonomous HW connections in a KiCad XML netlist."""

import sys
import xml.etree.ElementTree as ET


def check(root):
    for ref, value, package, code in (
        ("D40", "BZX384-B4V7,115", "Diode_SMD:D_SOD-323", "C179389"),
        ("R21", "47kR", "Resistor_SMD:R_0603_1608Metric", "C25819"),
    ):
        part = root.find(f"components/comp[@ref='{ref}']")
        if (part is None or part.findtext("value") != value
                or part.findtext("footprint") != package
                or part.findtext("fields/field[@name='JLC']") != code
                or part.find("property[@name='exclude_from_bom']") is not None
                or part.find("property[@name='dnp']") is not None):
            raise ValueError(f"{ref} must be fitted with {value} ({package}, {code})")

    nets = {net.get("name"): {f"{p.get('ref')}.{p.get('pin')}" for p in net.findall("node")}
            for net in root.findall("nets/net")}
    if not {"U27.32", "U27.33", "R21.1", "F2.2"} <= nets["/V_CHARGE"]:
        raise ValueError("R21 must pull up to VAC after F2")
    if not {"D40.2", "TP3.3"} <= nets["GND"]:
        raise ValueError("D40 anode and TP3 pin 3 must be grounded")
    if {"U27.7", "R21.2", "D40.1", "TP3.2"} not in nets.values():
        raise ValueError("Check CE, D40 cathode and TP3 common")
    if {"TP3.1"} not in nets.values():
        raise ValueError("TP3 pin 1 must be isolated for SW mode")


if __name__ == "__main__":
    check(ET.parse(sys.argv[1]))

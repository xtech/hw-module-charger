#!/usr/bin/env python3
"""Screen the J9-only, JP2 closed, unloaded case. See OPERATING_LIMITS.md."""

import argparse
import math

from check_voltage import BOTTOMS, check_netlist, pack_voltage


# Ordered as the marks on J4. Reference, JLC code, kΩ, tolerance, ppm/K.
SELECTORS = [
    ("R2",  "C25819",   47.0, 0.010, 100),
    ("R4",  "C2828637", 25.0, 0.001, 25),
    ("R36", "C22885",   16.2, 0.010, 100),
    ("R81", "C22864",   12.1, 0.010, 100),
    ("R89", "C25804",   10.0, 0.010, 100),
]
AUX = 0.050       # Assumed extra F2 draw, A
DROP = 0.30       # Assumed connector to VAC drop, V
DRIFT_K = 100     # Independent TCR excursions from the reference temperature


def check_parts(path):
    root = check_netlist(path)
    components = {p.get("ref"): p for p in root.findall("components/comp")}
    nets = {(p.get("ref"), p.get("pin")): net.get("code")
            for net in root.findall("nets/net") for p in net.findall("node")}

    def check_part(ref, code, expected):
        p = components[ref]
        value = p.findtext("value")
        if (p.find("property[@name='dnp']") is not None
                or p.find("property[@name='exclude_from_bom']") is not None
                or p.findtext("fields/field[@name='JLC']") != code
                or value != expected):
            raise SystemExit(f"Review {ref} and update current calculations")

    for ref in ("R30", "R67"):
        check_part(ref, "C185817", "5m")
    for ref in ("U74", "U75"):
        check_part(ref, "C356459", "Fuse 2A")
    check_part("L4", "C408487", "10uH")
    check_part("R74", "C227577", "133k")
    check_part("J4", "C706895", "Conn_02x05_Odd_Even")
    for ref, bridge in (("JP2", "Bridged2Bar"), ("JP4", "Bridged")):
        if (components[ref].findtext("value") != "SolderJumper_2_Bridged"
                or f"_{bridge}_" not in components[ref].findtext("footprint")):
            raise SystemExit(f"Check {ref} bridge")
    if (nets["F1", "1"] != nets["J9", "2"] or nets["F1", "2"] != nets["JP2", "1"]
            or nets["JP2", "2"] != nets["R67", "1"]
            or nets["F2", "1"] != nets["J17", "2"] or nets["F2", "2"] != nets["R30", "1"]
            or len({nets[fuse, pin] for fuse in ("F1", "F2") for pin in ("1", "2")}) != 4):
        raise SystemExit("Check F1, F2 and JP2 routing")

    def nodes(net):
        return {key for key, code in nets.items() if code == net}

    gnd = nets["U27", "17"]
    common = {("JP4", "1")} | {("J4", str(pin)) for pin in range(1, 10, 2)}
    if (nodes(nets["U27", "9"]) != {("U27", "9"), ("JP4", "2")}
            or nets["U27", "10"] != gnd or nodes(nets["JP4", "1"]) != common):
        raise SystemExit("Check ICHG, ILIM_HIZ and JP4")
    for pin, (ref, code, kohms, _, _) in zip(range(10, 0, -2), SELECTORS):
        suffix = {"R2": "R", "R4": " 0.1%", "R89": ""}.get(ref, " 1%")
        check_part(ref, code, f"{kohms:g}k{suffix}")
        leg = nets["J4", str(pin)]
        leg_pin, return_pin = ("2", "1") if ref == "R2" else ("1", "2")
        if (nodes(leg) != {("J4", str(pin)), (ref, leg_pin)} or nets[ref, return_pin] != gnd):
            raise SystemExit(f"Check {ref} and J4 pair {pin - 1}-{pin}")


def current(selection, corner, delta_k):
    # TI BQ25756 §5.5 and equation 4. K accuracy is extrapolated above 10 kΩ.
    _, _, kohms, tolerance, tcr = SELECTORS[selection - 1]
    leg = kohms * (1 - corner * tolerance) * (1 - corner * delta_k * tcr * 1e-6)
    shunt_ratio = (1 - corner * 0.01) * (1 - corner * delta_k * 50e-6)
    return (50 + 2 * corner) / (leg * shunt_ratio)


def inductor(vac, vo, io, efficiency):
    # Ideal triangular CCM approximation only, outside crossover and PFM.
    lo, hi = sorted((vac, vo))
    ripple = lo * (1 - lo / hi) / (8e-6 * 212e3)
    avg = io if vac > vo else vo * io / (efficiency * vac)
    if lo / hi >= 0.9:
        return "cross"
    if avg <= ripple / 2:
        return "DCM?"
    return f"{avg + ripple / 2:.2f}/{math.hypot(avg, ripple / math.sqrt(12)):.2f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", help="KiCad XML netlist")
    parser.add_argument("--vin", type=float, nargs="+", default=[18, 24, 30, 35],
                        help="Loaded input(s) at J10/J17 in volts, up to 35")
    parser.add_argument("--efficiency", type=float, default=0.85, help="Converter efficiency fraction")
    parser.add_argument("--budget", type=float, default=1.5, help="Screening budget per fuse in amps")
    args = parser.parse_args()
    if not (0 < args.efficiency <= 1 and AUX < args.budget <= 2
            and all(4.2 + DROP <= v <= 35 for v in args.vin)):
        parser.error("Check efficiency, fuse budget and input range")
    check_parts(args.xml)
    print("J4   Nominal A   Initial low/high A   With 100 K drift A")
    for mark in range(1, 6):
        bounds = [current(mark, c, dt) for dt in (0, DRIFT_K) for c in (-1, 1)]
        print(f"{mark}    {current(mark, 0, 0):.3f}       {bounds[0]:.3f}–{bounds[1]:.3f}"
              f"          {bounds[2]:.3f}–{bounds[3]:.3f}")
    print(f"J9 no loads, {args.budget:g} A per fuse, efficiency {args.efficiency:.0%}, "
          f"{AUX:g} A overhead, {DROP:g} V drop")
    print("Fuse screen only. L4 estimates do not cover PFM, crossover or transients.")
    print("J2   Vin   Io ceiling   F2 at J4 marks 1 to 5 (A)       L4 peak/RMS A at marks 1 and 5")
    for cells, parts in enumerate(BOTTOMS, 5):
        vo = pack_voltage(parts, 1, DRIFT_K)
        for vin in args.vin:
            vac = vin - DROP
            limit = min(args.budget, args.efficiency * vac * (args.budget - AUX) / vo)
            draw = [AUX + vo * current(i, 1, DRIFT_K) / (args.efficiency * vac) for i in range(1, 6)]
            coil = [inductor(vac, vo, current(i, 1, DRIFT_K), args.efficiency) for i in (1, 5)]
            print(f"{cells}S {vin:5g}   {limit:.3f} A   "
                  + " ".join(f"{i:6.3f}" for i in draw)
                  + "   " + "   ".join(coil))


if __name__ == "__main__":
    main()

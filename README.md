# Universal OpenMower Charger

**Beta hardware. Use a current-limited source and a battery simulator for initial tests.** J4’s 1–5 A markings select charge current. Both F1 and F2 are **2 A time-delay fuses**. For an unloaded common-port pack on J9 with JP2 closed, only the 1 A mark fits the example continuous budget, and it requires sufficient input voltage. Keep 2–5 A off in that configuration. Hold 8S operation until L4 voltage stress is verified. No setting has been qualified on hardware.

- [Operating limits](OPERATING_LIMITS.md) covers the 5S–8S voltage settings, current calculations, load and battery paths, pack temperature sensing and termination.
- [Assembly and inspection](ASSEMBLY.md) covers both parts lists, manual assembly, polarity, shunt positions and connector checks.
- [Host control](HOST_CONTROL.md) covers TP3, autonomous operation, J27 wiring, watchdog recovery and the software example.

## About This Repo

OpenMower is an open-source project that upgrades off-the-shelf robotic mowers into modern, smart lawn mowing robots with RTK GPS technology. For more details, check out the [OpenMower project](https://github.com/clemensElflein/openmower).

This repository contains the design files for a custom charger specifically designed for converting YardForce mowers to OpenMower.

Open `hw-charger.kicad_pro` in KiCad 10 to edit the schematic and PCB.

## Before connecting a battery

Use one input only. Provide external reverse-polarity and fault protection, inrush limiting, transient suppression and an independent disconnect. Keep the input at **35 V or below including spikes**. [U1](https://datasheet.lcsc.com/datasheet/pdf/9ec8c3baa4b44bfd9b60be33e9bdf080.pdf?productCode=C92717) has a 40 V absolute maximum. The charger's input overvoltage shutdown cannot protect it. The spare input socket and pack connections can remain live with a fuse open.

Require a protected pack with independent cell voltage, current and temperature cutoffs. Disconnect all sources and verify discharge before changing jumpers. Confirm the selected voltage, pack topology, thermistor and protection thresholds against the actual pack specifications.

SW mode on TP3 requires a host that configures and services the watchdog. If the host disappears during charging, charging can continue until watchdog expiry (nominally 40 seconds with the example settings). Use an independent cutoff if that delay is unacceptable.

## Prototype qualification checklist

Record results with the intended cables, enclosure, load and ambient temperature range. Resolve failures before connecting cells.

- [ ] **Assembly.** Inspect U27 soldering and verify D40 orientation. Confirm printed LED cathode marks and warning text. The 0.06 mm silk clearance rule leaves little margin at J19 and J61. Check the fabricator's final artwork and first article. Check chassis bonding through the grounded mounting holes.
- [ ] **Connections and faults.** Each side has 440 µF nominal bulk capacitance. Measure connection current, input spikes, source foldback and restart with the banks discharged and charged. Simulate pack and fuse disconnection under controlled load. Confirm independent protection also covers the separate C+ path.
- [ ] **Switching.** In buck, crossover and boost, measure each [MOSFET](https://www.aosmd.com/sites/default/files/res/datasheets/AON7246E.pdf) gate-to-source and drain-to-source voltage and the bootstrap voltage relative to SW. Verify drive margin with the actual [D2/D26 rectifiers](https://www.vishay.com/docs/95790/vs-2efh02hm3.pdf). Check ringing, false turn-on, cross-conduction, emissions and steady-state temperatures.
- [ ] **Capacitors and indicators.** Verify effective capacitance under bias against [TI §5.3](https://www.ti.com/lit/ds/symlink/bq25756.pdf), particularly the 1 µF VAC minimum at pins 32/33. C79 and C80 total just 1.1 µF nominal. Measure ripple and heating. Verify U1 startup, dropout and light-load stability with the fitted capacitors. Dark LEDs do not prove power is off.
- [ ] **Current sensing.** Inspect R30 and R67 joints. The PCB pads are 1.225 × 3.35 mm with a 4.70 mm gap. [TA-I §6](https://datasheet.lcsc.com/datasheet/pdf/f42cc89de166d1a84d9a917c44512826.pdf?productCode=C185817) recommends 2.1 × 4.0 mm with a 4.1 mm gap. Use four-wire measurements under load to compare each shunt drop with the controller inputs. Check switching noise at FB, FBG and ICHG and measure charge voltage and current across temperature.
- [ ] **Control and sensing.** Verify autonomous and host-controlled starts, loss of host, brownouts, temperature faults, taper, termination and recharge. Calibrate J27 pin 4 if used. Its nominal 2.14 V at 35 V input exceeds a 1.8 V ADC range. Check leakage, acquisition time and injection with the host off.

## Local design diff

Run `./run-kibot-diff.sh` with Docker, Git, and rsync installed. It compares
the current working tree, including uncommitted design edits, with local `main`.
Open `local-diff/pcb-diff.html` for the PCB and schematic preview or
`local-diff/bom_diff.txt` for BOM changes. Each successful run refreshes
the generated files in `local-diff/`.

## Patents, Local Laws, Liability

Before building a robot based on the designs published here, please make sure that you are allowed to do so in your specific regions.
There may be patents and / or laws prohibiting you of doing so.

The code/schematics/PCB files are distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

This basically means: I'm just documenting a project of mine here for free and I don't have the time and resources to check that devices built using this information will be safe to use, legal to use or even work as intended. You will need technical know-how to use this project and I'm not liable for any damages your devices do to anyone or anything.


## License

<a rel="license" href="https://creativecommons.org/licenses/by-nc/4.0/"><img alt="Creative Commons License" style="border-width:0" src="https://i.creativecommons.org/l/by-nc/4.0/88x31.png" /></a><br />This work is licensed under a <a rel="license" href="https://creativecommons.org/licenses/by-nc/4.0/">Creative Commons Attribution-NonCommercial 4.0 International License</a>.

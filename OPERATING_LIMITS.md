# Charger operating limits

**Use one current-limited source and a battery simulator for initial tests.** Both fuses are 2 A time-delay parts. With JP2 intact, J9 as the only pack connection and the outputs unloaded, **only the 1 A mark fits the example continuous budget below**, and only with enough input voltage. Keep 2–5 A off in this configuration. No continuous operating point has been verified on hardware.

Stay at or below **35 V at J10/J17 including transients**. A nominal 35 V supply leaves no allowance for tolerance, cable ringing or regeneration. Use a protected pack with independent cell voltage, current and temperature cutoffs. The examples assume 4.20 V maximum per cell. Verify the actual chemistry and limits first.

## Current through each fuse

- **F2 (U74)** carries the input of the converter and its auxiliaries. J10 and J17 are paralleled upstream. Either source energizes the spare connector. Never use both.
- **F1 (U75)** sits between B+ (J9.2 and J3.2) and the load bus. For a common-port pack on J9 with JP2 closed, signed charging current through F1 is `Io − Iload`. R67 measures total charger output `Io`. With charging off, the pack supplies the full load. Do not rely on a load remaining connected to keep F1 within budget.
- J56/J57, J58/J59, J60/J61 and J62/J63 are four pairs on one bus. Sum every load, including the host. There is no separate per-port allocation. In the example below keep **total discharge ≤1.50 A**, even if charging can stop unexpectedly. For example, 1.0 A of output and 1.4 A of loads discharge the pack at 0.4 A, rising to 1.4 A if charging stops. Regeneration adds to pack charge current. Exclude regenerative loads until energy absorption and disconnect transients are qualified.
- **Separate C+ on J3.1 bypasses F1.** JP2 closed ties C+ to the load bus. Never bridge B+ and C+ externally. For a split positive-port BMS, open both JP2 bars, verify both directions and independently protect C+ before use. D3 still conducts from bus to C+. Its [SS54 rating](https://www.lcsc.com/product-detail/C22452.html) is 40 V reverse, with possible heating in forward conduction. J9 alone has no normal charge path with JP2 open. All negatives share ground. The table below does not qualify separate ports or switched-negative packs.

Provide independent input and branch protection. Unused mates and outputs can remain live after a fuse opens or the pack disconnects. Check both BMS disconnect paths under load. A source fault between input sockets or a pack fault between B+ sockets bypasses the corresponding board fuse.

## No-load J9 calculation

For a **planning example** allow 1.50 A per fuse (75% of nameplate), 0.30 V drop from the loaded input connector to VAC, 50 mA for auxiliaries and 85% converter efficiency. These are engineering assumptions. Reduce budgets for actual source, pack, wiring, fuse and clip derating, and replace assumed losses with measurements at temperature. The fuse budget applies to RMS current. The following DC calculation leaves ripple and inrush to be measured.

```text
VAC = Vin − input drop
F2 demand ≈ Iaux + Vo × Io / (efficiency × VAC)
Io ceiling = min(F1 budget, efficiency × VAC × (F2 budget − Iaux) / Vo)
```

Use the **upper** pack voltage and **upper** selector current including drift from the tables below. Each entry is **output ceiling / estimated F2 demand at mark 1**, in amperes. Bold pairs fit both DC budgets. Minimum input for mark 1 is rounded up to 0.1 V. **8S remains on hold pending L4 voltage verification.** The 35 V column is an endpoint calculation only.

|Pack|18 V|24 V|30 V|35 V|Minimum loaded input|
|---|---:|---:|---:|---:|---:|
|5S|1.043 / 1.643|**1.397 / 1.240**|**1.500 / 0.999**|**1.500 / 0.862**|19.8 V|
|6S|0.872 / 1.956|**1.168 / 1.473**|**1.463 / 1.186**|**1.500 / 1.022**|23.6 V|
|7S|0.750 / 2.265|1.004 / 1.705|**1.259 / 1.370**|**1.470 / 1.180**|27.4 V|
|8S|0.651 / 2.602|0.872 / 1.956|1.093 / 1.571|**1.276 / 1.352**|31.5 V|

At 24 V, 6S has only 27 mA of calculated F2 headroom and crosses between buck and boost. At 24 V, 7S at mark 2 would demand about 3.11 A through F2 and 2.12 A through F1. Validate minimum loaded voltage, ripple, temperature and regulation through the entire cycle. A smaller host setting requires its own accuracy margin, reset checks and external source limiting.

The [HOLLY 5HT-020H sheet](https://datasheet.lcsc.com/datasheet/pdf/de41cdcc0c75cb13b9e70596288cedd3.pdf?productCode=C356459) lists 190 mV maximum drop at rated current. Two [clip contacts](https://datasheet.lcsc.com/datasheet/pdf/0c1ef92a18e8841a075d1672a74834b8.pdf?productCode=C3130) at 20 mΩ each add 80 mV at 2 A. That is about 0.54 W per assembly before PCB losses. The fuse can take up to 30 minutes at 4.2 A and 0.75–80 s at 5.5 A. These opening times do not permit repetitive overloads. Check prospective fault current against the 1,500 A at 400 VDC rating with time constant ≤1 ms, and qualify cable and capacitor inrush. Do not uprate the fuses to match J4.

## Selector currents

Disconnect all sources and discharge capacitors before moving shunts. Use **exactly one pair on each header**, JP4 closed and JP3 open. Multiple shunts add current commands or raise the voltage. A missing J4 shunt floats ICHG.

|J4|Mark|Programming resistance|Nominal A|Initial sensitivity A|With drift A|
|---|---:|---|---:|---:|---:|
|9–10|1|[R2 47 kΩ](https://www.lcsc.com/product-detail/C25819.html)|1.064|1.001–1.129|0.986–1.146|
|7–8|2|[R4 25 kΩ](https://www.lcsc.com/product-detail/C2828637.html)|2.000|1.899–2.103|1.885–2.119|
|5–6|3|[R36 16.2 kΩ](https://www.lcsc.com/product-detail/C22885.html)|3.086|2.905–3.275|2.862–3.325|
|3–4|4|[R81 12.1 kΩ](https://www.lcsc.com/product-detail/C22864.html)|4.132|3.889–4.385|3.831–4.451|
|1–2|5|[R89 10 kΩ](https://www.lcsc.com/product-detail/C25804.html)|5.000|4.705–5.306|4.636–5.386|

[TI BQ25756 SLUSEN5A](https://www.ti.com/lit/ds/symlink/bq25756.pdf) §§5.5 and 6.3.4 give `Io ≈ (K / RICHG) × (5 mΩ / R67)`. Enter RICHG in kΩ. K is 50 A·kΩ nominal. TI specifies 48–52 at 10, 5 and 3.33 kΩ only. The first four ranges extrapolate this spread. Use ±1% and 100 ppm/K for the programming resistors except R4 (±0.1%, 25 ppm/K). [R67 and R30](https://www.lcsc.com/product-detail/C185817.html) are 5 mΩ ±1%, 50 ppm/K. Drift columns apply an independent 100 K excursion to each resistance, in the worst direction, in addition to initial tolerance. The board and pack require separate temperature qualification.

The lower of J4 and register 0x02 controls charging. Input limiting by ILIM_HIZ is disabled by grounding it. Registers 0x02 and 0x06 default to 20 A with these shunts. Input DPM accuracy at these low currents and 5 mΩ needs measurement. Battery overcurrent detection at 120–170 mV across R67 corresponds to 24–34 A at nominal resistance. None of these defaults protects a 2 A path.

## J2 reset voltage

|J2|Pack|Bottom resistor(s)|Nominal pack V|Nominal V/cell|With drift, pack V|High V/cell|
|---|---|---|---:|---:|---:|---:|
|1–2|5S|[R87 20 kΩ](https://jlcpcb.com/partdetail/YAGEO-RT0603BRD0720KL/C723637)|20.628|4.126|20.359–20.910|4.1820|
|3–4|6S|[R23 16.5 kΩ](https://jlcpcb.com/partdetail/YAGEO-RT0603BRD0716K5L/C728584)|24.669|4.112|24.341–25.017|4.1696|
|5–6|7S|[R80 220 kΩ](https://www.lcsc.com/product-detail/C278545.html) ∥ [R86 15 kΩ](https://www.lcsc.com/product-detail/C2692707.html)|28.708|4.101|28.355–29.086|4.1551|
|7–8|8S|[R93 12.1 kΩ](https://jlcpcb.com/partdetail/YAGEO-RT0603BRB0712K1L/C860095)|33.059|4.132|32.646–33.504|4.1880|

TI equation 10 gives `Vo = VFB × (1 + R33 / (Rbottom + RFBG))`. At reset VFB is 1.536 V and [R33 is 249 kΩ](https://jlcpcb.com/partdetail/YAGEO-RT0603BRB07249KL/C860252). Screen VFB at ±0.7% and the divider at opposing ±0.1% corners with drift as above. R33/R86/R93 use 10 ppm/K, R23/R80/R87 use 25 ppm/K. RFBG is 33 Ω typical, 55 Ω maximum at 1 mA. Assume 55 Ω for low and 0 Ω for high. The actual divider currents are smaller.

**Per-cell values are pack averages.** At 8S the calculated high leaves only about 12 mV per cell before imbalance, aging, leakage, noise and overshoot. Check each cell and measure CV before approving a pack. Do not raise the feedback register without recalculating. BAT_OVP follows the same divider at 102.5–105.5% and cannot detect an incorrect cell selection.

## L4 and thermal checks

[Sunlord MWSA1004S-100MT, pp. 136 and 139](https://www.sunlordinc.com/uploads/files/20230303/MWSA-S%C2%A0series%C2%A0of%C2%A0SMD%C2%A0Power%C2%A0Inductor.pdf) specifies 10 µH ±20%, DCR ≤30 mΩ. At 20 °C, 6.8/8.5 A correspond to 20/30% inductance loss and 6.9/7.8 A to 20/40 K rise. Keep below 125 °C including self-heating. Note 7 gives 30 VDC absolute maximum. L4 sees SW1 minus SW2, which can approach +VAC in boost or −Vo in buck. **Hold 8S and any operation approaching 30 V across L4 for winding voltage verification.** Obtain approval for the actual repetitive waveform including ringing. Reducing current alone does not settle this.

For continuous conduction away from crossover, use [TI SDAA482 §2.3](https://www.ti.com/lit/pdf/SDAA482) and TI equations 11–12 with low initial L = 8 µH and 212 kHz for R74. With `a = min(VAC, Vo)` and `b = max(VAC, Vo)`, ripple is approximately `a × (1 − a/b) / (L × f)` peak-to-peak. Average current is approximately Io in buck or converter input current in boost. Add half the ripple for peak, and add ripple²/12 to average² before taking the square root for RMS.

At 24 V and mark 5, the calculated demands reach 9.07 A peak / 7.81 A RMS at 7S and 11.00 / 9.04 A at 8S, before further inductance loss. At 8S that implies about 2.45 W of winding loss at 30 mΩ. During crossover the controller interleaves both switch nodes. The calculator suppresses estimates within 10% of equal voltages as a caution and flags possible discontinuous conduction. This guard is illustrative. Probe startup, crossover, PFM, peak current and RMS across the full pack range. Measure magnetics, switches, JP2, fuses, shunts and connectors at maximum enclosure temperature.

## Temperature and termination

Fit TP1 1–2 and a pack-mounted [Semitec 103AT-2](https://www.semitec-global.com/uploads/2022/01/P12-13-AT-Thermistor.pdf) at J19 (10 kΩ at 25 °C, B = 3435 K). TP1 2–3 substitutes 10 kΩ and bypasses cell sensing. With R72 = 5.1 kΩ, R73 = 30 kΩ and Rp = R73 ∥ NTC, `TS/REGN = Rp / (R72 + Rp)`. At 0/25/60 °C the nominal ratios are 73.69/59.52/34.98%. TI’s hot suspend threshold is 33.875–34.875%. **Charging can continue at 60 °C.** Sweep the actual sensor, open and short faults, hysteresis and restart. Require independent temperature protection appropriate to the pack.

At mark 1 the pin formulas imply 213 mA precharge and 106 mA termination. At mark 2 they imply 200 mA termination. These fall below the corresponding 250 mA specified lower bounds. TI §§6.3.3.4 and 6.3.4.4 recommend disabling PFM for termination below 2 A and warn about high termination error at low settings. Input DPM can suspend termination and extend timer duration. Verify taper, timeout and recharge without loads and with the actual idle load, separately in host and autonomous modes.

## Reproduce the calculations

Run from the project root using KiCad 10 and Python 3. The scripts check the exported component choices and selector connections. They do not change hardware or write registers.

```sh
kicad-cli sch export netlist --format kicadxml -o hw-charger.xml hw-charger.kicad_sch
python3 scripts/check_voltage.py hw-charger.xml
python3 scripts/check_current.py hw-charger.xml
python3 scripts/check_current.py hw-charger.xml --vin 24 28 --efficiency 0.80 --budget 1.30
```

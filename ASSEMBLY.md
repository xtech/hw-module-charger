# Charger assembly and inspection

Order one board using **both** parts lists. Send `hw-charger_bom_jlc.csv` and
`hw-charger_cpl_jlc.csv` together for PCB assembly, including through-hole
parts. Buy `hw-charger_bom_manual.csv` separately. It supplies ten additional
pieces per board. The interactive BOM shows the combined build for inspection.
F1 and F2 identify groups of plated slots. They have no separate order lines.

## Before accepting the assembly preview

- Verify two [C49257](https://www.lcsc.com/product-detail/C49257.html) vertical 1×3 headers at TP1 and TP3. Leave TP2 empty. Check that the selected assembler supports all through-hole parts. Arrange hand soldering of any declined items and remove those references from the assembler's order before buying them separately.
- Require J4 **XKB X6521WV-2x05H-C60D30** with 6 mm mating pins and 3 mm tails per the [XKB family drawing, A1, 2025-02-27](https://atta.szlcsc.com/upload/public/pdf/source/20250915/57CC6EABD43D6A061D91266796DFCD7A.pdf). The [C706895 listing](https://www.lcsc.com/product-detail/C706895.html) names D30 but specifies 7.5 mm tails. Confirm the lot before ordering and measure a sample. Reject D75. Test the 0.64 mm square pins in the finished holes. The board specifies Ø1.00 mm and the drawing shows Ø1.02 mm.
- Check every connector with its actual mate, including polarity, seating, cable exit, screwdriver clearance and underside clearance. Confirm fit of the screw terminal pins. The order specifies cable-style [XT30U-M](https://www.lcsc.com/product-detail/C99101.html) at J9/J17 and [XT30U-F](https://www.lcsc.com/product-detail/C99102.html) at J57/J59/J61/J63. The XT30UPB STEP models cannot establish fit of those solder cups. Verify insertion into the Ø2.7 mm holes, retention, support and polarity on real samples before releasing a batch.
- Match the preview to the board pads. Rotation offsets are already applied. Check the first article for pin 1, MOSFET orientation, diode and LED cathodes, capacitor stripes and shunt retention.
- U1 is [MICRONE ME6203A50M3G, C92717](https://www.lcsc.com/product-detail/C92717.html), SOT-23. Pad 1 is ground, 2 is 5 V out and 3 is the charger input after F2. Fit [MDD SS54, C22452](https://www.lcsc.com/product-detail/C22452.html) in SMA at D3. The cathode band goes to pad 1 on the charge side.
- Use [Vishay VS-2EFH02HM3/I](https://www.vishay.com/docs/95790/vs-2efh02hm3.pdf) hyperfast rectifiers at D2 and D26. Check the cathode bands face pad 1 on BTST2 and BTST1 respectively. Any Schottky substitution requires separate validation.
- **Verify D40 before power-up.** Fit [BZX384-B4V7,115, C179389](https://www.lcsc.com/product-detail/C179389.html) with the cathode band on pad 1 (CE) and the anode on pad 2 (GND). A reversed or shorted diode can enable charging in SW mode.

## Placement centres

The [JLC placement file](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly)
uses body centres in mm with KiCad Y negated. For radial capacitors, pin
headers and XT30U connectors, use the midpoint of the lead pattern. For
example, TP1 is at (53.70, −153.24) and TP3 at (58.96, −194.80). KiBot
applies these housing offsets from the pin-row midpoint before board rotation,
with local KiCad Y increasing down.

|Housing|Local Y correction|Check before assembly|
|---|---:|---|
|[XY128V-A screw blocks](https://datasheet.lcsc.com/datasheet/pdf/30ea104ae2a9f44937a99271e3029ead.pdf?productCode=C557665)|−0.050 mm|10.3 mm body depth, pin row 5.2 mm from rear. Ignore side keys and use the purchased housing dimensions despite the Phoenix footprint name.|
|[J27 JST B5B-XH-A](https://datasheet.lcsc.com/datasheet/pdf/51bbcb0476af7caf7f697437212da775.pdf?productCode=C157991)|+0.525 mm|5.75 mm depth, pin setback 2.35 mm in the top-entry drawing on p. 3.|
|[J19 HRO XH-2A](https://datasheet.lcsc.com/datasheet/pdf/b90b229dfd3f6e0899a2f428d038d16f.pdf?productCode=C2910525)|+0.500 mm estimated|5.70 mm depth. The drawing leaves the setback undimensioned. Verify the assumed 2.35 mm on a sample and check keying.|

## U27 exposed pad

The front paste Gerber has 12 openings totalling 11.61 mm², about 70.1% of the
3.60 × 4.60 mm land. They clear the edges of all 16 nominal Ø0.30 mm drills by
at least 0.075 mm, with 0.15 mm minimum web and 0.05 mm minimum land-edge
inset. [TI drawing 4226422/A](https://www.ti.com/lit/ds/symlink/bq25756.pdf)
shows a 0.125 mm stencil, 72% coverage and Ø0.20 mm vias.

Review the combined drilling, stencil and print registration tolerances with
the assembler. Agree on filling, plugging or another qualified closure for
the plated holes. Via tenting settings alone cannot establish closure of these
through-hole pads. X-ray the first articles for solder loss and voiding, and
verify exposed-pad wetting before approving production.

## Manual kit per board

Work with all sources disconnected and the board discharged. Solder the
four individual [C3130 clips](https://www.lcsc.com/product-detail/C3130.html)
first. Each clip spans **both slots of one pad number**. Positions below are
slot-pair midpoints in KiCad mm viewed from above, Y increasing down.

|Fuse site|Pad 2 clip and centre|Pad 1 clip and centre|Cartridge after soldering|
|---|---|---|---|
|F1, vertical|U14 (62.00, 156.51)|U16 (62.00, 171.39)|U75|
|F2, horizontal|U15 (87.91, 195.30)|U17 (102.79, 195.30)|U74|

Check stop orientation against the actual clips so the cartridge seats fully
between them. Inspect all eight soldered tabs and check for shorts. After
cooling, fit two [HOLLY 5HT-020H, C356459](https://www.lcsc.com/product-detail/C356459.html)
2 A time-delay cartridges, one per site. Verify contact pressure and continuity.

|Shunt|Quantity and colour|Header|Position shown on PCB|
|---|---|---|---|
|U3|1 black C100114|TP1|1–2 external NTC|
|U2|1 black C100114|TP3|1–2 SW enable selection|
|U72|1 red C20417889|J2|1–2 marked 5S|
|U73|1 blue C20417886|J4|9–10 marked 1 A|

**Confirm the build settings before fitting shunts.** The illustrated positions
do not qualify a pack or operating point. Follow [operating limits](OPERATING_LIMITS.md)
and [host control](HOST_CONTROL.md). Fit exactly one shunt per header. Verify
the selected voltage and current resistances, thermistor connection and enable
mode. Record settings on the board and harness. Check the fuse paths and
validate the configuration with a current-limited pack simulator before connecting
a protected pack. Never move a shunt under power.

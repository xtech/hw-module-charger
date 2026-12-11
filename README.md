# Universal OpenMower Charger



## Information

This hardware version is in beta state. Expect for things to not work at the current state!


## About This Repo

OpenMower is an open-source project that upgrades off-the-shelf robotic mowers into modern, smart lawn mowing robots with RTK GPS technology. For more details, check out the [OpenMower project](https://github.com/clemensElflein/openmower).

This repository contains the design files for a custom charger specifically designed for converting YardForce mowers to OpenMower.

Open `hw-charger.kicad_pro` in KiCad 10 to edit the schematic and PCB.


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
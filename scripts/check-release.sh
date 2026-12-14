#!/bin/sh
# Run from the repository root after KiBot has generated the complete release.
set -eu
python3 scripts/check_assembly.py
python3 scripts/check_voltage.py hw-charger.xml
python3 scripts/check_current.py hw-charger.xml
python3 scripts/check_enable.py hw-charger.xml
python3 -m unittest discover -s examples
for file in ASSEMBLY.md OPERATING_LIMITS.md HOST_CONTROL.md examples/bq25756.py examples/test_bq25756.py; do
    cmp "$file" "release/$file"
done

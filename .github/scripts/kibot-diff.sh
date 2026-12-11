#!/usr/bin/env bash
set -euo pipefail

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base="$tmp/base"
mkdir "$base"
git -c safe.directory="$PWD" archive "$BASE_SHA" | tar -x -C "$base"

for section in sch pcb pcb_no_fills; do
    extension=kicad_pcb
    zones=none
    if [[ $section == sch ]]; then extension=kicad_sch; fi
    if [[ $section == pcb_no_fills ]]; then zones=unfill; fi
    output="${BOARD_NAME}-diff_${extension#kicad_}.pdf"
    # Keep KiDiff's original vector plots until the gallery images have been built.
    kicad-diff.py --no_reader --all_pages --only_different --keep_pngs --zones "$zones" \
        --cache_dir "$tmp/$section/cache" --old_file_hash base --new_file_hash proposed \
        --output_dir "$tmp/$section/pages" --output_name "$output" \
        "$base/$BOARD_NAME.$extension" "$PWD/$BOARD_NAME.$extension"
    mkdir -p "diff/$section"
    mv "$tmp/$section/pages/$output" "diff/$section/$output"
    python3 .github/scripts/vector-diff.py "$tmp/$section" "diff/$section" "$BOARD_NAME"
done

# Use the production BOM definition for both revisions, including its part filters.
for revision in base proposed; do
    project=$PWD
    if [[ $revision == base ]]; then project=$base; fi
    mkdir "$tmp/$revision-bom"
    kibot -c .kibot.yaml -s drc,set_text_variables -d "$tmp/$revision-bom" \
        -b "$project/$BOARD_NAME.kicad_pcb" -e "$project/$BOARD_NAME.kicad_sch" bom
    python3 .github/scripts/normalize-bom.py \
        "$tmp/$revision-bom/release/${BOARD_NAME}_bom_jlc.csv" > "diff/bom_$revision.csv"
done
diff -u --label base --label proposed diff/bom_base.csv diff/bom_proposed.csv \
    > diff/bom_diff.txt || [[ $? == 1 ]]

#!/usr/bin/env bash
# Generate a PCB, schematic, and BOM comparison against the local main branch.
set -euo pipefail

cd "$(dirname "$0")"
repo=$(pwd -P)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Keep KiCad's temporary and generated files out of the working tree.
git clone --quiet --no-local --depth 1 --branch main --no-checkout "$repo" "$work/project"
git ls-files --cached --others --exclude-standard -z |
    rsync -a --from0 --files-from=- --ignore-missing-args ./ "$work/project/"

docker run --rm --network none \
    --user "$(id -u):$(id -g)" --env HOME=/tmp \
    --env BOARD_NAME=hw-charger --env BASE_SHA=refs/heads/main \
    --volume "$work/project:/project" --workdir /project \
    ghcr.io/inti-cmnb/kicad10_auto_full:latest bash -ec '
        bash .github/scripts/kibot-diff.sh
        python3 .github/scripts/render-diff.py > diff/pcb-diff.html
    '

mkdir -p local-diff
rsync -a --delete "$work/project/diff/" local-diff/
printf 'Open %s/local-diff/pcb-diff.html\n' "$repo"

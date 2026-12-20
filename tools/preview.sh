#!/usr/bin/env bash
# Build from private verified images. Never overwrite an earlier output.
set -euo pipefail
cd "$(dirname "$0")/.."
py=.venv/bin/python
flips=../majora-references/Flips/flips
us=private/majora-us.z64
redux=private/redux.z64
dir=private/"$1"
mkdir "$dir"
"$py" tools/verify_base.py "$us" --redux "$redux"
for font in vazirmatn arad; do
    out="$dir/MM-FA-Redux-$font"
    "$py" tools/build_fa.py "$redux" "$out.z64" \
        translations/{intro,forest,masks,time}.json \
        --ui translations/ui.json --names translations/names.json \
        --contrast --spaced-alarm --font "$font"
    "$flips" --create --bps "$us" "$out.z64" "$out.bps"
    "$flips" --apply "$out.bps" "$us" "$out-check.z64"
    cmp "$out.z64" "$out-check.z64"
    if "$flips" --apply "$out.bps" "$redux" "$out-wrong.z64"; then
        echo 'Unexpected acceptance of an incorrect source' >&2
        exit 1
    fi
    rm "$out-check.z64"
done
(cd "$dir" && sha256sum ./*.bps > SHA256SUMS)

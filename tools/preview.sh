#!/usr/bin/env bash
# Build from private verified images. Never overwrite an earlier output.
set -euo pipefail
cd "$(dirname "$0")/.."
py=.venv/bin/python
flips=${FLIPS:-../majora-references/Flips/flips}
us=private/majora-us.z64
redux=private/redux.z64
fonts=(vazirmatn arad)
extra=()
flags=()
if [[ ${1:-} == --n64-0[789] || ${1:-} == --n64-10 ]]; then
    release=${1#--n64-}
    shift
    [[ $# == 2 ]] || { echo "Usage: $0 --n64-$release output-name merged.json" >&2; exit 2; }
    fonts=(arad)
    extra=(cbuttons wizrobe)
    if [[ $release != 07 ]]; then
        extra+=(smooth)
        flags=(--compact --dynamic-fa)
        if [[ $release == 09 || $release == 10 ]]; then flags+=(--hub); fi
        if [[ $release == 10 ]]; then flags+=(--cheats); fi
    fi
    "$py" tools/translation_batches.py check private/n64-us-redux-drive/translation-source.json "$2" --complete
fi
dir=private/"$1"
shift
mkdir "$dir"
# Optional input is the exact set of merged translations to use.
if (( $# == 0 )); then
    set -- translations/{intro,forest,masks,time}.json
fi
"$py" tools/verify_base.py "$us" --redux "$redux"
for font in "${fonts[@]}"; do
    out="$dir/MM-FA-Redux-$font"
    "$py" tools/build_fa.py "$redux" "$out.z64" \
        "$@" \
        --ui translations/ui.json --names translations/names.json \
        --menus translations/menu-extra.json --plus equip transform read camera map wallet clock "${extra[@]}" \
        "${flags[@]}" --contrast --spaced-alarm --font "$font"
    "$py" tools/verify_build.py "$out.z64"
    "$py" tools/inspect_ui.py "$out.z64" "$out-ui.png"
    "$flips" --create --bps "$us" "$out.z64" "$out.bps"
    "$flips" --apply "$out.bps" "$us" "$out-check.z64"
    cmp "$out.z64" "$out-check.z64"
    if "$flips" --apply "$out.bps" "$redux" "$out-wrong.z64"; then
        echo 'Unexpected acceptance of an incorrect source' >&2
        exit 1
    fi
    rm "$out-check.z64"
done
if [[ ${#fonts[@]} == 1 ]]; then
    face=Arad
    if [[ $release == 10 ]]; then face=Vazirmatn; fi
    mv "$dir/MM-FA-Redux-arad.bps" "$dir/MM-FA-Redux-Plus-$release-$face.bps"
fi
(cd "$dir" && sha256sum ./*.bps > SHA256SUMS)

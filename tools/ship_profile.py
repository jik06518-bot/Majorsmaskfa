"""Generate an optional 2Ship 5.0.1 profile, preserving unrelated preferences."""

import argparse
import copy
import json
from pathlib import Path

# Only values present in the 5.0.1 release, BenMenu.cpp at 8a24047.
ENHANCEMENTS = {
    "Camera": {"FreeLook": {"Enable": 1}, "FixTargettingCameraSnap": 1},
    "Dpad": {"DpadEquips": 1},
    "Equipment": {"ItemUnequip": 1, "MagicArrowEquipSpeed": 1},
    "Dialogue": {"FastText": 1, "FastBankSelection": 1},
    "Player": {"FasterPushAndPull": 1},
    "Masks": {"FastTransformation": 1},
    "Timesavers": {
        "FasterRupeeAccumulator": 1,
        "FasterBottles": 1,
        "FasterSceneTransitions": 1,
        "FastChests": 1,
    },
    "Songs": {
        "FasterSongPlayback": 1,
        "SkipSoaringCutscene": 1,
        "SkipSoTCutscenes": 1,
        "BetterOwlWarpMenu": 1,
    },
    "Saving": {
        "PauseSave": 1,
        "PersistentOwlSaves": 1,
        "Autosave": 1,
        "AutosaveInterval": 5,
    },
    "Graphics": {
        "ActorCullingAccountsForWidescreen": 1,
        "FixSceneGeometrySeams": 1,
        "24HoursClock": 1,
    },
    "Fixes": {"FixTexturesOOB": 1},
}


def merge(data, patch):
    for key, value in patch.items():
        if isinstance(value, dict):
            dest = data.setdefault(key, {})
            if not isinstance(dest, dict):
                raise TypeError(f"Expected nested 2Ship setting {key}")
            merge(dest, value)
        else:
            data[key] = value


def profile(existing, fps):
    if fps not in (30, 60) or existing.get("ConfigVersion", 1) != 1:
        raise ValueError("Expected 2Ship 5.0.1 config version 1 and 30/60 FPS")
    data = copy.deepcopy(existing)
    merge(
        data,
        {
            "ConfigVersion": 1,
            "Window": {"Width": 1280, "Height": 720, "Fullscreen": {"Enabled": False}},
            "CVars": {
                "gInterpolationFPS": fps,
                "gSettings": {"TextureFilter": 0, "MSAAValue": 2 if fps == 60 else 1},
                "gEnhancements": ENHANCEMENTS,
            },
        },
    )
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base", type=Path)
    parser.add_argument("--fps", choices=(30, 60), default=60, type=int)
    args = parser.parse_args()
    settings = profile(json.loads(args.base.read_text()) if args.base else {}, args.fps)
    with args.output.open("x") as f:
        json.dump(settings, f, indent=4)
        f.write("\n")

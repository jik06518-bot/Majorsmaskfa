"""Small, independently selectable gameplay patches for the verified US Redux build."""

import subprocess

from extract_messages import PROJECT
from player_names import apply_words

OPTIONS = ("equip", "transform", "read", "camera", "map", "wallet", "clock")


def install_plus(cart, code, payload, scratch, armips, options):
    selected = set(options)
    if not selected <= set(OPTIONS):
        raise ValueError("Unknown Plus option")
    words = []
    if "equip" in selected:
        # Keep the original x10 vertex multipliers. Store the existing
        # EQUIP_STATE_MOVE_TO_C_BTN constant (3) in the two timer slots.
        # Both LO16 relocations still target the original variables.
        pause = cart.segment(37)
        apply_words(
            pause,
            0x808160A0,
            [
                (0x8081C4B4, 0x24040003, 0x24040003),
                (0x8081C4E4, 0xA426B3C8, 0xA424B3C8),
                (0x80820E48, 0x24180003, 0x24180003),
                (0x80820E80, 0xA425B608, 0xA438B608),
                (0x8081C548, 0x24190006, 0x24190004),
                (0x8081C744, 0x24180006, 0x24180004),
            ],
        )
        cart.replace(37, pause)
    if "transform" in selected:
        player = cart.segment(38)
        # Player_Action_86: sample cur instead of press only after the
        # first-view and frame gates. Leave Redux's D-pad filter intact.
        apply_words(
            player,
            0x8082DA90,
            [
                (0x80855590, 0x28810005, 0x28810005),
                (0x808555F0, 0x0C1D4077, 0x0C1D4077),
                (0x808555F4, 0x9702000C, 0x97020000),
            ],
        )
        cart.replace(38, player)
    if "read" in selected:
        # Hold A to use the original fast-forward of an ordinary textbox.
        # B remains edge-triggered. Leave type 4, explicit delays, choices,
        # credits and unskippable gates under the native state machine.
        words.extend(
            [
                (0x80156FB0, 0x34217FFF, 0x96020014),
                (0x80156FB4, 0x0041C827, 0x30598000),
                (0x80156FB8, 0x572005B6, 0x532005B6),
                (0x80156FC0, 0x97EE1FF2, 0x97EE1FF2),
            ]
        )
    if "camera" in selected:
        if payload[0x6528:0x652C] != b"MISC":
            raise ValueError("Missing Redux camera options")
        # MISC.crit_wiggle = CRIT_WIGGLE_ALWAYS_OFF. Preserve all other bits.
        apply_words(payload, 0, [(0x6540, 0x18300000, 0x98300000)])
    if "map" in selected:
        # Both paths of SCENE_SPOT00 minimap fade-in.
        for pos in (0x8010F55C, 0x80121368):
            words.extend(
                [(pos, 0x241900AA, 0x241900DC), (pos + 4, 0x2B0100AA, 0x2B0100DC)]
            )
    if "clock" in selected:
        # Interface_DrawClock has 24 textures. Stop at hour 23 even at tick
        # 0xFFFF, where the two trailing time sentinels used to yield index 25.
        words.append((0x8011A694, 0x29010019, 0x29010017))
    if "wallet" in selected:
        subprocess.run([armips, PROJECT / "patch/plus.asm"], cwd=scratch, check=True)
        helper = (scratch / "wallet.bin").read_bytes()
        if len(helper) != 56 or any(payload[0x7880:0x78C0]):
            raise ValueError("Unexpected wallet hook space")
        payload[0x7880 : 0x7880 + len(helper)] = helper
        words.extend(
            [
                (0x80121588, 0x244FFFFF, 0x081D5E20),
                (0x8012158C, 0x0064082A, 0),
                (0x80121594, 0x246D0001, 0),
                (0x801215CC, 0x2841FFCF, 0x2841FFF6),
            ]
        )
    apply_words(code, 0x800A5AC0, words)

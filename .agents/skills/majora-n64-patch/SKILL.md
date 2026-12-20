---
name: majora-n64-patch
description: Verify the US N64 patch base, study optional Majora’s Mask enhancements, or test a Majorsmaskfa BPS build.
---

Work in the existing Majorsmaskfa checkout. Start with HANDOFF.md, docs/base.fa.md and the relevant row of docs/enhancements.fa.md. Use tools/references.py --only with the needed owner/repo names. Add --fetch when those sources are missing.

Verify the normalized patch source with .venv/bin/python tools/verify_base.py private/majora-us.z64. The reference US input has MD5 2a0a8acb61538235bc1094d297fb6556. Use the private source provided for the project. Keep the ROMs, extracted English, emulator state and working images under private/.

Before adapting a feature, find the relevant ZeldaRET segment and runtime address for the US input. Compare against source and check the original bytes at each change. Keep an independent build for each option. For text and D-pad changes, inspect overlapping HUD elements, choices and player names. Check inventory, magic and minigame restrictions for arrow or mask shortcuts. Use a copy of the user's save to test changes to time or persistence.

For a requested BPS build, write to fresh private paths. Use ../majora-references/Flips/flips --create --bps with the normalized US source, target and BPS output. Apply the result with --apply to a fresh copy of the same source, then use cmp to verify exact reconstruction. Verify that a different source is rejected. Report the patch hash, tested options, any unrun checks and the next step in HANDOFF.md. Keep emulator tests distinct from static and patch round-trip checks.

---
name: majora-fa
description: Extract or prepare Persian localization of the Majora's Mask US N64 message tables in Majorsmaskfa.
---

Read the project README for the extraction command, scope and reference repositories. Use the existing checkout.

Run the extractor only with a local, authorized US cartridge dump supplied by the user. Keep ROM files and exports under the ignored `private/` directory. When no ROM is available, use `examples/message-references.json` for context and run the synthetic fixture tests.

Keep message ID, table and token order. Edit only `texts_fa` when authoring translations. Use Persian ک/ی and appropriate ZWNJ. Retain logical Unicode order for authoring. Treat player names, page breaks, choices, timing and button placeholders as layout constraints. Check any future in-game renderer against the Majora's Mask engine and measure actual glyph widths.

Use the OoT glossary, its font and shaping tools, and its regression workflow as references. Use the Majora's Mask tables and renderer when working with binary data. Verify extraction with `.venv/bin/python -m unittest discover -s tests -v`.

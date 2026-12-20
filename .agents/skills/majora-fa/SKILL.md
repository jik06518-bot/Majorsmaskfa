---
name: majora-fa
description: Extract or prepare Persian localization of the Majora's Mask US N64 message tables in Majorsmaskfa.
---

Read the project README for the extraction command, scope and reference repositories. Use the existing checkout.

The selected input is the original US cartridge. See docs/base.fa.md for byte order and checksums. Run the extractor with the local dump supplied by the user. Keep ROM files and exports under the ignored `private/` directory. When no ROM is available, use `examples/message-references.json` for context and run the synthetic fixture tests.

Use private/n64-us-redux-drive/translation-source.json for the integrated Redux build. Use the US catalog for a vanilla-only target. See HANDOFF.md for the 107 changed rows and the batches-redux workflow. Read docs/translator.fa.md and the relevant portion of docs/voices.fa.md and docs/glossary.fa.md. Validate each returned batch against the corresponding source batch with tools/translation_batches.py check and --complete. Use the full source for final coverage. For an older Redux translation, check the whole English parts array for each ID before carrying the translation over.

Keep message ID, table and token order. Edit only `texts_fa` when authoring translations. Use Persian ک/ی and appropriate ZWNJ. Retain logical Unicode order for authoring. Treat player names, page breaks, choices, timing and button placeholders as layout constraints. Check any future in-game renderer against the Majora's Mask engine and measure actual glyph widths.

Use the OoT glossary, its font and shaping tools, and its regression workflow as references. Use the Majora's Mask tables and renderer when working with binary data. Verify extraction with `.venv/bin/python -m unittest discover -s tests -v`.

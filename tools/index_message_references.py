"""List literal message IDs and their call sites in the ZeldaRET mm source."""

import argparse
from bisect import bisect_right
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess

from extract_messages import MM_SOURCE


CALL = re.compile(
    r"\b(?P<function>Message_(?:StartTextbox|ContinueTextbox))\(\s*[^,()]+,\s*"
    r"(?P<id>0[xX][0-9A-Fa-f]{1,4})\s*[,)]"
    r"|\b(?P<macro>MSCRIPT_CMD_(?:BEGIN_TEXT|CONTINUE_TEXT|PLAYER_TALK))\(\s*"
    r"(?P<macro_id>0[xX][0-9A-Fa-f]{1,4})\s*\)"
)
COMMENTS_AND_STRINGS = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"', re.DOTALL)


def build_index(source):
    revision = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()
    references = defaultdict(list)
    for path in sorted((source / "src").rglob("*.c")):
        if path.stem.endswith("_JPN"):
            continue
        code = path.read_text(encoding="utf-8")
        # Preserve offsets so each match still points to the original source line.
        code = COMMENTS_AND_STRINGS.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), code)
        newline_offsets = [match.start() for match in re.finditer("\n", code)]
        for match in CALL.finditer(code):
            message_id = int(match["id"] or match["macro_id"], 16)
            references[f"0x{message_id:04X}"].append({
                "file": path.relative_to(source).as_posix(),
                "line": bisect_right(newline_offsets, match.start()) + 1,
                "call": match["function"] or match["macro"],
            })
    if not references:
        raise ValueError(f"No literal message references were found in {source / 'src'}.")
    return {
        "format": "mmfa-message-references-v1",
        "source_commit": revision,
        "scope": "Literal call sites only. This is not a complete message table.",
        "entries": dict(sorted(references.items())),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mm-source", type=Path, default=MM_SOURCE)
    args = parser.parse_args()
    print(json.dumps(build_index(args.mm_source), ensure_ascii=False, indent=2))

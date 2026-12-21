"""Audit the two returned US archives against each other and the Redux adaptation."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from extract_messages import PROJECT
from translation_batches import BUTTON, TABLES, batches, check, read_json

PRIVATE = PROJECT / "private"


def from_zip(archive, name):
    # Read named JSON only, ignoring directory prefixes and report attachments.
    members = [m for m in archive.infolist() if ("/" + m.filename).endswith("/" + name)]
    if len(members) != 1 or members[0].file_size > 4 << 20:
        raise ValueError(f"Expected one {name} smaller than 4 MiB")
    return json.loads(archive.read(members[0]))


def audit_archive(archive, source):
    full = from_zip(archive, "translation.fa.json")
    combined = {key: [] for key in TABLES}
    count = 0
    omissions = []
    for name, group in batches(source, 40):
        group = json.loads(group)
        key = name.split("-")[0]
        batch = from_zip(archive, "batches/" + name)
        if set(batch) != {key}:
            raise ValueError(f"Wrong table in {name}")
        for (mid, parts), (dest, translated) in zip(
            group[key], batch[key], strict=True
        ):
            if mid != dest:
                raise ValueError(f"Unexpected ID {dest} in {name}")
            for index, (a, b) in enumerate(
                zip((s for s in parts if isinstance(s, str)), translated, strict=True)
            ):
                if (not a.strip() and a != b) or Counter(BUTTON.findall(a)) != Counter(
                    BUTTON.findall(b)
                ):
                    raise ValueError(f"{mid} placeholder mismatch")
                if a.strip() and not b.strip():
                    omissions.append((key, mid, index))
        combined[key].extend(batch[key])
        count += 1
    if full != combined:
        raise ValueError("Unified translation differs from the batches")
    return {k: dict(v) for k, v in full.items()}, count, omissions


def compare_terms(archive, merged):
    proposals = from_zip(archive, "approval-items.json")
    glossary = read_json(
        PROJECT.parent
        / "majora-references/ootfa-helper/guides/fa-localization/terminology/glossary.json"
    )
    inherited = from_zip(archive, "inherited-references-to-check.json")
    entries = {(row["source"], row["primary"]) for row in glossary["entries"]}
    for row in inherited:
        row["exact_pair_in_ootfa"] = (row["english"], row["persian"]) in entries
    lines = {key: "".join(parts) for key, parts in merged["messages"]}
    for row in proposals:
        term = row["suggested_fa"].strip()
        row["literal_matches_in_redux"] = [
            i for i, line in lines.items() if term in line
        ]
    return {"suggestions": proposals, "inherited": inherited}


def audit(first, second, final):
    us = read_json(PRIVATE / "n64-us/translation-source.json")
    redux = read_json(PRIVATE / "n64-us-redux-drive/translation-source.json")
    check(redux, [final], True)
    merged = read_json(final)
    with ZipFile(first) as z:
        old, count, omitted = audit_archive(z, us)
    with ZipFile(second) as z:
        reviewed, count2, omitted2 = audit_archive(z, us)
        diff = {
            i: (old[k][i], tr)
            for k in TABLES
            for i, tr in reviewed[k].items()
            if tr != old[k][i]
        }
        if diff != {
            d["id"]: (d["before"], d["after"]) for d in from_zip(z, "changes-v2.json")
        }:
            raise ValueError("Revisions differ from the supplied change log")
        terms = compare_terms(z, merged)
    summary = {
        "sha256": {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in (first, second, final)
        },
        "batch_counts": [count, count2],
        "version_changes": sorted(diff),
        "source_blanks": [omitted, omitted2],
        "adaptations": {},
        "redux_differences": {},
    }
    for key in TABLES:
        result = dict(merged[key])
        baseline = dict(us[key])
        summary["redux_differences"][key] = [
            i for i, orig in redux[key] if baseline.get(i) != orig
        ]
        summary["adaptations"][key] = [
            i for i, parts in result.items() if reviewed[key].get(i) != parts
        ]
    return summary, terms


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("first", "second", "final", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    summary, terms = audit(args.first, args.second, args.final)
    args.out.mkdir(mode=0o700)
    for name, report in (("review", summary), ("terms", terms)):
        (args.out / f"{name}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        )
    print(
        "Verified batches",
        summary["batch_counts"],
        "revised",
        len(summary["version_changes"]),
    )

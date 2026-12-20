"""Bundle only the two verified patches, checksums, local installer and font notices."""

import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT.parent / "majora-references"


def pack(folder, destination):
    manifest = (folder / "SHA256SUMS").read_text()
    entries = {}
    for family in ("vazirmatn", "arad"):
        name = f"MM-FA-Redux-{family}.bps"
        patch = folder / name
        data = patch.read_bytes()
        if (
            not data.startswith(b"BPS1")
            or f"{sha256(data).hexdigest()}  ./{name}" not in manifest.splitlines()
        ):
            raise ValueError(f"{name} failed verification")
        entries[name] = patch
    entries.update(
        {
            "SHA256SUMS": folder / "SHA256SUMS",
            "install.html": ROOT / "tools/install.html",
            "README-fa.txt": ROOT / "docs/install.fa.md",
            "licenses/Arad-OFL.txt": REF / "Arad/OFL.txt",
            "licenses/Vazirmatn-OFL.txt": REF / "vazirmatn/OFL.txt",
        }
    )
    with ZipFile(destination, "x", compression=ZIP_DEFLATED) as archive:
        for name, path in entries.items():
            archive.write(path, name)
    print(destination, sha256(destination.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    pack(args.folder, args.destination)

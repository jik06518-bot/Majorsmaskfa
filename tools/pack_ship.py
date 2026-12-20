"""Pack only generated HD textures, fresh profile settings, instructions and notices."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from pack_preview import REF, ROOT
from ship_hd import assets
from ship_profile import profile


def pack(folder, destination):
    files = {"README-fa.txt": ROOT / "docs/pc.fa.md"}
    for mod, family, source in (
        ("Arad", "arad", "Arad"),
        ("Vazir", "vazirmatn", "vazirmatn"),
    ):
        path = folder / f"{mod}.o2r"
        with ZipFile(path) as archive:
            count = 0
            for key, raw in assets(family):
                if archive.read(key) != raw:
                    raise ValueError(f"{mod} has an unexpected texture {key}")
                count += 1
            if count != 251 or len(archive.namelist()) != count:
                raise ValueError(f"Unexpected resource count for {mod}")
        files[f"fonts/{mod}.o2r"] = path
        files[f"licenses/{source}-OFL.txt"] = REF / source / "OFL.txt"
    for fps in (30, 60):
        name = f"{fps}/2ship2harkinian.json"
        path = folder / name
        if json.loads(path.read_text()) != profile({}, fps):
            raise ValueError(f"Unexpected settings in {path}")
        files[name] = path

    with ZipFile(destination, "x", compression=ZIP_DEFLATED) as out:
        manifest = []
        for name, path in files.items():
            data = path.read_bytes()
            out.writestr(name, data)
            manifest.append(f"{sha256(data).hexdigest()}  {name}\n")
        out.writestr("SHA256SUMS", "".join(manifest))
    print(destination, sha256(destination.read_bytes()).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    pack(args.folder, args.destination)

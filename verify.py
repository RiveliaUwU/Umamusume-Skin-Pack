"""Rebuild and verify the 1.3.0 server pack, optionally against a local ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config"
DLL = "ModUmamusumeSkin.dll"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read_config(name):
    return json.loads((CONFIG / name).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, help="Local v1.3 player ZIP")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-I", str(ROOT / "build.py")], check=True)
    data = (ROOT / "dist" / "ModUmamusumeSkin" / DLL).read_bytes()
    expected = (ROOT / "SHA256SUMS").read_text().split()[0]
    require(hashlib.sha256(data).hexdigest() == expected, "DLL checksum mismatch")
    ids = read_config("IDs-Pack.json")
    heads = read_config("db/CustomHeads/Heads.json")
    clothes = read_config("db/CustomClothing/Clothes.json")
    manifest = read_config("bundles.json")["manifest"]
    paths = {item["key"] for item in manifest}
    require(len(ids) == len(heads) == 10 and len(clothes) == 20, "Roster mismatch")
    require(len({i for c in ids.values() for i in c.values()}) == 80, "ID collision")
    require(read_config("IDs.json") == ids["oguricap"], "Oguri IDs changed")
    require(len(manifest) == len(paths) == 40, "Invalid manifest")
    refs = {h["path"] for h in heads.values()}
    for slug, char in ids.items():
        require(heads[char["head"]]["path"] == f"{slug}/heads/{slug}_head.bundle", slug)
        for part in ("top", "bottom"):
            matches = [c for c in clothes if c["suiteId"] == char[part + "suite"]]
            require(len(matches) == 1, slug)
            row = matches[0]
            require(row["outfitId"] == char[part + "outfit"] and
                    row[part + "Id"] == char[part] and row["type"] == part, slug)
            refs.add(row[part + "BundlePath"])
            if part == "top":
                require(row["handsId"] == char["hands"], slug)
                refs.add(row["handsBundlePath"])
    require(refs == paths, "Configuration and manifest disagree")
    print("Verified DLL checksum, 10 characters, 80 IDs and 40 bundle paths.")
    if args.archive:
        with zipfile.ZipFile(args.archive) as archive:
            prefix = "SPT_Runtime/user/mods/ModUmamusumeSkin/"
            names = archive.namelist()
            require(all(n.startswith(prefix) for n in names) and len(names)==len(set(names)), "Unexpected ZIP layout")
            require([n for n in names if n.lower().endswith(".dll")]==[prefix+DLL], "Unexpected DLL layout")
            require(archive.read(prefix + DLL) == data, "Pack DLL differs")
            for f in CONFIG.rglob("*.json"):
                key = f.relative_to(CONFIG).as_posix()
                require(json.loads(archive.read(prefix + key)) == read_config(key), key)
            for path in paths:
                with archive.open(prefix + "bundles/" + path) as bundle:
                    require(bundle.read(8) == b"UnityFS\0", path)
            require(archive.testzip() is None, "ZIP CRC error")
        print("Pack DLL is byte-identical. JSON, bundle headers and archive CRCs verified.")


if __name__ == "__main__":
    main()

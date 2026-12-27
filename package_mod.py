"""Package the server configuration and externally provided Unity bundles."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
PREFIX = "SPT_Runtime/user/mods/ModUmamusumeSkin/"
CONFIG = ROOT / "config"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundles", type=Path, help="Local bundles directory with 48 Unity files")
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / "verify.py")], check=True)
    pack = ROOT / "dist" / "UmaSkin-SPT5-1.3.5-Test.zip"
    manifest = json.loads((CONFIG / "bundles.json").read_text(encoding="utf-8"))
    files = {f.relative_to(CONFIG).as_posix(): f for f in CONFIG.rglob("*.json")}
    files.update({"README.md": ROOT / "docs" / "INSTALL.md",
                  "THIRD_PARTY.md": ROOT / "THIRD_PARTY.md",
                  "LICENSE": ROOT / "LICENSE",
                  "ModUmamusumeSkin.dll": ROOT / "dist/ModUmamusumeSkin/ModUmamusumeSkin.dll"})
    for entry in manifest["manifest"]:
        key = entry["key"]
        source = args.bundles / key
        with source.open("rb") as stream:
            if stream.read(8) != b"UnityFS" + bytes(1):
                raise ValueError(f"Invalid Unity bundle {source}")
        files["bundles/" + key] = source
    with zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, PREFIX + name)
    subprocess.run([sys.executable, str(ROOT / "verify.py"), str(pack)], check=True)
    print(pack)

if __name__ == "__main__":
    main()

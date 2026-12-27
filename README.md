# Umamusume Skin Pack 1.3.5

SPT 5.0.x cosmetic mod by Rivalia. The mod registers 12 heads for BEAR and USEC and 24 clothing options through WTT CommonLib 4.x. Ragman offers tops and bottoms at loyalty level 1 for 150 roubles each. Equipping a top selects its first-person arms.

**Mod GUID** `rivalia.umamusumeskin`

## Roster

Oguri Cap, Agnes Tachyon, Daiwa Scarlet, Hishi Amazon, Narita Brian, Symboli Rudolf, Tamamo Cross, T.M. Opera O, Tokai Teio, Inari One, Gold Ship and Stay Gold.

## Build and verification

Run these commands from the repository root with Python 3.10 or later. On Windows, replace `python3` with `py -3`. Only the standard library is needed for the server build.

```sh
python3 build.py
python3 verify.py
```

The output is `dist/ModUmamusumeSkin/ModUmamusumeSkin.dll`. The verifier rebuilds the DLL, compares its SHA-256 with SHA256SUMS and checks character IDs, outfits and bundle paths. To compare against a player archive, run the following command.

```sh
python3 verify.py UmaSkin-SPT5-1.3.5-Test.zip
```

## Source layout

- `build.py` generates the managed .NET assembly directly in Python. It defines the metadata tables, IL instructions, server entry point and registration calls. The project file supplies the version and wraps the Python command for MSBuild.
- `config/` contains the IDs, bundle manifest, head definitions and clothing registrations in English and French.
- [Mesh tools](mesh-tools/README.md) contains the offline conversion and adjustment scripts for Gold Ship and Stay Gold.
- [Installation](docs/INSTALL.md) covers the separate playable package.

## Packaging

The repository excludes the 3D assets, game libraries and compiled DLL. If you have the 48 authorized Unity bundles, pass the directory containing the character subfolders to the packaging script.

```sh
python3 package_mod.py /path/to/bundles
```

The script writes and verifies the player ZIP in `dist/`. The dependency metadata declares CommonLib 4.x. The assembly reference uses version 3.0.6 from the original build. Test loading with your installed version. Offline checks do not start SPT or validate live animations.

## License

The MIT license applies to the original code. See [third-party notices](THIRD_PARTY.md) for asset attribution and redistribution considerations.

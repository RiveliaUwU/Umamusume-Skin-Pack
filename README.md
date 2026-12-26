# Umamusume Skin Pack for SPT 5.0

This repository contains the server registration code and configuration for Rivalia’s **1.3.5 server pack**. It is intended for code review and reproducible builds. The source ZIP alone cannot install the skins.

The pack registers 10 heads for BEAR and USEC and 20 outfits through WTT CommonLib. Each top selects first-person arms and hands. Ragman offers tops and bottoms at loyalty level 1 for 150 roubles each.

**Roster**  
Oguri Cap, Agnes Tachyon, Daiwa Scarlet, Hishi Amazon, Narita Brian, Symboli Rudolf, Tamamo Cross, T.M. Opera O, Tokai Teio and Inari One.

## Build and verify

Use Python 3.10 or later. The build uses only the standard library. Run these commands from the repository root.

Windows
```powershell
py -3 build.py
py -3 verify.py
```

Linux or macOS
```sh
python3 build.py
python3 verify.py
```

The build produces `dist/ModUmamusumeSkin/ModUmamusumeSkin.dll`. The verification script rebuilds it and checks the SHA-256 digest, character IDs and manifest references. To compare it directly with an existing 1.3.5 player archive, supply its path.

```powershell
py -3 verify.py "C:\Downloads\ModUmamusumeSkin-SPT5-1.3.5.zip"
```

Expected DLL SHA-256
```text
d46a97977267bd01a9e5bd606cc62d064eebc2d62e59bff182dc655e6adbe9c8
```

## How registration works

`build.py` emits managed .NET intermediate language directly. The first section constructs metadata tables, method bodies and a PE32 container. The section starting at `start('ModUmamusumeSkin')` defines the metadata and server entry point. The build is self-contained. It consolidates the original emitter helpers and writes the standard PE layout directly in place of reading a separate template DLL.

At startup, the server resolves WTT CommonLib through dependency injection. The loader looks up the head and clothing registration services, tries the supported method signatures with and without a cancellation token, and waits for registration to finish. Registration errors propagate to the server.

| Field | Value in the test build |
| --- | --- |
| GUID | `rivalia.umamusumeskin` |
| Author | Rivalia |
| Pack version | 1.3.5 |
| Runtime mod version | `1.3.5` |
| Assembly version | `1.3.5.0` |
| SPT version range | `~5.0.0` |
| WTT dependency | `com.wtt.commonlib` version 4.x |
| Code license | `MIT` |

The project file supplies the version and wraps the Python build for MSBuild. The metadata class implements SPT 5.0 IModMetadata. There is no client plugin. Extract the player ZIP in the game root containing SPT_Runtime. The assembly reference for WTT was generated against 3.0.6 while the declared dependency is 4.x. Verify the target runtime before releasing. These offline checks do not start SPT or exercise game animations.

## Data layout

Copy the contents of `config/` beside the built DLL for a local development install. Supply the 40 authorized Unity bundles at the relative paths listed in `bundles.json`, under a sibling `bundles/` directory. Place the resulting mod folder in `SPT_Runtime/user/mods/` with a compatible WTT CommonLib installation.

The repository does not include game libraries, character meshes, textures, the hand reference model, Unity bundles or their original conversion pipeline. Building the DLL does not regenerate those files.

## License and credits

The original source code is offered under the [MIT License](LICENSE). See [third-party notices](THIRD_PARTY.md) for exclusions and release considerations. AI assistance was used for development, model adaptation, testing and documentation. This unofficial project is independent of Cygames and Battlestate Games.

See [release notes](CHANGELOG.md) and [optional mesh tools](mesh-tools/README.md).

# Umamusume Skin Pack 1.4.2 (SPT 5)

Use the .NET 10 SDK. The server and client each have a single mod identity, rivalia.umamusumeskin. The contracts and refs directories are for compilation and tests only. Never copy their contents into the game. Install WTT CommonLib 4.x separately.

## Build and test

Run from the root of this source tree. Put a copy of the 1.4.2 release in staging to supply the 48 character bundles and 11 voice banks. Alternatively use the 1.4.1 release, remove the previous client DLL, and run python3 voices/pack.py "Umamusume Skin pack.zip" staging with the original numeric-directory WAV archive. The source archive excludes third-party character and voice assets.

```sh
dotnet build server/ModUmamusumeSkin.csproj -c Release
dotnet build src/UmaDualRig.csproj -c Release
dotnet run --project checks/server
dotnet run --project test
dotnet run --project checks/run -- staging/BepInEx/plugins/UmaDualRig/Voices
cp server/bin/Release/net10.0/ModUmamusumeSkin.dll staging/SPT_Runtime/user/mods/ModUmamusumeSkin/
cp src/bin/Release/netstandard2.1/UmaDualRig.dll staging/BepInEx/plugins/UmaDualRig/
```

Package BepInEx and SPT_Runtime from staging. The root geometry scripts are retained for the 1.4.1 mesh work. No additional mesh processing is needed. The test harness simulates Unity and voice playback. See docs/INSTALL.md for manual checks. This release adds PMC selection and AI playback. Uma Elite Bosses 1.0.6 supplies the AI profiles separately.

# Umamusume Skin Pack 1.5.0 RC3

Dress your USEC or BEAR PMC as one of 12 Umamusume characters and choose a Japanese voice independently of the head. All 11 voice banks are included. Stay Gold is playable and can use any of them.

## RC3 helmet update

Adjusted the crown under detected helmets on all twelve models. Ear tips and unhelmeted meshes are unchanged. Only the helmet deformation was updated. The client DLL still reports RC2. Verify the top and rear of each helmet in game, especially around tied hair and ornaments.

## RC2 helmet update

The plugin now checks the Headwear slot alongside model names. All 12 hairstyles have a revised helmet shape. Supported helmets get extra clearance, with less hair movement under the shell. Ear tips are intentionally visible. Some accessories and hairstyles may still intersect the shell. Live testing is pending.

## What's new since 1.4.7

- No WTT CommonLib, Complicated Character Core or Fem Reshape Everything required.
- Characters blink, glance around, breathe and change expression during speech. Mouth movement follows the volume of UMA lines. Nearby shots and dropped items can make the ears twitch.
- Hair and tails sway with footsteps, turns and stops. Hair adjusts around recognized helmets and backpacks.
- Armor, tactical rigs, helmets and backpacks get visual fit adjustments on supported UMA models. Vest fit now defaults to 19.
- Native third-person arm animation stays in control when reloading or changing stance. Agnes Tachyon’s sleeves follow the wrists. First-person finger weighting has been refined.
- The plugin skips small, redundant animation updates on visible models and skips animation updates for hidden characters.

## Installation

1. Close the game, launcher and server. Back up your profile and existing mod folders.
2. For a clean install, move the old `BepInEx/plugins/UmaDualRig` and `SPT_Runtime/user/mods/ModUmamusumeSkin` outside the game. Remove legacy UmaVoices and UmaVoiceMenu copies if present.
3. Extract the full archive into the SPT root. Alternatively, apply the update archive directly over **1.5.0 RC2 only**. Use one download.
4. Start the server, launch the game, select your head and voice, and check Ragman's clothing offers.

Press **F2** for a voice sample. Edit `BepInEx/plugins/UmaDualRig/vest-fit.txt` and restart to adjust vest fit from 0 to 24. Zero turns off vest tightening. If using Uma Elite Bosses, use the 1.0.7 F3 NoWTT build. F3 controls that mod.

## Compatibility and feedback

The same server DLL passed registration tests with SPT 5.0.0 and 5.0.1 libraries. The client was built against 5.0.1. In-game verification is pending, including the 5.0.0 client and Fika. This is a release candidate.

Equipment detection depends on mesh names and attachment points. Some clipping can remain. Allow up to three seconds after swapping equipment. Speech animation follows audio intensity and can differ from exact pronunciation. Native breathing and fallback sounds can still play.

For issues, please include your SPT version, character, weapon, gear name and a side-view screenshot or short clip. Before removing the pack, switch back to a standard head, outfit and voice.

Unofficial fan mod by Rivalia. Umamusume: Pretty Derby belongs to Cygames. Escape from Tarkov belongs to Battlestate Games.


## Build and verification

Use .NET 10. Place client interop and BepInEx references from SPT 5.0.1 under ref/RaidOverhaul as shown in the project files. Use the SPT 5.0.0 Core, DI and Common server references in that directory for the older server baseline, plus SemanticVersioning. Build both s/src and s/server with dotnet build -c Release. Copy only the mod DLLs into the client and server folders of a beta 4 tree. Include the supplied vest-fit.txt.

With UnityPy and NumPy installed, run python v150/express.py beta4_bundles rc_changes and overlay the resulting heads and tops on those beta 4 bundles. To start from 1.4.7, first run v150/models.py on the original bundles and apply v150/sleeves.py to the Agnes top. The source archive contains no game assemblies, voice recordings or models.

Run dotnet run --project s/checks/fit and dotnet run --project s/checks/server -- 11. For the latter, rerun the Check.dll in a separate test directory with the corresponding SPT 5.0.1 dependencies. For s/checks/run provide mock BepInEx references under s/voices/refs per run.csproj, then pass the Voices directory and 11. Use python v150/verify_pose.py rc_changes beta4_bundles to compare wrist geometry. These checks are simulations, not a live game test.

After generating the RC1 heads run python v150/helmet.py rc1_bundles rc2_changes and overlay these 12 heads on the RC1 pack.

For RC3 install scipy alongside UnityPy and numpy and run python v150/crown.py rc2_bundles rc3_changes. Overlay those 12 heads on RC2.

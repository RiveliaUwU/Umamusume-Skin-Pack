# Gold Ship and Stay Gold conversion

These optional scripts reproduce the two new sets of bundles from the supplied source models and the existing 1.3.3 pack. They rely on specific bone names, UV layers, material order and Unity layouts. The original conversion of the first ten characters is outside this pipeline.

Use Python 3.12 and Blender 4.3.2. Create a fresh working directory outside the game and repository. Copy these scripts there. Run all commands from that working directory. Supply the following inputs separately.

- Extract the original 1.3.3 pack into `out/` so that `out/SPT_Runtime` exists.
- Extract `umamusume-gold-ship-race.zip` into `goldship/` and `umamusume-stay-gold-race.zip` into `staygold/`. Both directories should contain `source/` and `textures/`.

```sh
python -m pip install -r requirements.txt
blender -b -t 3 -P dump.py
python make.py
python hands132.py
python adjust.py
python grip134.py
python grip135.py
python lift.py
python improve.py
python testfinal.py
```

The stage numbers in script names reflect development history. Use the final folders `better/goldship` and `better/staygold`. Copy both into a separate copy of the old bundles directory alongside the original ten character folders. Run the repository's package_mod.py with that directory. The checked-in configuration already includes both new characters.

Optional checks and previews

- Run `python render.py` with EGL available for front views from the intermediate meshes.
- To run `python finalchecks.py`, place both player ZIPs named `UmaSkin-SPT5-1.3.3.zip` and `UmaSkin-SPT5-1.3.4-Test.zip` in the working directory. Extract the new ZIP over the isolated copy in `out/` first. The historical 1.3.4 script compares old bundles and inspects the new meshes, materials and prefabs.

The tests exercise synthetic rotations. Check aiming, reloading, clothing and hair in game.

## 1.3.5 support-hand patch

Start with a freshly extracted copy of the 1.3.4 player ZIP. Keep an untouched copy for comparison. Run the following commands from the mesh-tools directory, replacing the paths with your local directories. Apply the patch only once. It writes two first-person bundles in the working copy.

```sh
python support.py /path/to/working/SPT_Runtime/user/mods/ModUmamusumeSkin/bundles
python check_support.py /path/to/original /path/to/working
python ../package_mod.py /path/to/working/SPT_Runtime/user/mods/ModUmamusumeSkin/bundles
```

The comparison reports the 99th percentile of absolute edge length changes in mm for synthetic rotations about two axes. Columns show the original thumb and hand followed by the updated thumb and hand. This does not reproduce weapon IK.

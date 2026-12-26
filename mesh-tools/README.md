# Third-person hand adjustments

Optional offline tools for the original 1.3.0 pack. No assets are provided here. Run only on an isolated copy of that pack, never in the game directory. Tested with Python 3.12, UnityPy 1.25.4, NumPy 2.3.5 and SciPy 1.17.0.

Extract the unmodified pack in an empty working directory. From that directory run `python path/to/mesh-tools/fix.py`, followed by `python path/to/mesh-tools/validate.py`. The output under `corrected/` contains nine replacement upper-body bundles. The tests compare the 99th percentile of edge-length changes in millimetres for three synthetic flexion angles. They cannot reproduce actual in-game animations.

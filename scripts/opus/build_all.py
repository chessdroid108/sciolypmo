"""One-command rebuild of the whole Opus package for a caliper-measured backbone OD.

    cd scripts/opus
    python build_all.py --od 9.6            # full rebuild (~15 min on 2 cores)
    python build_all.py --od 9.6 --skip-centerline --skip-slice

Steps: centreline optimisation (independent of OD) -> jig (OD-specific troughs) -> hardware/
display/coupons -> reference + templates -> folding order/marking table -> renders -> slicing.
If the bend-radius gauge shows the rod cannot reach centreline R = 12.5 mm, also pass
--radius <R> (e.g. 10 or 15) and expect larger registration error (see centerline_metrics.json).
"""
import argparse
import subprocess
import sys


def run(*a):
    print(">>", " ".join(a), flush=True)
    subprocess.run([sys.executable, *a], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--od", type=float, required=True)
    ap.add_argument("--radius", type=float, default=None)
    ap.add_argument("--skip-centerline", action="store_true")
    ap.add_argument("--skip-slice", action="store_true")
    a = ap.parse_args()
    if a.radius is not None:
        import os
        os.environ["OPUS_BEND_RADIUS_MM"] = str(a.radius)
    if not a.skip_centerline:
        radii = ["8", "10", "12.5", "15", "17.5", "20"] + ([str(a.radius)] if a.radius is not None else [])
        run("centerline.py", "--radii", *sorted(set(radii), key=float))
    run("jig_export.py", "--od", str(a.od))
    run("build_parts.py", "--od", str(a.od))
    run("reference.py")
    run("sequence.py")
    run("render.py")
    if not a.skip_slice:
        tag = f"OD{a.od:.1f}".replace(".", "p")
        run("slice.py", tag)

"""Flat colour plan of a print file: the shadow-free reference for a critique pack.

    python scripts/run.py colour_plan.py accepted.3mf OUT_DIR [--rotate DEG] [--shift dx,dy]

Use it when the reference is your own earlier version (a v1 -> v2 rebuild, or the version the
user last accepted): the plan shows each pixel's top colour as the slicer prints it (sections
at every layer's mid-height), with no lighting, so the overlay compares shapes, not shading.
Writes colour_plan.png, background.png (for --ref-empty) and frame.json, whose "calib" goes
straight to critique_pack.py --calib. Pass the same --rotate and --shift to both scripts.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from critique_pack import Grid, WALL, floats, layer_map, load_model

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('model')
ap.add_argument('out', type=Path)
ap.add_argument('--rotate', type=float, default=0)
ap.add_argument('--shift', type=lambda s: floats(s, 2), default=[0, 0])
ap.add_argument('--px', type=float, default=8, help='pixels per mm')
ap.add_argument('--layer', type=float, default=0.2)
ap.add_argument('--margin', type=float, default=5, help='mm of wall around the part')
a = ap.parse_args()

parts = load_model(a.model, a.rotate, a.shift)
v = np.vstack([p[2] for p in parts])
lo, hi = np.floor(v[:, :2].min(0) - a.margin), np.ceil(v[:, :2].max(0) + a.margin)
g = Grid(lo[0], lo[1], hi[0], hi[1], a.px)
top, col = layer_map(parts, g, a.layer)
palette = np.array([p[1] for p in parts], float)
plan = np.where((top > 0)[..., None], palette[np.maximum(col, 0)], WALL).astype(np.uint8)
a.out.mkdir(parents=True, exist_ok=True)
Image.fromarray(plan).save(a.out / 'colour_plan.png')
Image.new('RGB', (g.W, g.H), tuple(int(c) for c in WALL)).save(a.out / 'background.png')
frame = {'calib': [-g.x0 * a.px, g.y1 * a.px, a.px, a.px], 'bounds_mm': [g.x0, g.y0, g.x1, g.y1],
         'rotate': a.rotate, 'shift': a.shift, 'model': str(a.model)}
(a.out / 'frame.json').write_text(json.dumps(frame, indent=1))
print(f"colour plan {g.W} x {g.H} px; --calib {','.join(f'{c:g}' for c in frame['calib'])} -> {a.out}")

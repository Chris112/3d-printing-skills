"""Known-bad and behaviour checks for drape() and flush_tops(): an element coloured over its whole
footprint with the higher of its dome and the wood (Vampire Coffin v2 'cover', 15 Oct 2026) leaves a
rim of the wood's flat top in its colour, which must fail; the same element draped must pass."""
import numpy as np
import manifold3d as m3
from relief_geometry import sweep, drape, footprint, top_height
from filament_project import check_parts, flush_tops, union, tm

wood = m3.Manifold.cube((30, 20, 5))
lining = m3.Manifold.cube((10, 20, 3.6)).translate((30, 0, 0))   # a 1.4 mm step down beside the wood
under = union([wood, lining])
path = np.c_[np.linspace(4, 36, 321), np.full(321, 10.)]
finger = sweep(path, 4.0, 4.0, 5.8, edge=1.0)
column = footprint(finger).extrude(20).translate((0, 0, -1))

# Known-bad: the higher of the finger's dome and the surface beneath, all in the finger's colour.
cover = union([finger, under ^ column])
bad = [('wood', 1, wood - column), ('red', 2, lining - column), ('frank', 3, cover)]
found = flush_tops(bad)
assert {frozenset(f['colours']) for f in found} >= {frozenset({'wood', 'frank'})}, found
try:
    check_parts(bad); raise AssertionError('check_parts passed a colour lying flush on the wood')
except ValueError as e:
    assert 'flush' in str(e), e
check_parts(bad, allow_flush=[(f['colours'][0], f['colours'][1]) for f in found])   # deliberate inlays can opt out

# Draped: rises 0.2 mm from what it covers at its edge, keeps its 5.8 mm crest, never flush.
draped = drape(finger, 1.0, under)
good = [('wood', 1, wood - column), ('red', 2, lining - column), ('frank', 3, draped)]
assert flush_tops(good) == [], flush_tops(good)
check_parts(good)
x = np.linspace(4, 36, 129)   # the straight run, across the wood and the step onto the lining
xy = np.c_[np.repeat(x, 41), np.tile(np.linspace(8.1, 11.9, 41), len(x))]
lift = top_height(draped, xy) - top_height(under, xy)
assert lift.min() > .19, lift.min()
crest = top_height(draped, np.c_[np.linspace(6, 34, 50), np.full(50, 10.)])
assert abs(crest - 5.8).max() < .02, crest
tm(draped)   # exports without collapsed faces

# Running off the wood onto the bed, draping only raises: past the edge it keeps its own 1 mm side
# wall instead of dropping to the lip (a 0.2 mm sliver that later booleans collapsed).
claw = sweep(np.c_[np.full(161, 15.), np.linspace(10, 26, 161)], 4.0, 4.0, 5.8, edge=1.0)
off = drape(claw, 1.0, wood); tm(off)
past = np.c_[np.full(20, 13.1), np.linspace(21, 25, 20)]
assert (top_height(off, past) >= top_height(claw, past) - .02).all(), top_height(off, past)   # mesh interpolation only
print('PASS: cover-style flat rim fails, allow_flush opts out, draped element clears its bed by the lip')

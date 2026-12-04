"""Behavioral checks for critique_pack.raster; run with the skill's run.sh."""
import numpy as np
from critique_pack import Grid, raster, blobs


def box(x0, y0, x1, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)


# One square frame, 2.03-17.97 mm outside and 6.03-13.97 mm inside, written three ways. A slice can come
# back as any of them: a ring with a hole, abutting pieces, or one outline once something cuts the ring.
g = Grid(0, 0, 20, 20, 10)
ring = [box(2.03, 2.03, 17.97, 17.97), box(6.03, 6.03, 13.97, 13.97)[::-1]]
bands = [box(2.03, 2.03, 6.03, 17.97), box(13.97, 2.03, 17.97, 17.97), box(6.03, 2.03, 13.97, 6.03), box(6.03, 13.97, 13.97, 17.97)]
outer, hole = box(2.03, 2.03, 17.97, 17.97), box(6.03, 6.03, 13.97, 13.97)[::-1]
keyhole = [np.vstack([outer, outer[:1], hole[[3, 0, 1, 2, 3]], outer[:1]])]  # zero-width slit into the hole
expected = 160 * 160 - 80 * 80  # pixel centres 2.05..17.95 less 6.05..13.95
for name, polys in [('ring with hole', ring), ('abutting bands', bands), ('keyhole outline', keyhole)]:
    got = raster(polys, g)
    assert got.sum() == expected, (name, int(got.sum()), expected)
    assert (got == raster(ring, g)).all(), name

# Fit zones come from a flag's own pixels. A frame ring's bounding box covers the opening it surrounds;
# judged by that box, every flag on the frame failed as fit-critical (Halloween v2 had to patch around it).
g = Grid(0, 0, 40, 40, 10)
frame = raster([box(2, 2, 38, 38), box(8, 8, 32, 32)[::-1]], g)
opening = np.zeros_like(frame); opening[g.sub((10, 10, 30, 30))] = True
everywhere = np.ones_like(frame)
zones = [('opening', opening), ('', everywhere)]
assert [b[5] for b in blobs(frame, g, 0, 1, zones)] == [''], 'a ring around the opening is information'
inside = raster([box(18, 18, 22, 22)], g)
assert [b[5] for b in blobs(inside, g, 0, 1, zones)] == ['opening'], 'a flag in the opening is fit-critical'
changed = np.zeros_like(frame); changed[g.sub((0, 0, 40, 6))] = True
strip = raster([box(4, 1, 30, 5)], g)
assert [b[5] for b in blobs(strip, g, 0, 1, [('opening', opening), ('', ~changed)])] == [None], \
    'a flag wholly inside a --changed area is a requested change'
print('test_critique_pack OK')

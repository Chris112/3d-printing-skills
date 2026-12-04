"""Known-bad tests for relief_checks: the 'set' groove must fail and the draped element pass; a speck
of colour on another's top must fail; two rods 0.5 mm apart must fail and overlapping rods pass; the
grain-style 1 mm x 0.4 mm engraving passes; clusters are attributed to the Painter step they sit in."""
import numpy as np
import manifold3d as m3
from relief_paint import Painter, densify, dome
from relief_geometry import sweep, cs
from relief_checks import top_maps, grooves, colour_islands, hairline_gaps, attribute

WOOD = [(0, 0), (30, 0), (30, 20), (0, 20)]
CROSS = [(10, 7), (20, 7), (20, 13), (10, 13)]


def parts_of(art):
    return [(c, s) for c, s in art.by_colour().items()]


# Known-bad: the cross 'set' into the wood digs a 4 mm groove round its low edge.
bad = Painter(); bad.fill('wood', WOOD, 5.0, 3, 1.0, 'union', name='wood'); bad.fill('yellow', CROSS, 5.8, 1.2, 1.0, 'set', name='cross')
maps = top_maps(parts_of(bad))
found = attribute(grooves(maps), bad.steps)
assert found and found[0]['depth_mm'] > 2 and 'cross' in found[0]['elements'], found

# Draped: no groove, no islands, no gaps.
good = Painter(); good.fill('wood', WOOD, 5.0, 3, 1.0, 'union', name='wood'); good.fill('yellow', CROSS, 5.8, 1.2, 1.0, 'drape', name='cross')
maps = top_maps(parts_of(good))
assert grooves(maps) == [], grooves(maps)
assert colour_islands(maps)['islands'] == [], colour_islands(maps)
assert hairline_gaps(maps) == [], hairline_gaps(maps)

# A deliberate 1 mm wide, 0.4 mm deep engraving in its own colour passes (below depth, and ignorable).
grain = Painter(); grain.fill('wood', WOOD, 5.0, 3, 1.0, 'union', name='wood')
grain.recess('brown', cs(densify([(5, 9.5), (25, 9.5), (25, 10.5), (5, 10.5)])), .4, .6, name='grain')
maps = top_maps(parts_of(grain))
assert grooves(maps) == [], grooves(maps)
deep = Painter(); deep.fill('wood', WOOD, 5.0, 3, 1.0, 'union', name='wood')
deep.recess('brown', cs(densify([(5, 9.5), (25, 9.5), (25, 10.5), (5, 10.5)])), 2.0, .6, name='carving')
maps = top_maps(parts_of(deep))
assert grooves(maps) and grooves(maps, ignore=('brown',)) == [], 'a 2 mm deep cut is a groove unless its colour is allowed'

# Two domes meeting edge to edge by union (a bat body against the coffin's dome) leave a sloped valley: not a groove.
meet = Painter(); meet.fill('black', [(0, 0), (12, 0), (12, 20), (0, 20)], 3.6, 1.8, 1.5, 'union', name='bat body')
meet.fill('wood', [(12, 0), (30, 0), (30, 20), (12, 20)], 5.0, 3, 1.0, 'union', name='coffin')
maps = top_maps(parts_of(meet))
assert grooves(maps) == [], grooves(maps)
assert hairline_gaps(maps) == [], hairline_gaps(maps)

# A sunk 4 mm band beside the wood ('set', a deliberate step) is wider than a groove and passes; a 1.6 mm
# strip of it left between the wood's step and a finger lying across it passes too (sloped finger side).
band = Painter(); band.fill('wood', WOOD, 5.0, 3, 1.0, 'union', name='wood')
band.put('red', cs(densify([(0, 8), (30, 8), (30, 12), (0, 12)])), cs(densify([(0, 8), (30, 8), (30, 12), (0, 12)])).extrude(3.6), 'set', name='lining')
assert grooves(top_maps(parts_of(band))) == [], grooves(top_maps(parts_of(band)))

# Known-bad: a claw tip 0.6 mm from the next finger, both draped on the wood: a deep narrow slot over the wood.
near = Painter(); near.fill('wood', WOOD, 2.0, 3, 1.0, 'union', name='wood')   # a low lid: the slot floor is 2 mm below the crests
near.put('frank', None, sweep(np.c_[np.linspace(5, 15, 101), np.full(101, 8.)], 4.0, 4.0, 5.8, edge=1.0), 'drape', 1.0, name='finger')
near.put('black', None, sweep(np.c_[np.linspace(5, 15, 101), np.full(101, 11.6)], 2.2, 1.0, 6.0, edge=1.0), 'drape', 1.0, name='claw')
maps = top_maps(parts_of(near))
slot = attribute(hairline_gaps(maps), near.steps)
assert slot and not slot[0]['empty'] and {'finger', 'claw'} & set(slot[0]['elements']), slot
assert grooves(maps) == [], grooves(maps)

# Known-bad: a 0.5 mm2 speck of red on the wood's top.
speck = Painter(); speck.fill('wood', WOOD, 5.0, 3, 1.0, 'union', name='wood'); speck.dot('red', 15, 10, .4, 5.2, 5.0, mode='set', name='speck')
maps = top_maps(parts_of(speck))
isl = attribute(colour_islands(maps)['islands'], speck.steps)
assert isl and isl[0]['colour'] == 'red' and 'speck' in isl[0]['elements'], isl

# Known-bad: two 2 mm rods 0.5 mm apart leave a 10 mm x 0.5 mm slot; overlapping or 2 mm apart they pass.
def rods(gap):
    a = sweep(np.c_[np.linspace(5, 15, 101), np.full(101, 10.)], 2.0, 2.0, 3.0, edge=.5)
    b = sweep(np.c_[np.linspace(5, 15, 101), np.full(101, 12. + gap)], 2.0, 2.0, 3.0, edge=.5)
    return top_maps([('a', a), ('b', b)])
assert hairline_gaps(rods(.5)), 'a 0.5 mm slot between rods must fail'
assert hairline_gaps(rods(-.5)) == [], hairline_gaps(rods(-.5))
assert hairline_gaps(rods(2.0)) == [], hairline_gaps(rods(2.0))
print('PASS: set groove fails and names the cross; drape, union valley, sunk band and engraving pass; colour speck, empty slot and near-touch slot fail')

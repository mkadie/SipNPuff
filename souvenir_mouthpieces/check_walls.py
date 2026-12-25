# SPDX-License-Identifier: MIT
"""How thin does the wall get between breath and the outside? A leak would spoil the reading."""
from manifold3d import Manifold

import souvenir as s

LIMIT = 0.8             # two lines of a 0.4 mm nozzle
bad = False
for name in ("chicken", "pig"):
    part = s.PARTS[name]()
    slab = Manifold.cube((60, 60, 38.0), True).translate((0, 0, 20.2))     # z 1.2 to 39.2
    empty = (slab - part).decompose()                  # the air: outside, and breath inside
    inside = min(empty, key=lambda m: m.bounding_box()[3])
    outside = max(empty, key=lambda m: m.bounding_box()[3])
    gap = inside.min_gap(outside, 5)
    bad |= gap < LIMIT
    print("{}: thinnest wall {:.2f} mm (at least {})".format(name, gap, LIMIT))
raise SystemExit(bad)

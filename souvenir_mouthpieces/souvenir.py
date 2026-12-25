# SPDX-License-Identifier: MIT
"""Souvenir mouthpieces: a chicken and a pig that you kiss to make a device talk.

    python -m pip install manifold3d numpy
    python souvenir.py            writes stl/*.stl, each already in its print orientation

One person gets the animal and a new finger cot. Breath meets only those two. The holder
stays on the machine. No supports, no screws, no glue. All sizes in millimetres.
"""
import math
import os
import struct

import numpy as np
from manifold3d import CrossSection, Manifold, OpType

# --- Change these to suit ---
joint_clear = 0.15      # total clearance of your printer, as for any joint
cot_wall = 0.08         # one layer of the finger cot
spigot_d = 20.0         # where the cot stretches over; use cot_gauge.stl to choose
taper = 1.0 / 16        # the spigot gets this much thinner per mm, so any fit wedges tight
seat = 9.0              # how deep the spigot goes into the holder
hole = 3.6              # widest opening at the lips: too small for a cot to pass

SPIGOT = 16.0           # length of the spigot
SEG = 96
_ADD, _SUB = OpType.Add, OpType.Subtract


def turned(profile):
    """A solid from (radius, height) points, starting and ending on the axis."""
    return Manifold.revolve(CrossSection([profile]), SEG)


def rod(d, z0, z1, x=0, y=0, d2=None):
    return Manifold.cylinder(z1 - z0, d / 2, (d if d2 is None else d2) / 2, 48).translate(
        (x, y, z0))


def ball(r, x, y, z):
    return Manifold.sphere(r, 32).translate((x, y, z))


def hull(*parts):
    return Manifold.batch_hull(list(parts))


def belly(z, out):
    """Outside radius of the round belly at height z, or that less a wall ``out``."""
    return 15.6 * math.sqrt(max(0, 1 - ((z - 24) / 17) ** 2)) - out


def rounded(r, z, by=1.6, steps=5):
    """The rim of the lips: a quarter circle instead of an edge."""
    a = [math.pi / 2 * i / steps for i in range(steps + 1)]
    return [(r - by + by * math.cos(t), z - by + by * math.sin(t)) for t in a]


def animal(neck, lips):
    """What every animal shares: spigot, belly and neck. Not yet hollow."""
    r1, r0 = spigot_d / 2, (spigot_d - SPIGOT * taper) / 2
    at = lambda z: r0 + (r1 - r0) * z / SPIGOT
    return turned([
        (0, 0), (r0 - 1.2, 0), (at(1.2), 1.2),              # chamfer: nothing to cut the cot
        (at(10.2), 10.2), (at(10.2) - 1.2, 11.4),           # groove for the cot's rolled rim
        (at(10.2) - 1.2, 13.2), (at(14.8), 14.8), (r1, SPIGOT),
        (15, SPIGOT + 15 - r1)] + [(belly(z, 0), z) for z in np.linspace(22.5, 36.5, 15)]
        + [(neck + 1.2, 37.6), (neck + 0.3, 38.6), (neck, 40)] + lips)


def hollow(z_roof):
    """Hollow belly with an even wall, and 45 degree roofs above it and below the lips."""
    wall = 1.8
    return turned([(0, -1), (6.2, -1), (6.2, 15.4), (13.2, 22.4)]
                  + [(belly(z, wall), z) for z in np.linspace(24, 32, 9)]
                  + [(4, 32 + belly(32, wall) - 4), (4, z_roof), (0, z_roof + 4)])


def tail():
    """A ring for a key or a cord. Its underside rises at 45 degrees."""
    ring = hull(rod(8.4, 28.2, 30.6, y=-17.6), rod(4, 16.2, 17, y=-8), rod(8, 25, 30.6, y=-10))
    return ring, rod(4, 10, 45, y=-17.7)


def eyes(x, y):
    """Two eyes sunk straight down into the slope, so they need no support, and the plastic
    to leave behind each one inside the belly, so that they do not leak."""
    z = belly_top(x, y) - 1.1
    sunk = [rod(3.2, z, 40, s * x, y) for s in (-1, 1)]
    behind = [rod(6.4, z - 1.4, 40, s * x, y) + rod(0.1, z - 4.6, z - 1.4, s * x, y, d2=6.4)
              for s in (-1, 1)]
    return sunk, Manifold.batch_boolean(behind, _ADD)


def belly_top(x, y):
    """Height of the upper belly above the point (x, y)."""
    return 24 + 17 * math.sqrt(1 - (math.hypot(x, y) / 15.6) ** 2)


def pig():
    solid = animal(7.2, [(7.2, 45.6), (9.4, 47.8)] + rounded(9.4, 52) + [(0, 52)])
    ears = [hull(ball(1.4, s * 8.5, -1.5, 32), ball(1.6, s * 12.6, 2.5, 30.6),
                 ball(1.6, s * 12.8, -5.5, 30), ball(1.3, s * 13.4, 0.5, 38.4)) for s in (-1, 1)]
    ring, ring_hole = tail()
    solid = Manifold.batch_boolean([solid, ring] + ears, _ADD)
    sunk, behind = eyes(4.8, 9.4)
    cuts = [hollow(43.4) - behind, ring_hole] + sunk
    cuts += [hull(rod(hole, 43, 60, s * 3.7, 0.9), rod(hole, 43, 60, s * 3.7, -0.9))
             for s in (-1, 1)]                                              # nostrils
    return Manifold.batch_boolean([solid] + cuts, _SUB)


def oval(x, y, z0, z1):
    return Manifold.cylinder(z1 - z0, 1, 1, 64).scale((x, y, 1)).translate((0, 0, z0))


def chicken():
    solid = animal(7.0, [(7.0, 41), (0, 41)])
    # An open beak, squawking at the sky: round below, oval above, longer at the back.
    # The rim is built up from ever smaller ovals, so that no edge meets the lips.
    rim = [oval(8.1 - 1.7 * (1 - math.cos(t)), 7.2 - 1.7 * (1 - math.cos(t)), 0, 0.05)
           .translate((0, 0, 1.7 * math.sin(t) - 1.7)).rotate((-20, 0, 0))
           .translate((0, 0, 52)) for t in np.linspace(0, math.pi / 2, 6)]
    solid = solid + hull(oval(7, 7, 40, 41), *rim)
    comb = CrossSection([[(-13, 26), (-15.6, 31), (-15.6, 36.6), (-12.8, 36), (-12, 40.6),
                          (-9.6, 38.8), (-8.2, 43), (-6.2, 40.5), (-2, 30), (-6, 24)][::-1]
                         ]).offset(0.7)
    comb = Manifold.extrude(comb, 4.4).translate((0, 0, -2.2)).transform(
        np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))        # drawn as (y, z)
    wings = [hull(ball(0.6, s * 11, 4, 19), ball(0.6, s * 11, -5, 19.5),
                  ball(1.3, s * 17, 2.5, 26), ball(1.3, s * 16.6, -9, 30.5),
                  ball(0.6, s * 11, 4, 31)) for s in (-1, 1)]
    wattle = [hull(ball(0.8, s * 2.2, 11.5, 21), ball(1.9, s * 2.4, 15.9, 27),
                   ball(0.8, s * 1.6, 9.5, 36)) for s in (-1, 1)]
    ring, ring_hole = tail()
    solid = Manifold.batch_boolean([solid, comb, ring] + wings + wattle, _ADD)
    sunk, behind = eyes(7.6, 8.0)
    cuts = [hollow(43.0) - behind, ring_hole] + sunk
    cuts += [hull(rod(hole, 42, 60, 2.2, s * 2.7), rod(hole, 42, 60, -2.2, s * 2.7))
             for s in (-1, 1)]                                  # the bar between is the tongue
    return Manifold.batch_boolean([solid] + cuts, _SUB)


def holder():
    """Stays on the machine. Printed with its mouth on the bed and the tube barb up."""
    r1, r0 = spigot_d / 2, (spigot_d - SPIGOT * taper) / 2
    fit = (2 * cot_wall + joint_clear) / 2                      # per side
    mouth = r0 + (r1 - r0) * seat / SPIGOT + fit
    deep = r0 + fit
    solid = turned([(0, 0), (13, 0), (13.4, 0.4), (13.4, 33), (5, 41.4), (3.4, 43), (3.4, 44),
                    (3.97, 44.6), (3.24, 56), (0, 56)])
    cut = turned([(0, -1), (mouth + 0.5, -1), (mouth + 0.5, 0), (mouth, 0.5), (deep, seat),
                  (11, seat + 11 - deep), (11, 31), (2, 40), (2, 57), (0, 57)])
    # sloped ends, so that the finger grooves need no support
    grips = [hull(rod(2.4, 4, 27, 14.3), rod(0.2, 1, 30, 14.9)).rotate((0, 0, i * 30))
             for i in range(12)]
    return Manifold.batch_boolean([solid, cut] + grips, _SUB)


def cot_gauge():
    """Three widths. Take the widest one that the cot goes over easily and still grips."""
    solid = turned([(0, 0), (10.6, 0), (11, 0.4), (11, 8), (10, 9), (10, 17), (9, 18), (9, 25.4),
                    (8.4, 26), (0, 26)])
    return solid - rod(12, -1, 40)


def save(part, name):
    mesh = part.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    v = v - [0, 0, v[:, 2].min()]
    t = v[np.asarray(mesh.tri_verts)].astype("<f4")
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype("<f4")
    record = np.zeros(len(t), np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    record["n"], record["v"] = n, t.reshape(-1, 9)
    with open(os.path.join("stl", name + ".stl"), "wb") as f:
        f.write(name.encode().ljust(80, b" ") + struct.pack("<I", len(t)) + record.tobytes())


PARTS = {"chicken": chicken, "pig": pig, "holder": holder, "cot_gauge": cot_gauge}

if __name__ == "__main__":
    os.makedirs("stl", exist_ok=True)
    made = {name: make() for name, make in PARTS.items()}
    for name, part in made.items():
        x0, y0, z0, x1, y1, z1 = part.bounding_box()
        print("{:10} {:5.1f} x {:4.1f} x {:4.1f} mm  {:5.2f} cm3  about {:4.1f} g PETG  "
              "pieces {}  {}".format(name, x1 - x0, y1 - y0, z1 - z0, part.volume() / 1000,
                                     part.volume() * 0.00127, len(part.decompose()),
                                     part.status().name))
        save(part, name)
    # Do they fit? The holder is upside down, with its mouth at the spigot's height ``seat``.
    placed = made["holder"].rotate((180, 0, 0)).translate((0, 0, seat))
    for name in ("chicken", "pig"):
        print(name, "in holder: overlap {:.3f} mm3, must be 0".format(
            (made[name] ^ placed).volume()))

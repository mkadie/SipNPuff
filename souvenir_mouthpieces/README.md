# Souvenir mouthpieces: a chicken and a pig

*Test design V0.2, 2026-12-25. It passes the checks below on a computer. **Nothing has been printed yet, and nobody has breathed
through one.***

> **I kissed a pig and made it talk.**

One visitor gets one animal and one new finger cot, uses it, and **takes it home**. Nothing that has been in a mouth is washed,
shared or recycled, and there is no assembly work for the staff.

![The chicken and the pig, from the front, from above, from the side, and cut open](souvenir.png)

## How it works

```
 lips ─► snout or beak ─► hollow animal ─► finger cot │ holder ─► tube ─► sensor
         └────────── one person's, goes home ───────┘ └── stays, never meets breath ──┘
```

* **The pig:** you kiss the snout and breathe through the nostrils. **The chicken:** an open beak, squawking at the sky.
* The **finger cot** stretches over the animal's other end, with its rolled rim in the groove. Leave about 25 mm of it unrolled and
  slack.
* Push the animal into the **holder**. Both are slightly tapered, so the cot itself is squeezed into the seal. **No screws, no glue.**
* The holder's barb has the size of the V0.1 rear shell for 1/4" tube.
* No opening at the lips is wider than 3.6 mm, so a loose cot cannot be breathed in.
* The tail is a key ring.

This differs from the [V0.1 air isolator](https://github.com/mkadie/LowCostAirIsolator), where breath also passes through half of the screwed housing. The idea of a slack finger cot
as the membrane is the same.

## Print the test

`test_plate_H2D.3mf` opens in Bambu Studio, set up for an H2D with a 0.4 mm nozzle, PETG HF and the textured plate. Or use the files in `stl/`; they
already stand the right way up.

| | |
|---|---|
| supports, brim | **none, and set brim to "No-brim"**: left on *Auto*, the slicer may add one, and its edge can cut the cot |
| walls | 3 |
| plastic | PETG for the first tests |
| test plate, all four parts | 1 h 30, 35 g |

| part | size | plastic | printed alone |
|---|---|---|---|
| chicken | 37 × 40 × 54 mm | 10.3 g | 57 min |
| pig | 31 × 37 × 52 mm | 10.1 g | 54 min |
| holder | 27 × 27 × 56 mm | 10.0 g | 51 min |
| cot gauge | 22 × 22 × 26 mm | | |

**Two colours without waste:** pause at 39 mm and change to orange for the beak.

**What to find out, in this order**

1. **Does the cot fit?** Try it on the gauge: 18, 20 and 22 mm. Then set `spigot_d` in `souvenir.py` to the one that is easy but grips, and
   print again. 20 mm is a guess.
2. **Does it seal?** Fit it, blow gently, hold. The reading should fall slowly, not drop.
3. **Do a soft sip and a soft puff read as well** as with the V0.1 isolator?
4. **Can a stranger put the cot on**, from a picture, in under a minute? And someone with one good hand?
5. **Is it nice in the mouth?** Any rough spot at the lips is a fault.
6. Pull it out twenty times. Does the cot tear, or stay behind in the holder?

## Checked on the computer

| | chicken | pig | holder |
|---|---|---|---|
| no overhang over 45°, flat on the bed | yes | yes | yes |
| closed surface, one piece | yes | yes | yes |
| thinnest wall between breath and outside | 1.3 mm | 1.4 mm | |
| goes into the holder without touching plastic | yes | yes | |

`python souvenir.py` rebuilds the parts and `python check_walls.py` measures the walls. An early version had only 0.3 mm behind the eyes, and would
probably have leaked. There is no STEP file yet: the CAD program that makes them could not run on this computer.

## Who puts the cot on?

**The visitor**, and that removes most of the work. A picture card, hand gel first, and the cot taken from the box with clean fingers. A
helper with gloves does it for whoever cannot. Then the visitor pushes the animal into the holder themselves.

## Making many: the numbers for an H2D

From Bambu Studio, 0.2 mm layers, 3 walls, PETG HF:

| on one plate | time | each |
|---|---|---|
| 1 | 0 h 57 | 57 min |
| 6 | 2 h 24 | 24 min |
| **30** | **11 h 31** | **23 min** |

**One printer makes about 60 a day, however the plate is emptied.** A plate of 30 lasts through a night or a working day. So:

| | hands-on | makes | costs |
|---|---|---|---|
| **Change the plate morning and evening**, with a second build plate | about 10 minutes, twice a day | about 60 a day | one spare plate |
| **Automatic clearing** | nearly none, in theory | about 60 a day | a kit, and a subscription |

**For these mouthpieces, automation saves about twenty minutes a day and prints no more of them.** It is worth it if you want it anyway: for short
jobs of many kinds, or to run for days while you are away.

| what exists for the H2D | |
|---|---|
| **FarmLoop** | a kit for closed printers. The bed of the H2D only moves up and down, so **the print head pushes the cooled parts out through the open front** ([SimplyPrint](https://simplyprint.io/compatibility/bambu-lab-h2d-farmloop)). The price was not on the pages we could read |
| **SimplyPrint AutoPrint** | starts the next job when the plate is clear. [Pro plan, $9.99 a month](https://simplyprint.io/pricing). For the H2D it uses LAN-only mode, and cannot yet choose which nozzle each colour goes to |
| **Plate changers** such as SwapMod | made for other models; we found none for the H2D |

**Things to watch.** These parts are tall and stand on a small ring, about 1 cm². That makes them easy to push off, and also **easy to knock over
while printing**: one loose pig can ruin the plate. If the clearing fails and nobody notices, the next print starts on top of the last. Try ten plates by
hand first and count failures. Print the parts one row at a time (6, in 2 h 24) if you automate: a failure then costs six, not thirty.

## What one costs

| | now, V0.1 isolator | animal |
|---|---|---|
| plastic | $0.65 | $0.26 |
| finger cot | $0.08 | $0.08 |
| screws | $0.06 | none |
| putting it together | $1.00 | **the visitor does it** |
| taking off the plate, bagging | $0.28 | about $0.28 |
| **each** | **about $2.10** | **about $0.65** |

With the V0.1 cost model's own prices: $25 a kilogram, $20 an hour. 100 animals are 1 kg of plastic and 38 hours of printing.

## Moulding, paper, or printing?

| | good for | cost | catch |
|---|---|---|---|
| **Printing** | now, and up to a few thousand | $0.65 each | layer lines at the lips. Fine for one person, once; never shared |
| **Injection moulding** | many thousands; smooth, polypropylene | a mould about $3,000 to $12,000, then $0.60 to $4 each ([one maker's figures](https://lanpdt.com/low-volume-injection-molding-cost/)) | **it is not cheaper each than printing**, so the mould never pays for itself on cost. This hollow shape cannot be moulded in one piece either |
| **Paper mouthpieces** | crowds, and the cheapest | $0.14 to $0.86 each, bought | nobody keeps one. To try: a printed animal as a *collar* on a paper tube |

**So: print.** Paper is worth one afternoon's test. Moulding is worth another look only for smoothness, or if thousands are wanted.

## Before a visitor uses one

- [ ] an infection-control professional has seen it
- [ ] **no brass nozzle**: brass contains some lead. Use hardened or stainless steel, a clean nozzle, and natural or known-safe filament
- [ ] nobody's lips meet a rough edge
- [ ] each one bagged straight from the plate, with clean hands
- [ ] a tag: *"One person only. Not a toy for children under 3."* Ears and combs are small parts if they break
- [ ] finger cots are nitrile, **not latex**

## Where it is going

[Chickens and pigs: draft for discussion, mid-January 2027](../docs/discussion/2027-01-chickens-and-pigs.md). The study that would use them
is the [Breath Library](https://github.com/mkadie/Assistive_Device_Studies/blob/main/studies/breath-library/README.md).

## Next

1. Print the test plate and answer the six questions.
2. Then: a smaller, lighter version; a smile for the pig; a flapping comb, if someone insists.

MIT, like the rest of this repository. The shapes are new; only the tube barb was measured from the V0.1 isolator, a separate design by
@JoshDesigns under its own licence. Designed with an AI system (Claude, Anthropic) under the direction of Michael "T-Rex" Kadie.

# Chickens and pigs: draft for discussion

> **To discuss: mid-January 2027.** Drafted 2026-12-25 for review by Michael "T-Rex" Kadie. **A draft, not a decision, unless marked
> decided. Nothing new here has been built, printed or tried with a visitor.**

## The plan in short

1. **Start with rubber chickens, at Challenger Memorial.** Squeeze a chicken, play the
   [T-Rex Rubber Chicken Challenge (TRuCC)](https://github.com/mkadie/TRuCC). Nothing goes in a mouth. *(Not yet agreed with them.)*
2. **Maybe "Kiss a Pig" at table showings.** A visitor breathes through a printed pig, makes the device talk, and takes the pig home. *"I
   kissed a pig and made it talk."*
3. **Bring it back here in mid-January** with a printed test plate and answers to the questions below.

| | Rubber chickens at Challenger | Kiss a Pig at a table |
|---|---|---|
| input | a squeeze | breath |
| hardware | Sip-N-Puff, a chicken, a T-Rex Talker with TRuCC | Sip-N-Puff, [souvenir mouthpieces](../../souvenir_mouthpieces/README.md), finger cots, a holder |
| goes in a mouth | nothing | the pig: one person each, taken home |
| cost for each visitor | covers and wipes | about $0.65 |
| exists now | the game, the chicken, the board | a design on a computer |
| the hard part | a resting arm or a long squeeze is misread by today's program | hygiene, and whether the finger cot seals |
| **recording anything about people** | **no, until an ethics board has been asked** | **no, the same** |

Playing is fine now. Research is a separate step, with its own documents (last section).

## What to have by mid-January

- [ ] test plate printed on the H2D ([file](../../souvenir_mouthpieces/test_plate_H2D.3mf), 1 h 30, 35 g)
- [ ] the finger cot fitted: 18, 20 or 22 mm? 20 is a guess
- [ ] does it seal, and does a soft sip read?
- [ ] ten minutes with a chicken in `mode = diagnostic`: 20 squeezes, 5 hard ones, an arm resting for five minutes, 20 knocks, 5 throws
- [ ] what the chicken is made of. **No natural latex**
- [ ] a first talk with Challenger: who comes, how old, what they would enjoy, who must say yes
- [ ] an infection-control professional asked to look at the pig

## Questions for the discussion

1. Challenger: which day, how long, how many people, who helps? Are some of them under 18, or do others decide for them?
2. Does the chicken need the new settings first (below), or are ordinary ones good enough for a first visit?
3. Kiss a Pig: which event? Only pigs, or a choice of pig and chicken?
4. Who puts the finger cot on: the visitor, or a helper with gloves?
5. Printing: a spare plate for the H2D, or an automatic clearing kit as well? (30 pieces take 11 h 30 either way.)
6. Does the pig go to Challenger later, or only to tables?

## What was decided on 25 December

| decided by the author |
|---|
| The mouthpiece is a souvenir. No washing and sharing, no moulding show |
| Visitors put it together themselves |
| Rubber chickens first, at Challenger; the pig maybe at tables |
| The resting arm belongs under an *adaptive* option |
| Security on the Sip-N-Puff is optional and off by default |

## What it asks of the Sip-N-Puff

None of this is in the program today.

| | why | where it is described |
|---|---|---|
| **Adaptive option**: a guided calibration of 10 to 30 seconds, then following slowly | a resting arm now reads as a puff that never ends: the zero is corrected only while idle | [CONFIGURATION.md §8](https://github.com/mkadie/Standards-For-Assistive-Devices/pull/15) (proposed) |
| **One press for each squeeze**, however long | a held squeeze now repeats up to 10 times a second. Bad in a spasm or seizure | Pillow Keys *(private for now)* |
| **Shortest squeeze** | a twitch now counts as a press | the same |
| **Optional lock** on the settings file | see the [proposal for the Sip-N-Puff](https://github.com/mkadie/Standards-For-Assistive-Devices/pull/15) | CONFIGURATION.md §5 |
| **A chip that holds the key**, easy to read from outside | for a good repairer | [open for discussion](https://github.com/mkadie/Standards-For-Assistive-Devices/issues/16) |

**Two notes in this repository to check:** `FIRMWARE_NOTES.md` says that the LPS28 reads "±~60 kPa from atmospheric". With its range of 260 to
1260 hPa, the top is only about 25 kPa above normal air pressure, which a hard squeeze may pass. And `T-Rex_Sip_N_Puff.md` gives the
MPX5010DP as 0 to 100 kPa; its data sheet says 0 to 10.

## Where everything is

| what | where |
|---|---|
| Chicken and pig mouthpieces: files, what to test, H2D times, printing against moulding and paper | [souvenir_mouthpieces/](../../souvenir_mouthpieces/README.md), here |
| The rubber chicken game | [TRuCC](https://github.com/mkadie/TRuCC) *(private for now)* |
| The air isolator that came before | [LowCostAirIsolator](https://github.com/mkadie/LowCostAirIsolator) |
| Soft keys from one chicken to a keyboard of balls | Pillow Keys *(private for now)* |
| Settings, adapting, security | [Standards For Assistive Devices](https://github.com/mkadie/Standards-For-Assistive-Devices) |

**The studies are not here, on purpose.** They live, with their rules on people and data, in
[Assistive_Device_Studies](https://github.com/mkadie/Assistive_Device_Studies):
[Squeeze First](https://github.com/mkadie/Assistive_Device_Studies/blob/main/studies/squeeze-first/README.md) (chickens) and the
[Breath Library](https://github.com/mkadie/Assistive_Device_Studies/blob/main/studies/breath-library/README.md) (breath, pigs).

## After the discussion

Write here what was decided and when, and move the work into issues.

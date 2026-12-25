# Notes for Claude sessions in this repository

**Sip-N-Puff**: a breath-controlled switch (CircuitPython, Raspberry Pi Pico). Read `FIRMWARE_NOTES.md` before touching `source/`.

## Open for discussion

**Mid-January 2027: chickens and pigs.** If the user asks to pick up the chicken, the pig, Challenger, table showings, the souvenir
mouthpieces, or "what we were going to discuss in January", start with
[docs/discussion/2027-01-chickens-and-pigs.md](docs/discussion/2027-01-chickens-and-pigs.md). From 11 January 2027, mention it at the start of a
session here until its last section says what was decided. Before that date, only when asked.

- It is a draft for the user's review. Only what it lists as decided is decided.
- Check the state of the pull requests and issues it links to: it was true on 25 December 2026.
- Studies with people live in <https://github.com/mkadie/Assistive_Device_Studies>, not here. **No recording of people, and no participant data in
  this repository.**
- The game is <https://github.com/mkadie/TRuCC> (private).

## Souvenir mouthpieces

`souvenir_mouthpieces/souvenir.py` makes the STL files. After a change run it, then `check_walls.py`, and check for overhangs over 45 degrees.
No supports and no brim.

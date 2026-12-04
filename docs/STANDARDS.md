# Sip-N-Puff and the Open Input Electronic Signaling Standards

The Sip-N-Puff is one of the first devices built against
**[Open Input Electronic Signaling Standards](https://github.com/mkadie/Standards-For-Assistive-Devices)**.
That project defines open, small communication standards so that assistive input
devices work with the things people want to control, with the least integration work.
*(The standards repository is a private draft for now. The link works once it is made
public.)*

This document records where the Sip-N-Puff stands against those standards. It is
updated whenever either side changes.

## Interfaces the Sip-N-Puff offers

| interface | standard | Sip-N-Puff today | status |
|---|---|---|---|
| USB | USB HID mouse | `output_mode = mouse`: head-tracked pointer, sip / puff clicks | works |
| USB | USB HID keyboard | described in the README; not built yet | planned |
| Switch | 3.5 mm switch jack (Xbox Adaptive Controller and any AT switch interface) | two PC817 opto outputs, one per breath direction (`xac_*` settings); a dry contact with no electrical link to the host | works (encoder mode; optional in I2C mode) |
| I2C | **Open Input Report (OIR)**, draft 0.1 | `output_mode = i2c_target`: the version-1 report (`docs/I2C_TARGET_PROTOCOL.md`) | works on the Tufty badge; **not yet OIR version 2** |
| — | rotary-encoder emulation | `output_mode = encoder`, for AAC devices that take a rotary encoder | device-specific, outside the standards |

## Against OIR draft 0.1

| OIR rule | Sip-N-Puff today (report version 1) | to comply |
|---|---|---|
| §4 one plain 8-byte read, version nibble, counter, flags | yes (version 1) | serve version 2 when `i2c_target_protocol = 2` |
| §4 latched presses, held state, liveness counter | yes | — |
| §4 answer at once, ≤ 1 ms clock stretch | **no**: stretches about 5–15 ms per read (CircuitPython `i2ctarget` answers from the main loop); the badge game falls from about 40 to about 22 fps | pre-build the report and answer from a faster service path; measure |
| §5 standard actions in bytes 1–2 | **no**: bytes 1–2 carry device bits (SIP, PUFF, double, hold) | map breath and head to actions on the device (below) |
| §5 direction convention (+X right, +Y down) | yes: turning right = +X, nodding down = +Y (default axes) | turn the head pose into UP / DOWN / LEFT / RIGHT on the device, with hysteresis |
| §6 pointer, absolute and relative | yes (`i2c_target_xy_mode`) | report the range in the info block |
| §7 typed keys | not applicable (no text entry) | — |
| §8 commands `R`, `C`, `Z` | yes | add `I` and the info block (name `SNPUFF`) |
| description and matching ([DESCRIPTOR.md](https://github.com/mkadie/Standards-For-Assistive-Devices/blob/main/standards/DESCRIPTOR.md), proposed) | no | core description via `I`; full description via `D` with gesture labels (`sip`, `puff`, head turns), input methods sip + puff + head motion, profiles Four-way + Full actions + Pointer |
| §3 power: a self-powered device never drives 3V3 | yes: 3V3 is left open; the badge-powered variant is PCB issue #1 | — |
| §3 address (proposed block 0x64–0x67, default 0x64; shown at power-up; settable by command) | partly: 0x42, configurable in settings; not shown at power-up; no `A` command | move to 0x64 together with report version 2; blink the address at power-up; add the `A` command ([I2C-ADDRESSES.md](https://github.com/mkadie/Standards-For-Assistive-Devices/blob/main/standards/I2C-ADDRESSES.md)) |
| §3 own Qwiic connector | no: it borrows IO header pins 2, 3 and 7 | second Qw/ST connector, next hardware version (issue #1) |

### Proposed default mapping for report version 2

| the user does | OIR action |
|---|---|
| sip | SELECT |
| puff | BACK |
| head right / left / up / down past the threshold | RIGHT / LEFT / UP / DOWN |
| long puff | HOME |
| double puff | AUX |
| double sip | recentre the head (handled on the device, not reported) |

All of these stay configurable in `config.txt`, as every other Sip-N-Puff behaviour is.

## Hosts that already read the Sip-N-Puff

* **Pimoroni Tufty 2350 badge** (Badgeware_Tufty):
  * Bunny Feeding Frenzy;
  * 15 stock apps and the launcher, through `capkit`.

  Both read report version 1 and map SIP and PUFF to the badge's B button. That is
  the compatibility rule in OIR §10.

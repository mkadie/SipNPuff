# I2C target output (`output_mode = i2c_target`) — the badge report

**Added 2026-12-02** for the contest badge: the Sip-N-Puff hangs on the badge's I2C bus
as a **target (slave)** and the badge, a MicroPython I2C controller, polls **one fixed
8-byte report**. No registers to manage. Any other controller can do the same.

This is report **version 1**. The device-neutral successor is the **Open Input Report**
(OIR) in the [Open Input Electronic Signaling Standards](https://github.com/mkadie/Standards-For-Assistive-Devices).
How this report maps onto it, and what is left to comply: [STANDARDS.md](STANDARDS.md).

The authoritative description is the docstring of
[`source/i2c_target_protocol.py`](../source/i2c_target_protocol.py); the badge's driver is
[`host/micropython/sipnpuff_badge.py`](../host/micropython/sipnpuff_badge.py); the tests in
[`tests/test_i2c_target_protocol.py`](../tests/test_i2c_target_protocol.py) run both ends
against each other on a desktop (`python3 -m pytest tests -q`, no hardware).

## Wiring

GP18 / GP19 are the two header pins that carried encoder A / B. They are also the RP2040's
**I2C1 SDA / SCL**, so the same two header positions become the I2C port. Nothing on the
board changes.

![Wiring: IO pin 2 (GP18) to badge SDA, pin 3 (GP19) to SCL, pin 7 to GND; 3V3 not connected](wiring_i2c_target_badge.png)

On the board's 7-pin IO header that is **pin 2 → SDA, pin 3 → SCL, pin 7 → GND**; pins 4/5 are the
Pico's own sensor bus and pin 6 (3V3) stays open (source: `wiring_i2c_target_badge.svg`).

| Sip-N-Puff (Pico) | Signal | Badge |
|---|---|---|
| GP18 (pin 24) | **SDA** | badge SDA |
| GP19 (pin 25) | **SCL** | badge SCL |
| GND | GND | GND |
| 3V3 | — | **not connected** when the Sip-N-Puff has its own supply (USB / battery): the two supplies must never meet |

* 3.3 V logic on both sides. **Pull-ups on the badge only** — do not add any here. The
  head-to-badge cable is long for I2C, so stay at **100 kHz**.
* **Address 0x42** by default. The badge driver also finds the cap at 0x64–0x67, the standard block (set `i2c_target_address` to one of them); it reads only those five addresses. The badge's clock chip shares the bus: scan with everything
  attached before fixing the address (`i2c_target_address` in `config.txt`).
* The Pico **clock-stretches** while it builds the reply (up to one firmware loop tick,
  ~5–15 ms with an IMU attached). The badge's I2C must tolerate that — `machine.I2C(...,
  timeout=50_000)` (µs) on MicroPython does.
* **Unpowered Sip-N-Puff hazard:** a dead target can drag the lines down and stall the
  badge's bus. The badge driver has a timeout, counts errors and carries on without us.
* The Pico's own sensor bus (LPS28, BNO08x, OLED on GP4 / GP5) is a different bus; the
  Pico stays the controller there.

**Next hardware version:** a second Qw/ST (Qwiic) connector will be added, so the I2C target
port gets its own 4-pin JST-SH socket instead of borrowing IO pins 2/3/7 (see
[issue #1](https://github.com/mkadie/SipNPuff/issues/1)). The two pressure sensors may also be
split off the main board.

## The report (8 bytes, polled at 50–100 Hz)

| byte | content |
|---|---|
| 0 | protocol version `1` in the high nibble, **rolling counter** in the low nibble (+1 per read) |
| 1 | buttons currently **held**, one bit each |
| 2 | buttons **pressed since the last read** — latched, cleared when a read completes |
| 3–4 | **X**, signed 16-bit little-endian, full scale = full range |
| 5–6 | **Y**, signed 16-bit little-endian |
| 7 | flags: bit 0 X/Y valid · bit 1 device fault · bit 2 X/Y are deltas · bit 3 pressure sensor ok · 4–7 spare |

Buttons (same bit in byte 1 and byte 2):

| bit | name | held (byte 1) | pressed (byte 2) |
|---|---|---|---|
| 0 | SIP | the breath is a sip right now | a short sip ended |
| 1 | PUFF | the breath is a puff right now | a short puff ended |
| 2 | DOUBLE_SIP | — | two quick sips |
| 3 | DOUBLE_PUFF | — | two quick puffs |
| 4 | SIP_HOLD | sip sustained past `hold_to_repeat_s` | one repeat tick (rate ∝ pressure, `repeat_*`) |
| 5 | PUFF_HOLD | puff sustained past `hold_to_repeat_s` | one repeat tick |

Bits 0 and 1 are fixed by the badge-side handoff (`claude_tufty_handoff.md` §8 on the
bunnyfeedingfrenzy `badgeware-port` branch: bit 0 = sip, bit 1 = puff); the rest keep the
same sip-even / puff-odd order.

**Latched presses** mean a quick sip or puff between polls is never lost. The **rolling
counter** lets the badge spot a frozen device (hung loop, same byte 0 forever) and fall back
to its own buttons; an unpowered device simply NACKs.

**X / Y.** Normalised so the badge stays ignorant of screen size: the game scales them.

* `i2c_target_xy_mode = absolute` (default): X = yaw, Y = pitch of the head relative to the
  zero pose, with ±`i2c_target_xy_range_deg` (30°) mapping to ±32767, clamped. Which fused
  angle feeds each axis, and its sign, comes from `imu_fusion_x_axis` / `imu_fusion_y_axis`
  (`yaw` / `pitch` / `roll`, optional `-`; defaults `yaw` / `pitch`). Set them so **turning
  right gives +X and nodding down gives +Y** (OIR: RIGHT = +X, DOWN = +Y). The hat-mounted
  cap needs `-yaw` / `-roll`: with the defaults, both directions were reversed and a nod
  barely moved Y (bench, 2026-12-04). The boot log prints `Pointing: absolute x=… y=…`.
  Flag bit 0 is set when the IMU delivered a sample this tick.
* `i2c_target_xy_mode = relative`: X / Y are the mouse-style dx / dy accumulated since the
  badge's last read (deadband, acceleration curve and clamp from the `Pointing` helper
  already applied), cleared when the read completes; flag bit 2 is set.

A read cut short before byte 2 leaves the latched presses in place (and before byte 6, the
relative motion), so a retried read sees them.

## Optional writes (the badge may never write)

| byte | effect |
|---|---|
| `R` (0x52) | recenter pointing: the current pose becomes X = Y = 0 |
| `Z` (0x5A) | rezero pressure: the baseline becomes the current reading |
| `C` (0x43) | clear the latched presses |

## Badge side (MicroPython)

```python
from machine import I2C, Pin
from sipnpuff_badge import SipNPuff          # host/micropython/sipnpuff_badge.py, one file

i2c = I2C(0, scl=Pin(5), sda=Pin(4), freq=100_000, timeout=50_000)
snp = SipNPuff(i2c)                          # searches 0x64-0x67, then 0x42; stale_polls 25
r = snp.poll()                               # dict, or None when absent / frozen -> badge buttons
if r and r["pressed"] & SipNPuff.PUFF: ...
x, y = r["x"], r["y"]                        # scale to the screen
```

`poll()` never blocks beyond the I2C timeout, returns `None` on a bus error, a foreign
device (wrong version nibble) or a frozen counter, and keeps `alive`, `errors`, `bad`,
`frozen` for the badge's status screen. `recenter()`, `rezero_pressure()`, `clear()` send
the optional commands.

## Pico side

`config.txt`:

```
output_mode             = i2c_target
i2c_target_address      = 0x42
i2c_target_sda_pin      = GP18
i2c_target_scl_pin      = GP19
i2c_target_xy_mode      = absolute     # or relative
i2c_target_xy_range_deg = 30
i2c_target_xac_pulses   = false        # XAC optos alongside (each pulse holds the loop)
```

* `i2c_target_protocol.py` — the report state (`TargetReport`), constants, `decode_report`.
  Pure Python, shared with the tests.
* `i2c_target_output.py` — the CircuitPython `i2ctarget` glue; `service()` answers the bus
  and replaces the main loop's `time.sleep`.
* `sip_puff_device.py` — `output_mode = i2c_target`: the encoder emulator is not built
  (same pins), breath events latch their bits, pose / breath state / flags are pushed every
  tick, badge commands are acted on.

Needs a CircuitPython build with the `i2ctarget` module (every RP2040 / RP2350 build since
8.x has it). Without it the output logs `i2ctarget module missing` and the rest of the
firmware runs normally.

## Status

**Not yet run on hardware** (2026-12-02): neither the Pico nor the badge was on the bench.
First check: an 8-byte `readfrom(0x42)` from the badge whose byte 0 reads `0x1N` with `N`
changing every read; then sip and watch bit 0 of byte 2 appear once (puff: bit 1).

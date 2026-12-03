"""I2C target ("slave") wire protocol for the T-Rex Sip-N-Puff: the BADGE report.

The Sip-N-Puff sits on the contest badge's I2C bus as a target. The badge
(a MicroPython I2C controller, with its clock chip on the same bus) polls
ONE FIXED 8-BYTE REPORT at 50-100 Hz -- no registers to manage. Format as
agreed with the badge side (contest chat, 2026-12-02):

=====  ==========================================================================
byte   content
=====  ==========================================================================
0      protocol version (high nibble) | rolling counter (low nibble, +1 per read)
1      buttons currently HELD, one bit each (``BTN_*``)
2      buttons PRESSED since the last read: latched, cleared when a read completes
3-4    X, signed 16-bit little-endian, full scale = full range
5-6    Y, signed 16-bit little-endian
7      flags (``FLAG_*``): X/Y valid, device fault; top bits spare
=====  ==========================================================================

* **Latched presses**: a quick sip or puff between polls is never lost.
* **Normalised X/Y**: the badge knows nothing about screen size; the game
  scales them. Absolute mode (default): X = yaw, Y = pitch over
  +-``xy_range_deg`` (30 deg -> full scale). Relative mode: X/Y are the
  mouse-style dx/dy accumulated since the last read (``FLAG_RELATIVE`` set).
* **Rolling counter**: a frozen counter tells the badge the device is dead,
  so it can fall back to its own buttons.

Buttons (same bit in byte 1 and byte 2):

  bit 0  SIP         held: breath is a sip right now    pressed: a short sip ended
  bit 1  PUFF        held: breath is a puff right now   pressed: a short puff ended
  bit 2  DOUBLE_SIP  pressed only
  bit 3  DOUBLE_PUFF pressed only
  bit 4  SIP_HOLD    held: sip sustained past hold_to_repeat   pressed: one repeat tick
  bit 5  PUFF_HOLD   held: puff sustained past hold_to_repeat  pressed: one repeat tick

Bits 0 and 1 match the badge-side handoff (bunnyfeedingfrenzy branch
badgeware-port, claude_tufty_handoff.md section 8: bit 0 = sip, bit 1 = puff);
the extra bits keep the same sip-even / puff-odd order.

Writes are OPTIONAL for the badge (it may never write): a single byte
``CMD_RECENTER`` (b"R") re-zeroes the pointing on the current pose,
``CMD_REZERO`` (b"Z") re-zeroes the pressure baseline, ``CMD_CLEAR`` (b"C")
drops the latched presses.

Bus: 7-bit address 0x42 (scan the badge's bus with everything attached
before fixing it), 100 kHz, pull-ups on the badge only, GND + SDA + SCL and
NO 3.3 V wire when the Sip-N-Puff has its own supply. The RP2040 target
clock-stretches while Python builds the reply (up to one firmware loop
tick); the badge's driver needs a timeout and must carry on without us.

Pure Python on purpose: no ``board``, no ``i2ctarget``, so this file runs
and is tested on CPython (``tests/test_i2c_target_protocol.py``) and is
copied to the Pico unchanged. ``i2c_target_output.py`` is the CircuitPython
glue; ``host/micropython/sipnpuff_badge.py`` is the badge's driver.
Runtime-portable style: no dataclasses, typing, enum or f-strings.
"""

PROTO_VERSION   = 1
DEFAULT_ADDRESS = 0x42
REPORT_LEN      = 8

# Button bits (bytes 1 and 2)
# Sip on the even bits, puff on the odd ones (badge handoff: bit 0 sip, bit 1 puff)
BTN_SIP         = 0x01
BTN_PUFF        = 0x02
BTN_DOUBLE_SIP  = 0x04
BTN_DOUBLE_PUFF = 0x08
BTN_SIP_HOLD    = 0x10
BTN_PUFF_HOLD   = 0x20

BTN_NAMES = (("SIP", BTN_SIP), ("PUFF", BTN_PUFF), ("DOUBLE_SIP", BTN_DOUBLE_SIP),
             ("DOUBLE_PUFF", BTN_DOUBLE_PUFF), ("SIP_HOLD", BTN_SIP_HOLD),
             ("PUFF_HOLD", BTN_PUFF_HOLD))

# Flags (byte 7)
FLAG_XY_VALID    = 0x01   # X/Y come from a live IMU sample with a known zero pose
FLAG_FAULT       = 0x02   # no pressure source feeds the classifier, or the IMU went away
FLAG_RELATIVE    = 0x04   # X/Y are dx/dy since the last read, not an absolute pose
FLAG_PRESSURE_OK = 0x08   # a pressure sensor is feeding the classifier

# Breath state (what the classifier is in right now)
BREATH_IDLE = 0
BREATH_PUFF = 1
BREATH_SIP  = 2

# Classifier event name -> latched press bit
EVENT_BITS = {
    "puff":        BTN_PUFF,
    "sip":         BTN_SIP,
    "double_puff": BTN_DOUBLE_PUFF,
    "double_sip":  BTN_DOUBLE_SIP,
    "puff_repeat": BTN_PUFF_HOLD,
    "sip_repeat":  BTN_SIP_HOLD,
}

# Optional single-byte commands the controller may write
CMD_RECENTER = 0x52   # 'R'  pointing zero = current pose
CMD_REZERO   = 0x5A   # 'Z'  pressure baseline = now
CMD_CLEAR    = 0x43   # 'C'  drop latched presses

XY_FULL_SCALE = 32767
XY_MODES = ("absolute", "relative")


def clamp_i16(v):
    v = int(v)
    if v > 32767:
        return 32767
    if v < -32768:
        return -32768
    return v


def pack_i16_le(v):
    v = clamp_i16(v) & 0xFFFF
    return bytes([v & 0xFF, (v >> 8) & 0xFF])


def unpack_i16_le(b, off=0):
    v = b[off] | (b[off + 1] << 8)
    return v - 0x10000 if v & 0x8000 else v


def scale_deg(deg, range_deg):
    """Angle -> signed full-scale, clamped: +-range_deg maps to +-32767."""
    if range_deg <= 0:
        return 0
    return clamp_i16(round(float(deg) / float(range_deg) * XY_FULL_SCALE))


def button_names(mask):
    return [name for name, bit in BTN_NAMES if mask & bit]


def decode_report(b):
    """8-byte report -> dict. Raises ValueError on a bad length or version."""
    if len(b) < REPORT_LEN:
        raise ValueError("report is {} bytes, need {}".format(len(b), REPORT_LEN))
    version = b[0] >> 4
    if version != PROTO_VERSION:
        raise ValueError("protocol version {} (want {})".format(version, PROTO_VERSION))
    return {
        "version": version,
        "counter": b[0] & 0x0F,
        "held":    b[1],
        "pressed": b[2],
        "x":       unpack_i16_le(b, 3),
        "y":       unpack_i16_le(b, 5),
        "flags":   b[7],
        "xy_valid": bool(b[7] & FLAG_XY_VALID),
        "fault":    bool(b[7] & FLAG_FAULT),
        "relative": bool(b[7] & FLAG_RELATIVE),
    }


class TargetReport:
    """The report state, independent of the bus.

    Application side: ``note_event`` (a classifier event), ``set_breath_state``,
    ``set_pose`` / ``add_motion``, ``set_fault`` / ``set_pressure_ok``.
    Bus side: ``on_write`` (bytes the controller wrote), ``on_read`` (bytes to
    answer with -- builds the report and bumps the counter), ``on_read_done``
    (the read ended: latched presses, and in relative mode the motion, are
    cleared once the controller has actually taken those bytes).
    """

    def __init__(self, xy_mode="absolute", xy_range_deg=30.0):
        mode = str(xy_mode or "absolute").strip().lower()
        self.xy_mode = mode if mode in XY_MODES else "absolute"
        self.xy_range_deg = float(xy_range_deg)
        self.counter = 0
        self.held = 0
        self.pressed = 0            # latched since the last completed read
        self.breath_state = BREATH_IDLE
        self.yaw_deg = 0.0
        self.pitch_deg = 0.0
        self.xy_valid = False
        self.dx = 0
        self.dy = 0
        self.fault = False
        self.pressure_ok = False
        self.commands = []
        self._read_pending = False
        self.stats = {"reads": 0, "writes": 0, "events": 0, "cleared": 0}

    # ---- application side --------------------------------------------
    def note_event(self, event):
        """Latch the press bit for a classifier event. False for unknown names."""
        bit = EVENT_BITS.get(event)
        if bit is None:
            return False
        self.pressed |= bit
        self.stats["events"] += 1
        # A repeat tick means the breath is being HELD: show it in byte 1 until
        # the classifier leaves that direction (set_breath_state).
        if bit == BTN_PUFF_HOLD:
            self.held |= BTN_PUFF_HOLD
        elif bit == BTN_SIP_HOLD:
            self.held |= BTN_SIP_HOLD
        return True

    def set_breath_state(self, code):
        code = int(code) & 3
        self.breath_state = code
        held = self.held & ~(BTN_PUFF | BTN_SIP)
        if code == BREATH_PUFF:
            held |= BTN_PUFF
        elif code == BREATH_SIP:
            held |= BTN_SIP
        if code != BREATH_PUFF:
            held &= ~BTN_PUFF_HOLD
        if code != BREATH_SIP:
            held &= ~BTN_SIP_HOLD
        self.held = held

    def set_pose(self, yaw_deg, pitch_deg, valid=True):
        self.yaw_deg = float(yaw_deg)
        self.pitch_deg = float(pitch_deg)
        self.xy_valid = bool(valid)

    def add_motion(self, dx, dy):
        dx = int(dx)
        dy = int(dy)
        if dx or dy:
            self.dx = clamp_i16(self.dx + dx)
            self.dy = clamp_i16(self.dy + dy)

    def set_fault(self, fault):
        self.fault = bool(fault)

    def set_pressure_ok(self, ok):
        self.pressure_ok = bool(ok)

    def xy(self):
        if self.xy_mode == "relative":
            return self.dx, self.dy
        return (scale_deg(self.yaw_deg, self.xy_range_deg),
                scale_deg(self.pitch_deg, self.xy_range_deg))

    def flags(self):
        f = 0
        if self.xy_valid:
            f |= FLAG_XY_VALID
        if self.fault:
            f |= FLAG_FAULT
        if self.xy_mode == "relative":
            f |= FLAG_RELATIVE
        if self.pressure_ok:
            f |= FLAG_PRESSURE_OK
        return f

    def encode(self):
        """Build the 8-byte report for the current state; bumps the counter."""
        self.counter = (self.counter + 1) & 0x0F
        x, y = self.xy()
        return (bytes([(PROTO_VERSION << 4) | self.counter, self.held & 0xFF,
                       self.pressed & 0xFF])
                + pack_i16_le(x) + pack_i16_le(y) + bytes([self.flags()]))

    def pop_commands(self):
        c = self.commands
        self.commands = []
        return c

    # ---- bus side -----------------------------------------------------
    def on_write(self, data):
        """Bytes the controller wrote (optional): single-byte commands."""
        if not data:
            return
        self.stats["writes"] += 1
        for c in data:
            if c == CMD_CLEAR:
                self.pressed = 0
            if c in (CMD_RECENTER, CMD_REZERO, CMD_CLEAR):
                self.commands.append(c)

    def on_read(self):
        """The controller reads: answer with the report."""
        self.stats["reads"] += 1
        self._read_pending = True
        return self.encode()

    def on_read_done(self, nbytes=None):
        """The read ended. ``nbytes`` (when the bus layer knows it) is how
        many bytes the controller took: the latched presses clear only if
        byte 2 went out, the relative motion only if bytes 3-6 did."""
        pending, self._read_pending = self._read_pending, False
        if not pending:
            return
        if nbytes is None or nbytes >= 3:
            self.pressed = 0
            self.stats["cleared"] += 1
        if (nbytes is None or nbytes >= 7) and self.xy_mode == "relative":
            self.dx = 0
            self.dy = 0

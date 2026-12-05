"""Badge-side driver for the T-Rex Sip-N-Puff I2C target. MicroPython, one file, no imports.

    from machine import I2C, Pin
    from sipnpuff_badge import SipNPuff

    i2c = I2C(0, scl=Pin(5), sda=Pin(4), freq=100_000, timeout=50_000)   # timeout in us: the Pico clock-stretches
    snp = SipNPuff(i2c)            # searches 0x64-0x67, then 0x42; or SipNPuff(i2c, 0x42) for one address
    while True:
        r = snp.poll()                 # call at 50-100 Hz
        if r is None:                  # absent, dead, or frozen: use the badge's own buttons
            ...
        else:
            if r["pressed"] & SipNPuff.SIP:   fire()      # or PUFF: bit 0 = sip, bit 1 = puff
            x, y = r["x"], r["y"]      # signed, full scale = full range; scale to the screen here
        sleep_ms(15)

Report (8 bytes, see source/i2c_target_protocol.py in the SipNPuff repo):
  0 version<<4 | counter   1 held bits   2 pressed-since-last-read bits (latched, cleared by this read)
  3-4 X int16 LE   5-6 Y int16 LE   7 flags (bit0 X/Y valid, bit1 fault, bit2 X/Y are deltas)

A poll that raises OSError (NACK, timeout, bus stuck) returns None and counts an error; a counter that
does not change for ``stale_polls`` polls also returns None (the Pico is frozen). ``alive`` says which.
The Sip-N-Puff may be unpowered on the bus: keep the I2C timeout short and never block on it.

Addresses: with no address given, the driver looks at the standard block 0x64-0x67 (Open Input
Electronic Signaling Standards, standards/I2C-ADDRESSES.md) and then at 0x42, where today's cap
answers. It only reads those five addresses (never a bus scan), and only while no device is
answering; the read that finds the device is that poll's report, so no press is lost. ``addr``
says where it was found.
"""

__version__ = "1.1"


class SipNPuff:
    ADDR = 0x42                                 # report version 1, as the cap ships today
    ADDRS = (0x64, 0x65, 0x66, 0x67, 0x42)      # searched in this order when no address is given
    VERSION = 1
    LEN = 8

    # button bits, same in "held" and "pressed": sip on even bits, puff on odd (handoff: bit 0 sip, bit 1 puff)
    SIP, PUFF, DOUBLE_SIP, DOUBLE_PUFF, SIP_HOLD, PUFF_HOLD = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20
    # flag bits
    XY_VALID, FAULT, RELATIVE, PRESSURE_OK = 0x01, 0x02, 0x04, 0x08
    # optional commands (writeto)
    CMD_RECENTER, CMD_REZERO, CMD_CLEAR = b"R", b"Z", b"C"

    def __init__(self, i2c, addr=None, stale_polls=25, addrs=ADDRS):
        self.i2c = i2c
        self.search = addr is None              # look through ``addrs`` while no device answers
        self.addrs = tuple(addrs)
        self.addr = self.addrs[0] if addr is None else addr
        self.stale_polls = stale_polls
        self.buf = bytearray(self.LEN)
        self.alive = False          # last poll answered with a moving counter
        self.errors = 0             # bus errors since start
        self.bad = 0                # answers with the wrong protocol version
        self.frozen = 0             # polls with an unchanged counter, consecutive
        self.polls = 0
        self._last_counter = None

    def poll(self):
        """Read one report. Returns a dict, or None if the device is absent / dead / frozen."""
        self.polls += 1
        order = (self.addr,)
        if self.search and not self.alive:      # last address first, then the rest of the list
            order += tuple(a for a in self.addrs if a != self.addr)
        b = self.buf
        found = foreign = False
        for a in order:
            try:
                self.i2c.readfrom_into(a, b)
            except OSError:
                continue
            if (b[0] >> 4) == self.VERSION:
                if a != self.addr:              # another device: its counter is unrelated
                    self.addr = a
                    self._last_counter = None
                    self.frozen = 0
                found = True
                break
            foreign = True
        if not found:
            self.alive = False
            if foreign:
                self.bad += 1
            else:
                self.errors += 1
                self._last_counter = None
            return None
        counter = b[0] & 0x0F
        if counter == self._last_counter:
            self.frozen += 1
            if self.frozen >= self.stale_polls:
                self.alive = False
                return None
        else:
            self.frozen = 0
        self._last_counter = counter
        self.alive = True
        x = b[3] | (b[4] << 8)
        y = b[5] | (b[6] << 8)
        return {
            "counter": counter,
            "held": b[1],
            "pressed": b[2],
            "x": x - 0x10000 if x & 0x8000 else x,
            "y": y - 0x10000 if y & 0x8000 else y,
            "flags": b[7],
            "xy_valid": bool(b[7] & self.XY_VALID),
            "fault": bool(b[7] & self.FAULT),
            "relative": bool(b[7] & self.RELATIVE),
        }

    def _cmd(self, c):
        try:
            self.i2c.writeto(self.addr, c)
            return True
        except OSError:
            self.errors += 1
            return False

    def recenter(self):
        """Pointing zero = the user's current pose (e.g. on a long puff + sip)."""
        return self._cmd(self.CMD_RECENTER)

    def rezero_pressure(self):
        return self._cmd(self.CMD_REZERO)

    def clear(self):
        """Drop latched presses (e.g. when the game leaves a menu)."""
        return self._cmd(self.CMD_CLEAR)

    @staticmethod
    def names(mask):
        out = []
        for name, bit in (("SIP", 0x01), ("PUFF", 0x02), ("DOUBLE_SIP", 0x04),
                          ("DOUBLE_PUFF", 0x08), ("SIP_HOLD", 0x10), ("PUFF_HOLD", 0x20)):
            if mask & bit:
                out.append(name)
        return out

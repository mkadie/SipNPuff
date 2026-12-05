"""Both ends of the badge report, on CPython: the Pico's TargetReport (source/i2c_target_protocol.py,
runs unchanged on the Pico) against the badge's MicroPython driver (host/micropython/sipnpuff_badge.py),
joined by a fake I2C bus.  Run:  python3 -m pytest tests -q
"""
import pathlib, sys

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "source"))
sys.path.insert(0, str(ROOT / "host" / "micropython"))
import i2c_target_protocol as P              # noqa: E402
from sipnpuff_badge import SipNPuff          # noqa: E402


class FakeI2C:
    """machine.I2C as the badge sees it, wired to a TargetReport (or to nothing: absent device)."""
    def __init__(self, report=None, short=None):
        self.report = report
        self.short = short                    # deliver only this many bytes (aborted burst)

    def readfrom_into(self, addr, buf):
        if self.report is None or addr != P.DEFAULT_ADDRESS:
            raise OSError(5, "ENXIO")
        data = self.report.on_read()
        n = len(buf) if self.short is None else self.short
        buf[:n] = data[:n]
        self.report.on_read_done(n)

    def writeto(self, addr, data):
        if self.report is None:
            raise OSError(5, "ENXIO")
        self.report.on_write(bytes(data))


def test_report_layout_and_counter():
    r = P.TargetReport()
    b = r.encode()
    assert len(b) == P.REPORT_LEN and b[0] == (P.PROTO_VERSION << 4) | 1
    for i in range(2, 20):
        assert r.encode()[0] & 0x0F == i & 0x0F            # rolls over at 16
    d = P.decode_report(b)
    assert d["version"] == 1 and d["held"] == 0 and d["pressed"] == 0 and (d["x"], d["y"]) == (0, 0)
    assert not d["xy_valid"] and not d["fault"] and not d["relative"]


def test_presses_latch_until_a_completed_read_and_held_follows_the_breath():
    r = P.TargetReport()
    assert r.note_event("puff") and r.note_event("sip") and not r.note_event("hiccup")
    r.set_breath_state(P.BREATH_PUFF)
    d = P.decode_report(r.on_read()); r.on_read_done(8)
    assert d["pressed"] == P.BTN_PUFF | P.BTN_SIP and d["held"] == P.BTN_PUFF
    d = P.decode_report(r.on_read()); r.on_read_done(8)
    assert d["pressed"] == 0 and d["held"] == P.BTN_PUFF                  # latched bits cleared, held stays
    r.set_breath_state(P.BREATH_IDLE)
    assert r.encode()[1] == 0


def test_a_repeat_tick_shows_the_breath_as_held_until_it_ends():
    r = P.TargetReport()
    r.set_breath_state(P.BREATH_PUFF); r.note_event("puff_repeat")
    assert r.held == P.BTN_PUFF | P.BTN_PUFF_HOLD and r.pressed == P.BTN_PUFF_HOLD
    r.set_breath_state(P.BREATH_IDLE)
    assert r.held == 0
    r.set_breath_state(P.BREATH_SIP); r.note_event("sip_repeat")
    assert r.held == P.BTN_SIP | P.BTN_SIP_HOLD
    r.set_breath_state(P.BREATH_PUFF)                                        # sip -> puff drops the sip hold
    assert r.held == P.BTN_PUFF


def test_an_aborted_read_keeps_the_latched_presses():
    r = P.TargetReport()
    r.note_event("puff")
    r.on_read(); r.on_read_done(2)                                           # byte 2 never went out
    assert r.pressed == P.BTN_PUFF
    r.on_read(); r.on_read_done(3)
    assert r.pressed == 0
    r.note_event("sip"); r.on_read()                                         # read never finished at all
    r.on_read_done(None)                                                     # unknown length: assume delivered
    assert r.pressed == 0


def test_absolute_xy_scales_yaw_pitch_to_full_scale():
    r = P.TargetReport(xy_mode="absolute", xy_range_deg=30.0)
    r.set_pose(15.0, -30.0)
    d = P.decode_report(r.encode())
    assert d["x"] == 16384 and d["y"] == -32767 and d["xy_valid"] and not d["relative"]
    r.set_pose(90.0, 45.0)                                                   # beyond the range: clamped
    d = P.decode_report(r.encode())
    assert (d["x"], d["y"]) == (32767, 32767)
    assert P.scale_deg(1.0, 0) == 0                                          # a zero range cannot divide


def test_relative_xy_accumulates_and_clears_on_read():
    r = P.TargetReport(xy_mode="relative")
    r.add_motion(3, -4); r.add_motion(2, 1); r.set_pose(10, 10)
    d = P.decode_report(r.on_read()); r.on_read_done(8)
    assert (d["x"], d["y"]) == (5, -3) and d["relative"]
    d = P.decode_report(r.on_read()); r.on_read_done(6)                      # X/Y bytes not all delivered
    assert (d["x"], d["y"]) == (0, 0)
    r.add_motion(40000, -40000)
    assert (r.dx, r.dy) == (32767, -32768)
    assert P.TargetReport(xy_mode="sideways").xy_mode == "absolute"


def test_flags_and_commands():
    r = P.TargetReport()
    r.set_fault(True); r.set_pressure_ok(True)
    assert r.flags() == P.FLAG_FAULT | P.FLAG_PRESSURE_OK
    r.note_event("puff")
    r.on_write(b"R"); r.on_write(b"C"); r.on_write(b"Z"); r.on_write(b"?")
    assert r.pop_commands() == [P.CMD_RECENTER, P.CMD_CLEAR, P.CMD_REZERO] and r.pressed == 0
    assert r.pop_commands() == []


def test_decode_rejects_other_versions_and_short_reads():
    import pytest
    with pytest.raises(ValueError):
        P.decode_report(bytes([0x20, 0, 0, 0, 0, 0, 0, 0]))
    with pytest.raises(ValueError):
        P.decode_report(b"\x10" * 7)
    assert P.button_names(P.BTN_PUFF | P.BTN_SIP_HOLD) == ["PUFF", "SIP_HOLD"]


def test_bit_order_matches_the_badge_handoff():
    """claude_tufty_handoff.md section 8 (bunnyfeedingfrenzy, badgeware-port): byte 1 bit 0 = sip,
    bit 1 = puff. Both ends must agree, so the driver's constants are pinned here too."""
    assert (P.BTN_SIP, P.BTN_PUFF) == (0x01, 0x02)
    assert (SipNPuff.SIP, SipNPuff.PUFF) == (P.BTN_SIP, P.BTN_PUFF)
    assert (SipNPuff.DOUBLE_SIP, SipNPuff.DOUBLE_PUFF, SipNPuff.SIP_HOLD, SipNPuff.PUFF_HOLD) == \
        (P.BTN_DOUBLE_SIP, P.BTN_DOUBLE_PUFF, P.BTN_SIP_HOLD, P.BTN_PUFF_HOLD)
    r = P.TargetReport(); r.note_event("sip")
    assert r.encode()[2] == 0x01
    r = P.TargetReport(); r.note_event("puff")
    assert r.encode()[2] == 0x02
    assert SipNPuff.names(0x3F) == [n for n, _ in P.BTN_NAMES]


# ---- the badge driver against the Pico's report -----------------------------------------------

def test_badge_driver_reads_the_report_and_clears_latched_presses():
    r = P.TargetReport(); r.note_event("puff"); r.set_breath_state(P.BREATH_PUFF); r.set_pose(15, 0)
    snp = SipNPuff(FakeI2C(r))
    d = snp.poll()
    assert snp.alive and d["pressed"] & SipNPuff.PUFF and d["held"] & SipNPuff.PUFF and d["x"] == 16384
    assert d["xy_valid"] and not d["fault"]
    assert snp.poll()["pressed"] == 0
    assert SipNPuff.names(d["pressed"]) == ["PUFF"]


def test_badge_driver_survives_an_absent_or_frozen_device():
    snp = SipNPuff(FakeI2C(None))
    assert snp.poll() is None and not snp.alive and snp.errors == 1
    r = P.TargetReport()
    snp = SipNPuff(FakeI2C(r), stale_polls=3)
    assert snp.poll() is not None and snp.alive
    r.encode = lambda: bytes([0x15, 0, 0, 0, 0, 0, 0, 0])                   # a Pico whose loop hung: counter stuck
    assert snp.poll() is not None                                            # first answer with the new counter
    assert snp.poll() is not None and snp.poll() is not None                # two unchanged answers: still tolerated
    assert snp.poll() is None and not snp.alive and snp.frozen == 3          # the third: declared frozen


def test_badge_driver_rejects_a_foreign_device_at_the_address():
    class Foreign:
        def readfrom_into(self, addr, buf):
            buf[:] = b"\x7f" * 8
    snp = SipNPuff(Foreign())
    assert snp.poll() is None and snp.bad == 1 and not snp.alive


def test_badge_driver_commands_reach_the_pico():
    r = P.TargetReport(); r.note_event("sip")
    snp = SipNPuff(FakeI2C(r))
    assert snp.recenter() and snp.clear() and snp.rezero_pressure()
    assert r.pop_commands() == [P.CMD_RECENTER, P.CMD_CLEAR, P.CMD_REZERO] and r.pressed == 0
    assert not SipNPuff(FakeI2C(None)).recenter()


class BusAt:
    """A fake bus with the TargetReport answering at one address (or a foreign chip elsewhere)."""
    def __init__(self, report, at, foreign_at=()):
        self.report, self.at, self.foreign_at, self.reads = report, at, set(foreign_at), []

    def readfrom_into(self, addr, buf):
        self.reads.append(addr)
        if addr in self.foreign_at:
            buf[:] = b"\x7f" * len(buf)
            return
        if addr != self.at:
            raise OSError(5, "ENXIO")
        data = self.report.on_read()
        buf[:] = data[:len(buf)]
        self.report.on_read_done(len(buf))

    def writeto(self, addr, data):
        if addr != self.at:
            raise OSError(5, "ENXIO")
        self.report.on_write(bytes(data))


def test_badge_driver_finds_the_cap_in_the_standard_block_first():
    r = P.TargetReport(); r.note_event("sip")
    bus = BusAt(r, 0x66)
    snp = SipNPuff(bus)
    d = snp.poll()                                       # the finding read is the report: no press lost
    assert d is not None and d["pressed"] & SipNPuff.SIP and snp.addr == 0x66
    assert bus.reads == [0x64, 0x65, 0x66]               # only the listed addresses, in order
    bus.reads.clear(); snp.poll()
    assert bus.reads == [0x66]                           # once found, one read per poll
    assert snp.recenter() and r.pop_commands() == [P.CMD_RECENTER]


def test_badge_driver_falls_back_to_0x42_and_skips_foreign_chips():
    r = P.TargetReport()
    bus = BusAt(r, 0x42, foreign_at=(0x64, 0x67))        # e.g. an MCP9600 at 0x64 / 0x67
    snp = SipNPuff(bus)
    assert snp.poll() is not None and snp.addr == 0x42
    assert bus.reads == [0x64, 0x65, 0x66, 0x67, 0x42]


def test_badge_driver_searches_again_after_losing_the_device():
    r = P.TargetReport()
    bus = BusAt(r, 0x42)
    snp = SipNPuff(bus)
    assert snp.poll() is not None and snp.addr == 0x42
    bus.at = 0x65                                        # replugged at a block address
    assert snp.poll() is None and not snp.alive          # one failed read at the old address
    assert snp.poll() is not None and snp.addr == 0x65


def test_badge_driver_with_a_fixed_address_never_searches():
    r = P.TargetReport()
    bus = BusAt(r, 0x64)
    snp = SipNPuff(bus, 0x42)
    assert snp.poll() is None and snp.poll() is None
    assert bus.reads == [0x42, 0x42] and snp.errors == 2

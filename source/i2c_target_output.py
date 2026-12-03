"""I2C target ("slave") output for the Sip-N-Puff: ``output_mode = i2c_target``.

The Pico stops driving GP18 / GP19 as encoder A / B and instead answers on
them as an I2C target (RP2040 I2C1: GP18 = SDA, GP19 = SCL) at
``i2c_target_address`` (default 0x42). The contest badge -- or any I2C
controller -- polls the fixed 8-byte report defined in
``i2c_target_protocol.py``: buttons held, buttons pressed since the last
read (latched), X / Y from the IMU, flags, rolling counter.

This file is only the CircuitPython ``i2ctarget`` glue, in the same
defensive style as the sensor drivers: if the module or the pins are
unavailable the output disables itself and the rest of the firmware keeps
running.

Timing: the RP2040 target hardware clock-stretches until ``service()``
answers a request, so the main loop calls ``service(budget_s)`` in place of
its ``time.sleep`` -- every request is answered within one loop tick
(~5 ms plus the sensor reads). The badge's driver tolerates that stretch
and times out if we are gone.
"""

import time

try:
    import i2ctarget
except ImportError:
    i2ctarget = None

from hardware_config import _pin
from i2c_target_protocol import (
    TargetReport, DEFAULT_ADDRESS, BREATH_IDLE, BREATH_PUFF, BREATH_SIP,
    button_names,
)

_MAX_WRITE = 4   # bytes accepted per controller write (single-byte commands)


def breath_state_code(classifier_state):
    """BreathClassifier.state -> BREATH_* code."""
    s = str(classifier_state or "").lower()
    if "puff" in s:
        return BREATH_PUFF
    if "sip" in s:
        return BREATH_SIP
    return BREATH_IDLE


class I2CTargetOutput:
    """Serve the Sip-N-Puff badge report on an I2C target port.

    Args:
        config: resolved config dict (i2c_target_* keys).
    """

    def __init__(self, config):
        self._verbose = bool(config.get("verbose", False))
        self.report = TargetReport(
            xy_mode=config.get("i2c_target_xy_mode", "absolute"),
            xy_range_deg=float(config.get("i2c_target_xy_range_deg", 30.0)))
        self._dev = None
        self._available = False
        self._addr = int(config.get("i2c_target_address", DEFAULT_ADDRESS))
        self._sda_name = str(config.get("i2c_target_sda_pin", "GP18"))
        self._scl_name = str(config.get("i2c_target_scl_pin", "GP19"))

        if i2ctarget is None:
            print("I2CTarget: this CircuitPython build has no 'i2ctarget' "
                  "module -- output disabled")
            return
        try:
            self._dev = i2ctarget.I2CTarget(_pin(self._scl_name),
                                            _pin(self._sda_name),
                                            (self._addr,))
            self._available = True
            print("I2CTarget: 0x{:02X} on SDA={} SCL={}; XY {} (+-{:g} deg "
                  "= full scale)".format(
                      self._addr, self._sda_name, self._scl_name,
                      self.report.xy_mode, self.report.xy_range_deg))
        except Exception as e:
            print("I2CTarget: init failed on SDA={} SCL={} ({})".format(
                self._sda_name, self._scl_name, e))
            self._dev = None

    @property
    def available(self):
        return self._available

    @property
    def address(self):
        return self._addr

    # --- Application side -----------------------------------------

    def emit_breath(self, event):
        """Latch the press bit for a classifier event. True if known."""
        ok = self.report.note_event(event)
        if ok and self._verbose:
            print("I2CTarget: {} -> {}".format(
                event, "+".join(button_names(self.report.pressed))))
        return ok

    def add_motion(self, dx, dy):
        self.report.add_motion(dx, dy)

    def set_pose(self, yaw_deg, pitch_deg, valid=True):
        self.report.set_pose(yaw_deg, pitch_deg, valid)

    def set_flags(self, imu_ok=None, pressure_ok=None, classifier_state=None,
                  fault=None):
        if imu_ok is not None and not imu_ok:
            self.report.xy_valid = False
        if pressure_ok is not None:
            self.report.set_pressure_ok(pressure_ok)
        if classifier_state is not None:
            self.report.set_breath_state(breath_state_code(classifier_state))
        if fault is not None:
            self.report.set_fault(fault)

    def pop_commands(self):
        """Commands the controller wrote since the last call (CMD_* ints;
        CMD_CLEAR is already applied)."""
        return self.report.pop_commands()

    def deinit(self):
        if self._dev is not None:
            try:
                self._dev.deinit()
            except Exception:
                pass
        self._dev = None
        self._available = False

    # --- Bus side -------------------------------------------------

    def service(self, budget_s=0.0):
        """Answer every pending request; with ``budget_s`` > 0 keep
        answering until the budget has elapsed (the main loop's idle time,
        in place of ``time.sleep``)."""
        if not self._available:
            if budget_s > 0.0:
                time.sleep(budget_s)
            return
        deadline = time.monotonic() + budget_s
        while True:
            self._service_one()
            if time.monotonic() >= deadline:
                break

    def _service_one(self):
        """Handle at most one request. Returns True if there was one."""
        try:
            # timeout=-1: check once and return None if no request is
            # waiting (CircuitPython I2CTarget.request: 0 = wait forever,
            # negative = check once).
            req = self._dev.request(timeout=-1)
        except Exception as e:
            print("I2CTarget: request failed ({})".format(e))
            return False
        if req is None:
            return False
        is_read = False
        nbytes = None
        try:
            with req:
                if req.address != self._addr:
                    return True
                is_read = req.is_read
                if not is_read:
                    data = bytearray()
                    while len(data) < _MAX_WRITE:
                        b = req.read(1)
                        if not b:
                            break
                        data += b
                    self.report.on_write(data)
                else:
                    nbytes = req.write(self.report.on_read())
        except Exception as e:
            if self._verbose:
                print("I2CTarget: transaction failed ({})".format(e))
        finally:
            if is_read:
                self.report.on_read_done(nbytes)
        return True

"""SW mode only. See HOST_CONTROL.md for integration and safety conditions.

Bind read(register, length) -> bytes and write(register, bytes) to a single
BQ25756 at 7-bit address 0x6B. Bus errors must raise. No automatic retries.
"""

from time import monotonic

TIMER, CONTROL, PINS, POWER = 0x15, 0x17, 0x18, 0x19
WD_RST, DIS_CE_PIN, EN_CHG = 0x20, 0x10, 0x01


class SoftwareEnable:
    def __init__(self, read, write):
        self.read, self.write = read, write
        self._running = False
        self._off = None

    def _read(self, reg):
        (value,) = self.read(reg, 1)
        return value

    def _expect(self, reg, mask, expected):
        if self._read(reg) & mask != expected:
            raise RuntimeError(f"BQ25756 check failed at 0x{reg:02X}")

    def _identify(self):
        if self._read(0x3D) & 0x78 != 0x10:  # PART_NUM = 2, any silicon revision
            self._off = None
            raise RuntimeError("Unexpected device at 0x6B")

    def _write(self, reg, value):
        self.write(reg, bytes([value]))
        # WD_RST self-clears. A stale response or a bus failure aborts.
        self._expect(reg, 0xFF, value & ~WD_RST if reg == CONTROL else value)

    def inhibit(self):
        """First operation on connection. Leave EN_CHG, DIS_CE_PIN and bit 3 clear."""
        self._running = False
        self._off = None
        self._identify()
        # Never release HIZ on an unknown reverse-mode configuration.
        self._expect(POWER, 0x81, 0)
        self._off = self._read(CONTROL) & 0xC0  # preserve VRECHG
        self._write(CONTROL, self._off)

    def _verify(self, state, *, check_driver=False):
        self._identify()
        if self._approved() is not True:
            raise RuntimeError("Host has not verified the profile and operating conditions")
        # These 5 mΩ shunt settings are read-only here. The caller budgets both.
        for reg, ma in self._limits:
            low, high = self.read(reg, 2)
            if ((low | high << 8) >> 2 & 0x1FF) * 50 != ma:
                raise RuntimeError(f"Unexpected current limit at 0x{reg:02X}")
        self._expect(TIMER, 0x38, 0x18)  # 40 s watchdog and safety timer
        self._expect(PINS, 0xC8, 0xC0)   # ICHG and ILIM active, STAT4 off
        self._expect(POWER, 0xE1, 0)     # no reset, load, PFM or reverse
        self._expect(0x14, 0x09, 0x09)   # precharge and termination
        self._expect(0x1A, 0x01, 0)      # MPPT off
        self._expect(0x1C, 0x03, 0x03)   # TS and JEITA on
        self._expect(0x2C, 0x02, 0x02)   # VFB ADC disabled
        self._expect(0x22, 0xF0, 0x80)   # power good, normal TS
        # REGN may be off before starting. Check DRV_OKZ on subsequent service.
        self._expect(0x24, 0xFE if check_driver else 0xFC, 0)
        self._expect(0x21, 0x08, 0)      # watchdog has not expired
        self._expect(CONTROL, 0xFF, self._off | state)
        if monotonic() - self._last_reset >= 10:
            raise RuntimeError("Missed host service deadline")

    def start(self, approved, *, charge_ma, input_ma):
        """Explicit start. approved() must check limits and permissions on every call."""
        self.inhibit()
        self._approved = approved
        self._limits = ((0x02, charge_ma), (0x06, input_ma))
        # Example only: cap expected settings at the 75% fuse screen. This
        # also distinguishes an approved profile from the 20 A POR setting.
        if any(not 400 <= ma <= 1500 or ma % 50 for _, ma in self._limits):
            raise ValueError("Example expects 400–1500 mA in 50 mA steps")
        try:
            self._write(TIMER, (self._read(TIMER) & ~0x30) | 0x18)
            self._write(PINS, (self._read(PINS) & ~0x08) | 0xC0)
            self._write(POWER, self._read(POWER) & ~0xE1)
            self._last_reset = monotonic()
            self._write(CONTROL, self._off | WD_RST)
            self._verify(0)
            self._write(CONTROL, self._off | DIS_CE_PIN)
            self._verify(DIS_CE_PIN)
            self._write(CONTROL, self._off | DIS_CE_PIN | EN_CHG)
            self._verify(DIS_CE_PIN | EN_CHG)
            self._running = True
        except BaseException:
            self._running = False
            if self._off is not None:
                self.stop()
            raise

    def service(self):
        """Call only from a healthy control loop. Never re-arm after a missed check."""
        if not self._running:
            raise RuntimeError("Explicit start required")
        try:
            self._verify(DIS_CE_PIN | EN_CHG, check_driver=True)
            sent = monotonic()
            self._write(CONTROL, self._off | DIS_CE_PIN | EN_CHG | WD_RST)
            # A POR or expiry can race the full-byte WD_RST write. Recheck
            # while the original service deadline still applies.
            self._verify(DIS_CE_PIN | EN_CHG, check_driver=True)
            self._last_reset = sent
        except BaseException:
            self._running = False
            if self._off is not None:
                self.stop()
            raise

    def stop(self):
        """Disarm host servicing, then attempt an atomic disable and CE restore."""
        self._running = False
        if self._off is None:
            return self.inhibit()
        self._write(CONTROL, self._off)

"""Simulate register-level host loss. No I²C or attached hardware required."""

import unittest
from unittest.mock import patch

from bq25756 import SoftwareEnable


class Charger:
    def __init__(self):
        # Fixture settings for the test only. Timing and the power stage are not modeled.
        self.reg = {0x02: 80, 0x06: 96, 0x14: 0x0F, 0x15: 0x1D, 0x17: 0xC9,
                    0x18: 0xC0, 0x19: 0x20, 0x1A: 0x20, 0x1C: 0x57,
                    0x21: 0, 0x22: 0x80, 0x24: 0, 0x2C: 0x0A, 0x3D: 0x12}
        self.writes = []
        self.online = True
        self.ce_low = False

    def read(self, reg, length):
        if not self.online:
            raise OSError
        return self.reg[reg].to_bytes(length, 'little')

    def write(self, reg, data):
        if not self.online:
            raise OSError
        (value,) = data
        self.writes.append((reg, value))
        self.reg[0x21] &= ~8  # accepted writes re-enter host mode
        if reg == 0x17:
            value &= ~0x20
        self.reg[reg] = value

    def expire(self):
        if self.reg[0x15] & 0x30:
            self.reg[0x21] |= 8
            ctrl = self.reg[0x17]
            self.reg[0x17] = (ctrl & 0xD8) | ((ctrl >> 3) & 1)
            self.reg[0x02] = 0x0640  # charge limit resets, input limit retained

    @property
    def enabled(self):
        ctrl = self.reg[0x17]
        return bool(ctrl & 1 and (self.ce_low or ctrl & 0x10))


class TestSoftwareEnable(unittest.TestCase):
    def setUp(self):
        self.ic = Charger()
        self.driver = SoftwareEnable(self.ic.read, self.ic.write)
        self.approved = True

    def start(self):
        self.driver.start(lambda: self.approved, charge_ma=1000, input_ma=1200)

    def test_straps_and_start_order(self):
        self.assertFalse(self.ic.enabled)
        self.ic.reg[0x15] = 0x0D  # stale host left the watchdog disabled
        self.ic.ce_low = True
        self.assertTrue(self.ic.enabled)  # HW at POR, no host
        self.ic.ce_low = False
        self.start()
        self.assertEqual(self.ic.writes[0], (0x17, 0xC0))
        self.assertEqual(self.ic.writes[-2:], [(0x17, 0xD0), (0x17, 0xD1)])
        self.assertEqual(self.ic.reg[0x15], 0x1D)
        self.assertEqual(self.ic.reg[0x19], 0)
        self.driver.service()
        self.assertEqual(self.ic.writes[-1], (0x17, 0xF1))
        self.assertTrue(self.ic.enabled)
        self.driver.stop()
        self.assertFalse(self.ic.enabled)
        self.assertEqual(self.ic.reg[0x17], 0xC0)
        self.assertLessEqual({reg for reg, _ in self.ic.writes}, {0x15, 0x17, 0x18, 0x19})

    def test_watchdog_and_reconnect(self):
        self.start()
        self.ic.expire()
        self.assertEqual(self.ic.reg[0x17], 0xD0)
        self.assertFalse(self.ic.enabled)
        with self.assertRaises(RuntimeError):
            self.driver.service()
        with self.assertRaises(RuntimeError):
            self.start()  # 0x02 has reverted
        self.assertFalse(self.ic.enabled)

    def test_host_disconnected_during_charge(self):
        self.start()
        self.ic.online = False
        with self.assertRaises(OSError):
            self.driver.service()
        self.assertTrue(self.ic.enabled)  # cannot turn off instantly over a dead bus
        self.ic.expire()
        self.assertFalse(self.ic.enabled)
        self.ic.online = True
        with self.assertRaises(RuntimeError):
            self.driver.service()

    def test_wrong_device_never_written(self):
        self.ic.reg[0x3D] = 0
        with self.assertRaises(RuntimeError):
            self.start()
        self.assertEqual(self.ic.writes, [])

    def test_incomplete_override_readback(self):
        self.driver.write = lambda r, b: None if b == b'\xd0' else self.ic.write(r, b)
        with self.assertRaises(RuntimeError):
            self.start()
        self.assertNotIn((0x17, 0xD1), self.ic.writes)
        self.assertFalse(self.ic.enabled)

    def test_withdrawn_approval(self):
        self.start()
        self.approved = False
        with self.assertRaises(RuntimeError):
            self.driver.service()
        self.assertFalse(self.ic.enabled)

    def test_no_blind_watchdog_service(self):
        for reg, value in [(0x17, 0xC9), (0x17, 0xD9), (0x15, 0x0D), (0x21, 8),
                           (0x06, 0x640), (0x22, 0), (0x24, 0x10), (0x1C, 0)]:
            with self.subTest(reg=reg, value=value):
                self.setUp()
                self.start()
                self.ic.reg[reg] = value
                with self.assertRaises(RuntimeError):
                    self.driver.service()
                self.assertEqual(self.ic.writes[-1], (0x17, 0xC0))
                self.assertFalse(self.ic.enabled)
                with self.assertRaises(RuntimeError):
                    self.driver.service()

    def test_late_service(self):
        with patch("bq25756.monotonic", return_value=0) as clock:
            self.start()
            clock.return_value = 10
            with self.assertRaises(RuntimeError):
                self.driver.service()
            self.assertFalse(self.ic.enabled)

    def test_device_swapped_or_reverse_mode(self):
        for reg, bad in [(0x3D, 0), (0x19, 1)]:
            with self.subTest(reg=reg):
                self.setUp()
                self.driver.inhibit()
                self.ic.writes.clear()
                self.ic.reg[reg] = bad
                with self.assertRaises(RuntimeError):
                    self.driver.inhibit()
                with self.assertRaises(RuntimeError):
                    self.driver.stop()
                self.assertEqual(self.ic.writes, [])

    def test_reset_racing_the_control_write(self):
        for is_por in [False, True]:
            for enable in [0xD1, 0xF1]:
                with self.subTest(is_por=is_por, enable=enable):
                    self.setUp()

                    def race(reg, payload):
                        if reg == 0x17 and payload[0] == enable:
                            if is_por:
                                self.ic.reg = Charger().reg
                                self.ic.reg[0x02] = self.ic.reg[0x06] = 0x0640
                            else:
                                self.ic.expire()
                        self.ic.write(reg, payload)

                    self.driver.write = race
                    with self.assertRaises(RuntimeError):
                        self.start()
                        self.driver.service()
                    self.assertFalse(self.ic.enabled)
                    with self.assertRaises(RuntimeError):
                        self.driver.service()

    def test_delay_during_kick(self):
        with patch("bq25756.monotonic", return_value=0) as clock:
            self.start()

            def slow_write(reg, payload):
                clock.return_value = 10
                self.ic.write(reg, payload)

            self.driver.write = slow_write
            with self.assertRaises(RuntimeError):
                self.driver.service()
            self.assertFalse(self.ic.enabled)

    def test_device_swapped_during_service(self):
        self.start()
        self.ic.writes.clear()
        self.ic.reg[0x3D] = 0
        with self.assertRaises(RuntimeError):
            self.driver.service()
        self.assertEqual(self.ic.writes, [])

    def test_out_of_budget_or_unrepresentable_limits(self):
        for bad in (20000, 2000, 1550, 1025, 350):
            for charge, source in ((1000, bad), (bad, 1200)):
                with self.assertRaises(ValueError):
                    self.driver.start(lambda: True, charge_ma=charge, input_ma=source)
                self.assertFalse(self.ic.enabled)
                self.assertEqual(self.ic.writes[-1], (0x17, 0xC0))

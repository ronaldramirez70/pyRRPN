import datetime
import math
import unittest

from core.hp48_fractions import real_to_fraction_str, real_to_pi_fraction_str
from core.hp48_time import (
    current_hp48_date,
    current_hp48_time,
    date_add,
    ddays,
    format_tstr,
    hms_add,
    hms_sub,
    hms_to_hours,
    hours_to_hms,
)


class TestHP48TimeAndFractions(unittest.TestCase):
    def test_date_and_time_encoding(self):
        dt = datetime.datetime(2026, 12, 13, 12, 36, 9)
        self.assertAlmostEqual(current_hp48_date(dmy=False, now=dt), 12.132026)
        self.assertAlmostEqual(current_hp48_date(dmy=True, now=dt), 13.122026)
        self.assertAlmostEqual(current_hp48_time(now=dt), 12.3609)

    def test_date_add_ddays_and_tstr(self):
        self.assertAlmostEqual(date_add(12.132026, 30.0), 1.122027)
        self.assertAlmostEqual(ddays(12.132026, 12.312026), 18.0)
        self.assertEqual(format_tstr(12.132026, 12.3609), "SUN 12/13/26 12:36:09")
        self.assertEqual(format_tstr(13.122026, 12.3609, dmy=True), "SUN 13.12.2026 12:36:09")

    def test_hms_conversions_and_arithmetic(self):
        self.assertAlmostEqual(hours_to_hms(1.5), 1.30)
        self.assertAlmostEqual(hms_to_hours(1.30), 1.5)
        self.assertAlmostEqual(hms_add(1.30, 0.45), 2.15)
        self.assertAlmostEqual(hms_sub(1.30, 0.45), 0.45)

    def test_fractions_to_q_and_qpi(self):
        self.assertEqual(real_to_fraction_str(0.75), "3/4")
        self.assertEqual(real_to_fraction_str(1.0 / 3.0), "1/3")
        self.assertEqual(real_to_fraction_str(2.0), "2")
        self.assertEqual(real_to_pi_fraction_str(math.pi), "pi")
        self.assertEqual(real_to_pi_fraction_str(0.75 * math.pi), "3*pi/4")
        self.assertEqual(real_to_pi_fraction_str(-math.pi / 6.0), "-pi/6")

    def test_tstr_ampm_ticks_clkadj_and_alarms(self):
        from core.hp48_time import (
            hp48_ticks,
            clkadj_offset,
            compute_date_offset,
            compute_time_offset,
            make_alarm_record,
            find_next_alarm,
        )

        self.assertEqual(format_tstr(12.132026, 15.0509, am_pm=True), "SUN 12/13/26 03:05:09 PM")
        self.assertEqual(format_tstr(12.132026, 0.0509, am_pm=True), "SUN 12/13/26 12:05:09 AM")

        dt = datetime.datetime(2026, 12, 13, 12, 0, 0)
        t0 = hp48_ticks(0.0, now=dt)
        t1 = hp48_ticks(1.0, now=dt)
        self.assertEqual(t1 - t0, 8192)
        self.assertAlmostEqual(clkadj_offset(8192), 1.0)

        off_d = compute_date_offset(12.252026, dmy=False, now=dt)
        sim_d = dt + datetime.timedelta(seconds=off_d)
        self.assertEqual(sim_d.date(), datetime.date(2026, 12, 25))

        off_t = compute_time_offset(18.3015, now=dt)
        sim_t = dt + datetime.timedelta(seconds=off_t)
        self.assertEqual(sim_t.time(), datetime.time(18, 30, 15))

        a1 = make_alarm_record(12.202026, 9.0)
        a2 = make_alarm_record(12.152026, 8.3)
        nxt = find_next_alarm([a1, a2])
        self.assertIsNotNone(nxt)
        self.assertEqual(nxt[0], 2)
        a2["ack"] = True
        nxt2 = find_next_alarm([a1, a2])
        self.assertEqual(nxt2[0], 1)


if __name__ == "__main__":
    unittest.main()

"""Funciones de fecha, hora y formato HMS estilo HP-48GX."""

from __future__ import annotations

import datetime


def decode_hp48_date(val: float, dmy: bool = False) -> datetime.date:
    s = f"{abs(float(val)):.6f}"
    int_p, frac_p = s.split(".", 1)
    p1 = int(int_p)
    p2 = int(frac_p[:2])
    year = int(frac_p[2:6])
    if dmy:
        day, month = p1, p2
    else:
        month, day = p1, p2
    return datetime.date(year, month, day)


def encode_hp48_date(d: datetime.date, dmy: bool = False) -> float:
    if dmy:
        return float(f"{d.day}.{d.month:02d}{d.year:04d}")
    return float(f"{d.month}.{d.day:02d}{d.year:04d}")


def current_hp48_date(dmy: bool = False, now: datetime.datetime | None = None) -> float:
    dt = now or datetime.datetime.now()
    return encode_hp48_date(dt.date(), dmy=dmy)


def current_hp48_time(now: datetime.datetime | None = None) -> float:
    dt = now or datetime.datetime.now()
    return float(f"{dt.hour}.{dt.minute:02d}{dt.second:02d}")


def date_add(date_val: float, days: float, dmy: bool = False) -> float:
    d = decode_hp48_date(date_val, dmy=dmy)
    res = d + datetime.timedelta(days=int(round(days)))
    return encode_hp48_date(res, dmy=dmy)


def ddays(date1_val: float, date2_val: float, dmy: bool = False) -> float:
    d1 = decode_hp48_date(date1_val, dmy=dmy)
    d2 = decode_hp48_date(date2_val, dmy=dmy)
    return float((d2 - d1).days)


def format_tstr(date_val: float, time_val: float, dmy: bool = False) -> str:
    d = decode_hp48_date(date_val, dmy=dmy)
    t_str = f"{abs(float(time_val)):.6f}"
    hh_s, frac_s = t_str.split(".", 1)
    hh = int(hh_s) % 24
    mm = int(frac_s[0:2])
    ss = int(frac_s[2:4])
    wk = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")[d.weekday()]
    if dmy:
        return f"{wk} {d.day:02d}.{d.month:02d}.{d.year:04d} {hh:02d}:{mm:02d}:{ss:02d}"
    return f"{wk} {d.month:02d}/{d.day:02d}/{d.year % 100:02d} {hh:02d}:{mm:02d}:{ss:02d}"


def hms_to_hours(hms: float) -> float:
    sign = -1.0 if hms < 0 else 1.0
    a = abs(float(hms))
    h = int(a)
    rem = (a - h) * 100.0
    m = int(rem + 1e-9)
    s = (rem - m) * 100.0
    return sign * (h + m / 60.0 + s / 3600.0)


def hours_to_hms(hours: float) -> float:
    sign = -1.0 if hours < 0 else 1.0
    total_sec = abs(float(hours)) * 3600.0
    h = int(total_sec // 3600.0)
    total_sec -= h * 3600.0
    m = int(total_sec // 60.0)
    s = total_sec - m * 60.0
    if s >= 59.999999:
        s = 0.0
        m += 1
    if m >= 60:
        m -= 60
        h += 1
    return round(sign * (h + m / 100.0 + s / 10000.0), 8)


def hms_add(hms1: float, hms2: float) -> float:
    return hours_to_hms(hms_to_hours(hms1) + hms_to_hours(hms2))


def hms_sub(hms1: float, hms2: float) -> float:
    return hours_to_hms(hms_to_hours(hms1) - hms_to_hours(hms2))

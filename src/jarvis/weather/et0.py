"""FAO-56 daily reference ET (Penman-Monteith) from NASA POWER daily data."""
from __future__ import annotations

from dataclasses import dataclass
from math import acos, cos, exp, isfinite, pi, sin, sqrt, tan

from .models import DailyWeather


@dataclass(frozen=True)
class ET0Result:
    date: str
    et0_mm_day: float
    net_radiation_mj_m2_day: float
    net_shortwave_mj_m2_day: float
    net_longwave_mj_m2_day: float
    actual_vapour_pressure_kpa: float
    saturation_vapour_pressure_kpa: float
    delta_kpa_c: float
    psychrometric_constant_kpa_c: float
    extraterrestrial_radiation_mj_m2_day: float
    method: str = "FAO-56 Penman-Monteith daily"
    warnings: tuple[str, ...] = ()


def _svp(temp_c: float) -> float:
    return 0.6108 * exp((17.27 * temp_c) / (temp_c + 237.3))


def _extraterrestrial_radiation(day_of_year: int, latitude_deg: float) -> float:
    lat = latitude_deg * pi / 180
    dr = 1 + 0.033 * cos(2 * pi * day_of_year / 365)
    solar_declination = 0.409 * sin(2 * pi * day_of_year / 365 - 1.39)
    x = -tan(lat) * tan(solar_declination)
    ws = pi if x <= -1 else 0.0 if x >= 1 else acos(x)
    gsc = 0.0820
    return (24 * 60 / pi) * gsc * dr * (
        ws * sin(lat) * sin(solar_declination)
        + cos(lat) * cos(solar_declination) * sin(ws)
    )


def _net_longwave_radiation(
    tmax_c: float,
    tmin_c: float,
    ea_kpa: float,
    rs_rso: float,
) -> float:
    tmax_k = tmax_c + 273.16
    tmin_k = tmin_c + 273.16
    cloud_term = min(1.0, max(0.3, rs_rso))
    return (
        4.903e-9
        * ((tmax_k**4 + tmin_k**4) / 2)
        * (0.34 - 0.14 * sqrt(max(ea_kpa, 0)))
        * (1.35 * cloud_term - 0.35)
    )


def calculate_et0(weather: DailyWeather, *, elevation_m: float = 0.0) -> ET0Result:
    vals = [
        weather.tmean_c,
        weather.tmax_c,
        weather.tmin_c,
        weather.relative_humidity_mean_pct,
        weather.wind_speed_2m_m_s,
        weather.solar_radiation_mj_m2_day,
        weather.precipitation_mm_day,
        weather.latitude,
        elevation_m,
    ]
    if not all(isfinite(float(value)) for value in vals):
        raise ValueError("Weather inputs must be finite")
    if (
        weather.tmin_c <= -100
        or weather.tmax_c > 65
        or weather.tmin_c > weather.tmean_c
        or weather.tmean_c > weather.tmax_c
    ):
        raise ValueError("Invalid temperature range/order")
    if (
        not 0 <= weather.relative_humidity_mean_pct <= 100
        or weather.wind_speed_2m_m_s < 0
        or weather.solar_radiation_mj_m2_day < 0
    ):
        raise ValueError("Invalid RH, wind speed, or solar radiation")
    if not -90 <= weather.latitude <= 90 or not -500 <= elevation_m <= 9000:
        raise ValueError("Invalid latitude or elevation")

    tmean, tmax, tmin = weather.tmean_c, weather.tmax_c, weather.tmin_c
    es = (_svp(tmax) + _svp(tmin)) / 2
    # With mean RH only, FAO-56 recommends ea ≈ RHmean × mean saturation vapour pressure.
    ea = es * weather.relative_humidity_mean_pct / 100
    delta = 4098 * _svp(tmean) / ((tmean + 237.3) ** 2)

    pressure = weather.surface_pressure_kpa
    if pressure is None:
        pressure = 101.3 * (((293 - 0.0065 * elevation_m) / 293) ** 5.26)
    else:
        if not isfinite(float(pressure)):
            raise ValueError("Surface pressure must be finite")
        if not 30.0 <= pressure <= 110.0:
            raise ValueError("Surface pressure must be between 30 and 110 kPa")

    gamma = 0.000665 * pressure
    ra = _extraterrestrial_radiation(weather.date.timetuple().tm_yday, weather.latitude)
    rso = (0.75 + 2e-5 * elevation_m) * ra
    rs = weather.solar_radiation_mj_m2_day
    rns = 0.77 * rs

    if rso <= 0.1:
        cloud_term = 1.0
        warnings = ["Extraterrestrial radiation near zero; clear-sky ratio set conservatively."]
    else:
        cloud_term = min(1.0, max(0.3, rs / rso))
        warnings = []

    # Longwave radiation must be calculated in both branches, including polar-night conditions.
    rnl = _net_longwave_radiation(tmax, tmin, ea, cloud_term)
    rn = rns - rnl
    u2 = weather.wind_speed_2m_m_s
    numerator = (
        0.408 * delta * rn
        + gamma * (900 / (tmean + 273)) * u2 * max(es - ea, 0)
    )
    denominator = delta + gamma * (1 + 0.34 * u2)
    et0 = max(0.0, numerator / denominator)

    if rs > rso * 1.05 and rso > 0.1:
        warnings.append(
            "Measured solar radiation exceeds estimated clear-sky radiation; review weather quality/elevation."
        )
    if et0 == 0:
        warnings.append("Computed ET0 is zero; verify inputs and weather data quality.")

    return ET0Result(
        weather.date.isoformat(),
        et0,
        rn,
        rns,
        rnl,
        ea,
        es,
        delta,
        gamma,
        ra,
        warnings=tuple(warnings),
    )

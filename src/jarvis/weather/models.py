"""Typed weather data contracts with explicit units and provenance."""
from dataclasses import dataclass, asdict
from datetime import date, datetime, timezone
from typing import Optional

@dataclass(frozen=True)
class DailyWeather:
    date: date
    latitude: float
    longitude: float
    tmean_c: float
    tmax_c: float
    tmin_c: float
    relative_humidity_mean_pct: float
    wind_speed_2m_m_s: float
    solar_radiation_mj_m2_day: float
    precipitation_mm_day: float
    surface_pressure_kpa: Optional[float] = None
    source: str = "NASA POWER Daily API"
    retrieved_at: str = ""
    quality_flags: tuple[str, ...] = ()

    def to_dict(self):
        data = asdict(self)
        data["date"] = self.date.isoformat()
        data["quality_flags"] = list(self.quality_flags)
        return data

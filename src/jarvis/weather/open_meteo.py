"""Open-Meteo daily forecast adapter for irrigation planning.

ET0 is the API's FAO-56 reference evapotranspiration variable. It is not
crop ET; crop ET is calculated separately from an explicit Kc.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from math import isfinite
from time import monotonic
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE_URL = "https://api.open-meteo.com/v1/forecast"
SOURCE_URL = "https://open-meteo.com/en/docs"
_CACHE: dict[tuple[float, float, int], tuple[float, dict]] = {}
_CACHE_TTL_SECONDS = 1800


class ForecastProviderError(RuntimeError):
    """Raised when a usable daily forecast cannot be obtained."""


def _finite_nonnegative(name: str, value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ForecastProviderError(f"Open-Meteo returned invalid {name}") from exc
    if not isfinite(number) or number < 0:
        raise ForecastProviderError(f"Open-Meteo returned invalid {name}")
    return number


def fetch_daily_forecast(
    latitude: float,
    longitude: float,
    forecast_days: int = 7,
    *,
    timeout: float = 20.0,
    opener=None,
) -> dict:
    """Fetch up to 16 days of daily FAO-56 ET0 and precipitation."""
    lat, lon = float(latitude), float(longitude)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude/longitude out of range")
    if isinstance(forecast_days, bool) or not 1 <= int(forecast_days) <= 16:
        raise ValueError("forecast_days must be between 1 and 16")

    cache_key = (round(lat, 4), round(lon, 4), int(forecast_days))
    if opener is None:
        cached = _CACHE.get(cache_key)
        if cached and monotonic() - cached[0] < _CACHE_TTL_SECONDS:
            return cached[1]

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "et0_fao_evapotranspiration,precipitation_sum",
        "forecast_days": int(forecast_days),
        "timezone": "auto",
    }
    url = BASE_URL + "?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "VariaJarvis/1.0 irrigation decision support"})
    try:
        response = (opener or urlopen)(request, timeout=timeout)
        raw = response.read() if hasattr(response, "read") else response
        payload = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        daily = payload["daily"]
        dates = daily["time"]
        eto_values = daily["et0_fao_evapotranspiration"]
        rain_values = daily["precipitation_sum"]
        if not dates or len(dates) != len(eto_values) or len(dates) != len(rain_values):
            raise ForecastProviderError("Open-Meteo returned misaligned daily forecast arrays")

        days = []
        for raw_day, raw_eto, raw_rain in zip(dates, eto_values, rain_values):
            if raw_eto is None or raw_rain is None:
                raise ForecastProviderError(f"Open-Meteo forecast is incomplete for {raw_day}")
            days.append({
                "day": date.fromisoformat(raw_day),
                "et0_mm": _finite_nonnegative("ET0", raw_eto),
                "rainfall_mm": _finite_nonnegative("precipitation", raw_rain),
                "source": "Open-Meteo daily forecast (FAO-56 ET0)",
            })
        result = {
            "latitude": payload.get("latitude", lat),
            "longitude": payload.get("longitude", lon),
            "timezone": payload.get("timezone"),
            "source": "Open-Meteo daily forecast",
            "source_url": SOURCE_URL,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "days": days,
        }
        if opener is None:
            _CACHE[cache_key] = (monotonic(), result)
        return result
    except ForecastProviderError:
        raise
    except Exception as exc:
        raise ForecastProviderError(f"Open-Meteo request/response failed: {exc}") from exc

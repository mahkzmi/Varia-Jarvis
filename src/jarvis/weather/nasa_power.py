"""NASA POWER daily point weather adapter. Network calls are injectable for tests."""
from __future__ import annotations
import json
from datetime import date, datetime, timezone
from math import isfinite
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from .models import DailyWeather

BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETERS = "T2M,T2M_MAX,T2M_MIN,RH2M,WS2M,ALLSKY_SFC_SW_DWN,PRECTOTCORR,PS"

class WeatherProviderError(RuntimeError):
    pass


def _valid_number(name, value, *, minimum=None, maximum=None):
    try: number = float(value)
    except (TypeError, ValueError): raise WeatherProviderError(f"NASA POWER returned invalid {name}")
    if not isfinite(number) or number <= -900:
        raise WeatherProviderError(f"NASA POWER has no valid value for {name} on the requested date")
    if minimum is not None and number < minimum or maximum is not None and number > maximum:
        raise WeatherProviderError(f"NASA POWER value for {name} is outside plausible bounds")
    return number


def fetch_daily_weather(
    latitude: float,
    longitude: float,
    day: date,
    *,
    site_elevation_m: float | None = None,
    timeout: float = 20.0,
    opener=None,
) -> DailyWeather:
    """Fetch one date; does not silently substitute another date or climatology."""
    lat, lon = float(latitude), float(longitude)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude/longitude out of range")
    if not isinstance(day, date):
        raise TypeError("day must be datetime.date")
    stamp = day.strftime("%Y%m%d")
    params = {"parameters": PARAMETERS.replace(",PS", ",PSC") if site_elevation_m is not None else PARAMETERS, "community": "AG", "longitude": lon,
              "latitude": lat, "start": stamp, "end": stamp, "format": "JSON"}

    if site_elevation_m is not None:
        elevation = float(site_elevation_m)
        if not isfinite(elevation) or not -500 <= elevation <= 9000:
            raise ValueError("Site elevation must be finite and between -500 and 9000 meters")
        params["site-elevation"] = elevation

    url = BASE_URL + "?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "VariaJarvis/0.1 (agricultural decision support)"})
    try:
        response = (opener or urlopen)(request, timeout=timeout)
        raw = response.read() if hasattr(response, "read") else response
        payload = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
        properties = payload["properties"]["parameter"]
        def get(parameter):
            series = properties[parameter]
            return _valid_number(parameter, series[stamp])
        tmean = get("T2M")
        tmax = get("T2M_MAX")
        tmin = get("T2M_MIN")
        rh = _valid_number("RH2M", get("RH2M"), minimum=0, maximum=100)
        wind = _valid_number("WS2M", get("WS2M"), minimum=0)
        radiation = _valid_number("ALLSKY_SFC_SW_DWN", get("ALLSKY_SFC_SW_DWN"), minimum=0)
        rain = _valid_number("PRECTOTCORR", get("PRECTOTCORR"), minimum=0)
        pressure_key = "PSC" if site_elevation_m is not None else "PS"
        pressure = _valid_number(pressure_key, get(pressure_key), minimum=30, maximum=110)
        if tmin <= -100 or tmax > 65:
            raise WeatherProviderError("NASA POWER temperature is outside supported bounds")

        if tmin > tmean or tmean > tmax:
            raise WeatherProviderError("Temperature ordering is physically inconsistent")
        return DailyWeather(day, lat, lon, tmean, tmax, tmin, rh, wind, radiation, rain,
                            pressure, retrieved_at=datetime.now(timezone.utc).isoformat())
    except WeatherProviderError:
        raise
    except Exception as exc:
        raise WeatherProviderError(f"NASA POWER request/response failed: {exc}") from exc

import json
from io import BytesIO
from urllib.parse import parse_qs, urlparse

import pytest

from jarvis.weather.open_meteo import ForecastProviderError, fetch_daily_forecast


def test_fetch_daily_forecast_parses_fao56_et0_and_rain():
    payload = {
        "latitude": 29.1,
        "longitude": 58.3,
        "timezone": "Asia/Tehran",
        "daily": {
            "time": ["2026-12-11", "2026-12-12"],
            "et0_fao_evapotranspiration": [3.2, 4.1],
            "precipitation_sum": [0.0, 1.5],
        },
    }

    def opener(request, timeout):
        query = parse_qs(urlparse(request.full_url).query)
        assert query["daily"] == ["et0_fao_evapotranspiration,precipitation_sum"]
        assert query["forecast_days"] == ["2"]
        return BytesIO(json.dumps(payload).encode())

    result = fetch_daily_forecast(29.1, 58.3, 2, opener=opener)
    assert len(result["days"]) == 2
    assert result["days"][0]["et0_mm"] == 3.2
    assert result["days"][1]["rainfall_mm"] == 1.5
    assert result["days"][0]["source"].startswith("Open-Meteo")


def test_forecast_rejects_missing_daily_values():
    payload = {"daily": {"time": ["2026-12-11"], "et0_fao_evapotranspiration": [None], "precipitation_sum": [0]}}

    def opener(request, timeout):
        return BytesIO(json.dumps(payload).encode())

    with pytest.raises(ForecastProviderError):
        fetch_daily_forecast(29.1, 58.3, 1, opener=opener)


def test_forecast_rejects_invalid_coordinates_and_horizon():
    with pytest.raises(ValueError):
        fetch_daily_forecast(120, 58.3, 7, opener=lambda *a, **k: None)
    with pytest.raises(ValueError):
        fetch_daily_forecast(29.1, 58.3, 17, opener=lambda *a, **k: None)

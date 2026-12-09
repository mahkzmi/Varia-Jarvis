import json
from datetime import date
from types import SimpleNamespace
import pytest
from jarvis.weather.models import DailyWeather
from jarvis.weather.nasa_power import fetch_daily_weather, WeatherProviderError
from jarvis.weather.et0 import calculate_et0
from jarvis.weather.workflow import assess_farm_day, WorkflowInputError
from jarvis.weather.service import assess_registered_farm_day
from jarvis.agent import VariaJarvisAgent
from jarvis.weather.et0 import calculate_et0, _net_longwave_radiation

DAY = date(2026, 6, 15)

def sample_weather():
    return DailyWeather(DAY, 29.0, 58.0, 32.0, 40.0, 24.0, 25.0, 2.0, 22.0, 0.0, 95.0,
                        retrieved_at="2026-06-16T00:00:00+00:00")

def profile(**overrides):
    data = dict(farm_id="bam-01", latitude=29.0, longitude=58.0, location_name="Bam, Kerman",
                crop="date palm", cultivar="Mazafati", kc=0.90, theta_fc=0.30,
                theta_wp=0.15, root_depth_m=1.0, depletion_fraction_p=0.40)
    data.update(overrides)
    return SimpleNamespace(**data)

class FakeResponse:
    def __init__(self, payload): self.payload = payload
    def read(self): return json.dumps(self.payload).encode()

def test_nasa_power_parses_daily_parameters():
    stamp = DAY.strftime("%Y%m%d")
    params = {"T2M": 30, "T2M_MAX": 38, "T2M_MIN": 22, "RH2M": 30, "WS2M": 2.1,
              "ALLSKY_SFC_SW_DWN": 21, "PRECTOTCORR": 0.2, "PS": 95}
    payload = {"properties": {"parameter": {k: {stamp: v} for k, v in params.items()}}}
    def opener(req, timeout):
        assert "latitude=29.0" in req.full_url
        return FakeResponse(payload)
    result = fetch_daily_weather(29, 58, DAY, opener=opener)
    assert result.tmean_c == 30
    assert result.surface_pressure_kpa == 95
    assert result.precipitation_mm_day == 0.2

def test_nasa_power_missing_value_fails_closed():
    stamp = DAY.strftime("%Y%m%d")
    params = {"T2M": -999, "T2M_MAX": 38, "T2M_MIN": 22, "RH2M": 30, "WS2M": 2.1,
              "ALLSKY_SFC_SW_DWN": 21, "PRECTOTCORR": 0.2, "PS": 95}
    payload = {"properties": {"parameter": {k: {stamp: v} for k, v in params.items()}}}
    with pytest.raises(WeatherProviderError):
        fetch_daily_weather(29, 58, DAY, opener=lambda *a, **k: FakeResponse(payload))

def test_nasa_power_rejects_bad_coordinates():
    with pytest.raises(ValueError): fetch_daily_weather(95, 58, DAY)

def test_nasa_power_rejects_inconsistent_temperatures():
    stamp = DAY.strftime("%Y%m%d")
    params = {"T2M": 20, "T2M_MAX": 18, "T2M_MIN": 22, "RH2M": 30, "WS2M": 2.1,
              "ALLSKY_SFC_SW_DWN": 21, "PRECTOTCORR": 0.2, "PS": 95}
    payload = {"properties": {"parameter": {k: {stamp: v} for k, v in params.items()}}}
    with pytest.raises(WeatherProviderError):
        fetch_daily_weather(29, 58, DAY, opener=lambda *a, **k: FakeResponse(payload))

def test_fao56_et0_is_finite_and_nonnegative():
    result = calculate_et0(sample_weather(), elevation_m=1000)
    assert result.et0_mm_day >= 0
    assert result.net_radiation_mj_m2_day == pytest.approx(result.net_shortwave_mj_m2_day - result.net_longwave_mj_m2_day)
    assert result.method.startswith("FAO-56")

def test_et0_rejects_invalid_weather():
    bad = DailyWeather(DAY, 29, 58, 32, 40, 24, 120, 2, 22, 0, 95)
    with pytest.raises(ValueError): calculate_et0(bad)

def test_workflow_calculates_weather_etc_and_decision():
    result = assess_farm_day(profile(), DAY, depletion_mm=65,
                             weather_provider=lambda lat, lon, day: sample_weather(), elevation_m=1000)
    assert result["et0"]["et0_mm_day"] >= 0
    assert result["etc"]["etc_mm_day"] == pytest.approx(result["et0"]["et0_mm_day"] * 0.9)
    assert result["irrigation"]["taw_mm"] == pytest.approx(150)
    assert result["irrigation"]["raw_mm"] == pytest.approx(60)
    assert result["irrigation"]["irrigate_now"] is True
    assert len(result["warnings"]) >= 3

def test_workflow_can_return_weather_and_etc_without_soil_depletion():
    result = assess_farm_day(profile(), DAY, weather_provider=lambda *a: sample_weather())
    assert result["irrigation"] is None
    assert result["etc"]["etc_mm_day"] > 0

def test_workflow_does_not_guess_crop_coefficient():
    with pytest.raises(WorkflowInputError, match="kc"):
        assess_farm_day(profile(kc=None), DAY, weather_provider=lambda *a: sample_weather())

def test_workflow_does_not_guess_coordinates():
    with pytest.raises(WorkflowInputError, match="latitude"):
        assess_farm_day(profile(latitude=None), DAY, weather_provider=lambda *a: sample_weather())

def test_workflow_requires_soil_inputs_only_when_decision_requested():
    with pytest.raises(WorkflowInputError, match="theta_fc"):
        assess_farm_day(profile(theta_fc=None), DAY, depletion_mm=20,
                        weather_provider=lambda *a: sample_weather())

def test_registered_farm_service_uses_agent_profile_store():
    agent = VariaJarvisAgent()
    agent.profile_store.save(__import__('jarvis.agent.models', fromlist=['FarmProfile']).FarmProfile(
        farm_id="farm-x", latitude=29, longitude=58, location_name="Bam", crop="date palm",
        cultivar="Mazafati", kc=0.9))
    result = assess_registered_farm_day(agent, "farm-x", DAY,
        weather_provider=lambda *a: sample_weather())
    assert result["farm_id"] == "farm-x"
    assert result["farm"]["cultivar"] == "Mazafati"

def test_provider_error_is_not_silently_replaced():
    def fail(*args): raise WeatherProviderError("network unavailable")
    with pytest.raises(WeatherProviderError, match="network unavailable"):
        assess_farm_day(profile(), DAY, weather_provider=fail)

def test_fao56_example_11_net_longwave_radiation():
    result = _net_longwave_radiation(
        tmax_c=25.1,
        tmin_c=19.1,
        ea_kpa=2.1,
        rs_rso=14.5 / 18.8,
    )

    assert result == pytest.approx(3.5, abs=0.05)


@pytest.mark.parametrize("pressure", [float("nan"), float("inf"), float("-inf")])
def test_et0_rejects_non_finite_surface_pressure(pressure):
    bad = DailyWeather(
        DAY, 29, 58, 32, 40, 24, 25, 2, 22, 0,
        pressure
    )
    with pytest.raises(ValueError, match="Surface pressure must be finite"):
        calculate_et0(bad)


@pytest.mark.parametrize("pressure", [0, -1, 29, 111, 200])
def test_et0_rejects_out_of_range_surface_pressure(pressure):
    bad = DailyWeather(
        DAY, 29, 58, 32, 40, 24, 25, 2, 22, 0,
        pressure
    )
    with pytest.raises(ValueError, match="between 30 and 110"):
        calculate_et0(bad)


def test_et0_accepts_valid_surface_pressure():
    result = calculate_et0(sample_weather())
    assert result.psychrometric_constant_kpa_c == pytest.approx(0.000665 * 95)
@pytest.mark.parametrize(
    "tmean,tmax,tmin",
    [
        (20, 38, -101),
        (40, 66, 24),
    ],
)
def test_nasa_power_rejects_temperature_outside_supported_bounds(tmean, tmax, tmin):
    stamp = DAY.strftime("%Y%m%d")
    params = {
        "T2M": tmean, "T2M_MAX": tmax, "T2M_MIN": tmin,
        "RH2M": 30, "WS2M": 2.1,
        "ALLSKY_SFC_SW_DWN": 21, "PRECTOTCORR": 0.2, "PS": 95,
    }
    payload = {"properties": {"parameter": {k: {stamp: v} for k, v in params.items()}}}

    with pytest.raises(WeatherProviderError, match="outside supported bounds"):
        fetch_daily_weather(29, 58, DAY, opener=lambda *a, **k: FakeResponse(payload))

def test_nasa_power_uses_elevation_corrected_pressure():
    stamp = DAY.strftime("%Y%m%d")
    params = {
        "T2M": 16.27, "T2M_MAX": 23.57, "T2M_MIN": 10.61,
        "RH2M": 50.24, "WS2M": 1.28,
        "ALLSKY_SFC_SW_DWN": 13.16, "PRECTOTCORR": 0,
        "PS": 85.42, "PSC": 92.47,
    }
    payload = {"properties": {"parameter": {
        k: {stamp: v} for k, v in params.items()
    }}}

    def opener(req, timeout):
        assert "site-elevation=1060" in req.full_url
        assert "PSC" in req.full_url
        return FakeResponse(payload)

    result = fetch_daily_weather(
        29.106, 58.357, DAY,
        site_elevation_m=1060,
        opener=opener,
    )

    assert result.surface_pressure_kpa == pytest.approx(92.47)
    assert result.surface_pressure_kpa == pytest.approx(92.47)

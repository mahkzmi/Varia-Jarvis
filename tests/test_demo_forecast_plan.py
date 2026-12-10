from datetime import date

from fastapi.testclient import TestClient

from jarvis.api import create_app


def fake_forecast(latitude, longitude, forecast_days):
    return {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "Asia/Tehran",
        "source": "test fixture",
        "source_url": "https://example.test/weather",
        "retrieved_at": "2026-12-11T00:00:00+00:00",
        "days": [
            {"day": date(2026, 12, 11), "et0_mm": 4.0, "rainfall_mm": 0.0, "source": "fixture"},
            {"day": date(2026, 12, 12), "et0_mm": 3.0, "rainfall_mm": 2.0, "source": "fixture"},
        ][:forecast_days],
    }


def payload():
    return {
        "latitude": 29.1,
        "longitude": 58.3,
        "forecast_days": 2,
        "kc": 0.9,
        "kc_source": "published reference; not locally validated",
        "theta_fc": 0.30,
        "theta_wp": 0.15,
        "soil_source": "laboratory soil analysis",
        "root_depth_m": 1.0,
        "depletion_fraction_p": 0.4,
        "initial_depletion_mm": 50,
        "farm_area_m2": 1000,
        "application_efficiency": 0.85,
        "effective_rainfall_fraction": 0.8,
        "emitter_count": 100,
        "emitter_flow_lph": 8,
    }


def test_public_forecast_plan_returns_explainable_daily_schedule(tmp_path):
    app = create_app(
        database_path=str(tmp_path / "demo.sqlite3"),
        forecast_provider=fake_forecast,
    )
    client = TestClient(app)
    response = client.post("/v1/demo/forecast-plan", json=payload())
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["soil"]["taw_mm"] == 150
    assert result["daily_plan"][0]["etc_mm"] == 3.6
    assert result["daily_plan"][0]["forecast_source"] == "fixture"
    assert result["daily_plan"][0]["runtime_hours"] is not None
    assert result["decision"]["confidence"] == "low"
    assert any("manually supplied" in warning for warning in result["warnings"])


def test_public_forecast_plan_derives_depletion_from_recent_sensor(tmp_path):
    app = create_app(
        database_path=str(tmp_path / "demo.sqlite3"),
        forecast_provider=fake_forecast,
    )
    client = TestClient(app)
    body = payload()
    body.pop("initial_depletion_mm")
    body["theta_vwc"] = 0.22
    body["soil_observation_date"] = date.today().isoformat()
    body["measurement_depth_cm"] = 30
    response = client.post("/v1/demo/forecast-plan", json=body)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["soil"]["state_source"] == "single_sensor_proxy"
    assert abs(result["soil"]["initial_depletion_mm"] - 80) < 1e-8
    assert result["decision"]["confidence"] == "low"


def test_public_forecast_plan_uses_depth_weighted_multi_sensor_profile(tmp_path):
    app = create_app(
        database_path=str(tmp_path / "demo.sqlite3"),
        forecast_provider=fake_forecast,
    )
    client = TestClient(app)
    body = payload()
    body.pop("initial_depletion_mm")
    body["soil_observation_date"] = date.today().isoformat()
    body["soil_profile_readings"] = [
        {"depth_cm": 15, "theta_vwc": 0.25},
        {"depth_cm": 30, "theta_vwc": 0.24},
        {"depth_cm": 60, "theta_vwc": 0.22},
    ]
    response = client.post("/v1/demo/forecast-plan", json=body)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["soil"]["state_source"] == "measured_multi_depth_profile"
    assert abs(result["soil"]["theta_root_zone_estimate"] - 0.23125) < 1e-8
    assert abs(result["soil"]["initial_depletion_mm"] - 68.75) < 1e-8
    assert result["soil"]["profile_coverage_depth_cm"] == 60
    assert result["soil"]["profile_reading_count"] == 3
    assert result["decision"]["confidence"] == "low"
    assert any("do not cover" in warning for warning in result["warnings"])


def test_public_forecast_plan_rejects_ambiguous_initial_soil_state(tmp_path):
    app = create_app(
        database_path=str(tmp_path / "demo.sqlite3"),
        forecast_provider=fake_forecast,
    )
    client = TestClient(app)
    body = payload()
    body.pop("initial_depletion_mm")
    response = client.post("/v1/demo/forecast-plan", json=body)
    assert response.status_code == 422

from fastapi.testclient import TestClient
from jarvis.api import create_app


def make_client(tmp_path):
    app = create_app(database_path=str(tmp_path / "api.sqlite3"), owner_resolver=lambda token: {"token-a":"alice", "token-b":"bob"}.get(token))
    return TestClient(app)


def auth(token="token-a"):
    return {"Authorization": f"Bearer {token}"}


def test_auth_required_and_health(tmp_path):
    c = make_client(tmp_path)
    root = c.get("/")
    assert root.status_code == 200
    assert root.json()["service"] == "VariaJarvis API"
    assert c.head("/").status_code == 200
    health = c.get("/health")
    assert health.status_code == 200
    assert health.json()["auth_configured"] is True
    assert health.json()["weather_assessment_configured"] is False
    assert c.get("/v1/farms").status_code == 401


def test_owner_isolation(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/v1/farms", headers=auth(), json={"name":"Bam orchard", "latitude":29.1, "longitude":58.3, "crop":"date palm"})
    assert r.status_code == 201, r.text
    farm_id = r.json()["id"]
    assert c.get(f"/v1/farms/{farm_id}", headers=auth("token-b")).status_code == 404


def test_farm_history_and_summary(tmp_path):
    c = make_client(tmp_path)
    farm = c.post("/v1/farms", headers=auth(), json={"name":"Farm"}).json()
    fid = farm["id"]
    event = c.post(f"/v1/farms/{fid}/irrigation-events", headers=auth(), json={"occurred_at":"2026-12-08", "volume_liters":1200})
    assert event.status_code == 201, event.text
    soil = c.post(f"/v1/farms/{fid}/soil-observations", headers=auth(), json={"observed_at":"2026-12-08", "theta_vwc":0.24, "ec_ds_m":1.2, "ec_basis":"ECe"})
    assert soil.status_code == 201, soil.text
    assert soil.json()["ec_basis"] == "ECe"
    assert "[EC basis:" not in (soil.json().get("notes") or "")
    assert c.get(f"/v1/farms/{fid}/history-summary", headers=auth()).status_code == 200


def test_plan_saved_and_owner_scoped(tmp_path):
    c = make_client(tmp_path)
    farm = c.post("/v1/farms", headers=auth(), json={"name":"Farm"}).json()
    payload = {"start_date":"2026-12-08", "initial_depletion_mm":45, "taw_mm":100,
      "depletion_fraction_p":0.5, "farm_area_m2":1000, "application_efficiency":0.8,
      "effective_rainfall_fraction":0.7, "days":[{"day":"2026-12-08", "etc_mm":5, "rainfall_mm":0}],
      "assumptions":{"kc_source":"local trial"}}
    r = c.post(f"/v1/farms/{farm['id']}/irrigation-plans", headers=auth(), json=payload)
    assert r.status_code == 201, r.text
    assert r.json()["results"]["days"][0]["irrigate"] is True
    assert c.get(f"/v1/farms/{farm['id']}/irrigation-plans", headers=auth("token-b")).status_code == 404


def test_input_validation_and_ec_basis(tmp_path):
    c = make_client(tmp_path)
    farm = c.post("/v1/farms", headers=auth(), json={"name":"Farm"}).json()
    assert c.post(f"/v1/farms/{farm['id']}/soil-observations", headers=auth(), json={"observed_at":"today", "ec_ds_m":1.1}).status_code == 422
    assert c.post("/v1/farms", headers=auth(), json={"name":"", "latitude":500}).status_code == 422


def test_chat_profile_update_persists_to_farm(tmp_path):
    c = make_client(tmp_path)
    farm = c.post("/v1/farms", headers=auth(), json={"name":"Bam orchard", "crop":"date palm"}).json()
    r = c.post("/v1/chat", headers=auth(), json={
        "farm_id": farm["id"], "message": "update farm profile",
        "context": {"profile_updates": {"cultivar": "Mazafati", "theta_fc": 0.30, "theta_wp": 0.15, "root_depth_m": 1.0, "depletion_fraction_p": 0.4}}
    })
    assert r.status_code == 200, r.text
    saved = c.get(f"/v1/farms/{farm['id']}", headers=auth()).json()
    assert saved["profile"]["theta_fc"] == 0.30
    assert saved["cultivar"] == "Mazafati"


def test_daily_assessment_uses_authenticated_farm_profile(tmp_path):
    requested = {}

    def assessor(profile, day, **kwargs):
        requested["elevation_m"] = kwargs.get("elevation_m")
        return {"date": day.isoformat(), "latitude": profile.latitude,
                "longitude": profile.longitude, "depletion_mm": kwargs.get("depletion_mm")}

    app = create_app(
        database_path=str(tmp_path / "weather.sqlite3"),
        owner_resolver=lambda token: "alice" if token == "token-a" else None,
        weather_assessor=assessor,
    )
    c = TestClient(app)
    farm = c.post("/v1/farms", headers=auth(), json={
        "name": "Bam Mazafati", "latitude": 29.1, "longitude": 58.3,
        "profile": {"kc": 0.9, "kc_source": "farm record", "elevation_m": 1060},
    }).json()
    response = c.post(
        f"/v1/farms/{farm['id']}/daily-assessment",
        headers=auth(),
        json={"day": "2026-12-07", "depletion_mm": 42},
    )
    assert response.status_code == 200, response.text
    assert response.json() == {
        "date": "2026-12-07", "latitude": 29.1,
        "longitude": 58.3, "depletion_mm": 42,
    }
    assert requested["elevation_m"] == 1060
    assert c.post(
        f"/v1/farms/{farm['id']}/daily-assessment",
        headers=auth("token-b"),
        json={"day": "2026-12-07"},
    ).status_code == 401


def test_daily_assessment_returns_gateway_error_when_weather_provider_fails(tmp_path):
    from jarvis.weather.nasa_power import WeatherProviderError

    def assessor(*args, **kwargs):
        raise WeatherProviderError("upstream unavailable")

    app = create_app(
        database_path=str(tmp_path / "weather-error.sqlite3"),
        owner_resolver=lambda token: "alice" if token == "token-a" else None,
        weather_assessor=assessor,
    )
    c = TestClient(app)
    farm = c.post("/v1/farms", headers=auth(), json={
        "name": "Bam orchard", "latitude": 29.1, "longitude": 58.3,
    }).json()
    response = c.post(
        f"/v1/farms/{farm['id']}/daily-assessment",
        headers=auth(),
        json={"day": "2026-12-07"},
    )
    assert response.status_code == 502
    assert "Weather provider unavailable" in response.text


def test_production_entrypoint_wires_weather_assessor():
    from jarvis.main import app as production_app
    from jarvis.weather import assess_farm_day

    assert production_app.state.weather_assessor is assess_farm_day


def test_weather_assessment_can_be_enabled_for_render_factory(tmp_path, monkeypatch):
    from jarvis.weather import assess_farm_day

    monkeypatch.setenv("VARIAJARVIS_ENABLE_WEATHER_ASSESSMENT", "true")
    app = create_app(
        database_path=str(tmp_path / "weather-enabled.sqlite3"),
        owner_resolver=lambda token: "alice" if token == "token-a" else None,
    )
    assert app.state.weather_assessor is assess_farm_day

def test_historical_weather_endpoint_returns_weather_and_et0_without_kc(tmp_path, monkeypatch):
    from datetime import date
    from jarvis.weather.models import DailyWeather
    import jarvis.api.app as api_module

    requested = {}

    def fake_weather(latitude, longitude, day, *, site_elevation_m=None):
        requested.update(latitude=latitude, longitude=longitude, day=day, elevation=site_elevation_m)
        return DailyWeather(
            date=day, latitude=latitude, longitude=longitude,
            tmean_c=25.0, tmax_c=32.0, tmin_c=18.0,
            relative_humidity_mean_pct=35.0, wind_speed_2m_m_s=2.1,
            solar_radiation_mj_m2_day=20.0, precipitation_mm_day=0.0,
            surface_pressure_kpa=90.0, retrieved_at="2026-12-09T00:00:00+00:00",
        )

    monkeypatch.setattr(api_module, "fetch_daily_weather", fake_weather)
    app = create_app(
        database_path=str(tmp_path / "weather-data.sqlite3"),
        owner_resolver=lambda token: {"token-a": "alice", "token-b": "bob"}.get(token),
    )
    c = TestClient(app)
    farm = c.post("/v1/farms", headers=auth(), json={
        "name": "Bam Mazafati", "latitude": 29.106, "longitude": 58.357,
        "profile": {"elevation_m": 1060},
    }).json()

    response = c.post(
        f"/v1/farms/{farm['id']}/weather-observations",
        headers=auth(), json={"day": "2026-12-07"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["weather"]["source"] == "NASA POWER Daily API"
    assert data["et0"]["et0_mm_day"] >= 0
    assert "etc" not in data
    assert requested == {
        "latitude": 29.106, "longitude": 58.357,
        "day": date(2026, 12, 7), "elevation": 1060,
    }
    rejected_override = c.post(
        f"/v1/farms/{farm['id']}/weather-observations",
        headers=auth(), json={"day": "2026-12-07", "elevation_m": 0},
    )
    assert rejected_override.status_code == 422
    assert c.post(
        f"/v1/farms/{farm['id']}/weather-observations",
        headers=auth("token-b"), json={"day": "2026-12-07"},
    ).status_code == 404


def test_historical_weather_endpoint_requires_farm_coordinates(tmp_path):
    c = make_client(tmp_path)
    farm = c.post("/v1/farms", headers=auth(), json={"name": "No coordinates"}).json()
    response = c.post(
        f"/v1/farms/{farm['id']}/weather-observations",
        headers=auth(), json={"day": "2026-12-07"},
    )
    assert response.status_code == 422

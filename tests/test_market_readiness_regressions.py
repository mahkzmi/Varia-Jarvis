from datetime import date

import pytest
from fastapi.testclient import TestClient

from jarvis.agent.models import FarmProfile
from jarvis.agent.validation import ProfileValidationError, apply_profile_updates
from jarvis.api import create_app
from jarvis.weather.et0 import calculate_et0
from jarvis.weather.models import DailyWeather


def test_et0_uses_standard_atmosphere_when_pressure_is_missing():
    weather = DailyWeather(
        date(2026, 6, 15), 29.0, 58.0, 32.0, 40.0, 24.0,
        25.0, 2.0, 22.0, 0.0, None,
    )
    result = calculate_et0(weather, elevation_m=1060)
    assert result.et0_mm_day >= 0
    assert result.psychrometric_constant_kpa_c == pytest.approx(
        0.000665 * (101.3 * (((293 - 0.0065 * 1060) / 293) ** 5.26))
    )


def test_et0_calculates_longwave_radiation_when_clear_sky_radiation_is_near_zero():
    weather = DailyWeather(
        date(2026, 12, 21), 89.0, 0.0, -15.0, -10.0, -20.0,
        70.0, 1.0, 0.0, 0.0, None,
    )
    result = calculate_et0(weather)
    assert result.net_longwave_mj_m2_day >= 0
    assert any("Extraterrestrial radiation near zero" in item for item in result.warnings)


def test_elevation_is_validated_in_agent_profile():
    profile = FarmProfile(farm_id="bam-test")
    apply_profile_updates(profile, {"elevation_m": 1060})
    assert profile.elevation_m == 1060
    with pytest.raises(ProfileValidationError, match="elevation_m"):
        apply_profile_updates(FarmProfile(farm_id="bad"), {"elevation_m": 9500})


def test_patch_farm_preserves_existing_profile_and_merges_partial_updates(tmp_path):
    app = create_app(
        database_path=str(tmp_path / "market-readiness.sqlite3"),
        owner_resolver=lambda token: "owner-1" if token == "valid" else None,
    )
    client = TestClient(app)
    headers = {"Authorization": "Bearer valid"}

    created = client.post(
        "/v1/farms",
        headers=headers,
        json={
            "name": "Bam Mazafati Farm",
            "profile": {"elevation_m": 1060, "theta_fc": 0.30, "theta_wp": 0.15},
        },
    )
    assert created.status_code == 201, created.text
    farm_id = created.json()["id"]

    renamed = client.patch(
        f"/v1/farms/{farm_id}",
        headers=headers,
        json={"name": "Bam Mazafati Orchard"},
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["profile"] == {
        "elevation_m": 1060,
        "theta_fc": 0.30,
        "theta_wp": 0.15,
    }

    merged = client.patch(
        f"/v1/farms/{farm_id}",
        headers=headers,
        json={"profile": {"elevation_m": 1100}},
    )
    assert merged.status_code == 200, merged.text
    assert merged.json()["profile"] == {
        "elevation_m": 1100,
        "theta_fc": 0.30,
        "theta_wp": 0.15,
    }

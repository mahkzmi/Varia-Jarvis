import pytest

from jarvis.crop_engine import calculate_etc, calculate_etc_series
from jarvis.water_balance_engine import (
    SoilWaterState, total_available_water_mm,
    readily_available_water_mm, update_daily_balance,
)
from jarvis.irrigation_scheduler import assess_irrigation
from jarvis.drip_engine import (
    calculate_drip_delivery, runtime_for_gross_volume_hours,
    mm_over_area_to_liters,
)
from jarvis.salinity_engine import screen_salinity


def test_crop_et():
    result = calculate_etc(5.0, 0.8, source="configured test coefficient")
    assert result.etc_mm_day == pytest.approx(4.0)
    assert result.locally_validated is False


def test_crop_series_requires_alignment():
    with pytest.raises(ValueError):
        calculate_etc_series([4, 5], [0.8])


def test_taw_and_raw():
    taw = total_available_water_mm(0.30, 0.15, 0.8)
    assert taw == pytest.approx(120.0)
    assert readily_available_water_mm(taw, 0.5) == pytest.approx(60.0)


def test_daily_balance():
    result = update_daily_balance(
        SoilWaterState(20, 100),
        crop_et_mm=5, effective_rain_mm=2, net_irrigation_mm=3,
    )
    assert result.depletion_after_mm == pytest.approx(20)


def test_balance_caps_at_field_capacity_and_reports_percolation():
    result = update_daily_balance(
        SoilWaterState(10, 100), crop_et_mm=2, net_irrigation_mm=15,
    )
    assert result.depletion_after_mm == 0
    assert result.deep_percolation_mm == pytest.approx(3)


def test_scheduler_threshold():
    decision = assess_irrigation(SoilWaterState(60, 120), 0.5)
    assert decision.irrigate_now
    assert decision.net_refill_mm == pytest.approx(60)


def test_drip_volume_and_runtime():
    delivery = calculate_drip_delivery(
        emitter_count=4, emitter_flow_lph=8, runtime_hours=2,
        application_efficiency=0.9,
    )
    assert delivery.gross_volume_liters == pytest.approx(64)
    assert delivery.net_volume_liters == pytest.approx(57.6)
    assert runtime_for_gross_volume_hours(64, 4, 8) == pytest.approx(2)


def test_area_conversion():
    assert mm_over_area_to_liters(10, 25) == pytest.approx(250)


def test_salinity_requires_soil_measurement():
    result = screen_salinity(2.0)
    assert result.status == "incomplete"
    assert "ECe" in result.note


def test_invalid_inputs_rejected():
    with pytest.raises(ValueError):
        calculate_etc(-1, 0.8)
    with pytest.raises(ValueError):
        total_available_water_mm(0.1, 0.2, 1)
    with pytest.raises(ValueError):
        calculate_drip_delivery(
            emitter_count=0, emitter_flow_lph=2, runtime_hours=1
        )

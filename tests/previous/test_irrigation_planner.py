from datetime import date, timedelta
import pytest

from jarvis.planning import DailyForecastInput, IrrigationPlanError, plan_irrigation


def _days(etc=(5, 5, 5), rain=(0, 0, 0)):
    start = date(2026, 6, 1)
    return [DailyForecastInput(start + timedelta(days=i), e, r, "test_fixture") for i, (e, r) in enumerate(zip(etc, rain))]


def test_plan_triggers_at_raw_and_calculates_drip_runtime():
    plan = plan_irrigation(
        _days(), initial_depletion_mm=50, taw_mm=100,
        depletion_fraction_p=0.5, farm_area_m2=1000,
        application_efficiency=0.8, effective_rainfall_fraction=0.0,
        emitter_count=100, emitter_flow_lph=4,
    )
    assert [x.irrigate for x in plan] == [True, False, False]
    assert plan[0].net_irrigation_mm == pytest.approx(55)
    assert plan[0].gross_irrigation_mm == pytest.approx(68.75)
    assert plan[0].gross_volume_liters == pytest.approx(68750)
    assert plan[0].runtime_hours == pytest.approx(171.875)
    assert plan[0].depletion_end_mm == pytest.approx(0)


def test_effective_rainfall_fraction_is_explicit():
    plan = plan_irrigation(
        _days(etc=(4,), rain=(10,)), initial_depletion_mm=20,
        taw_mm=100, depletion_fraction_p=0.5, farm_area_m2=100,
        application_efficiency=1, effective_rainfall_fraction=0.3,
    )
    assert plan[0].effective_rainfall_mm == pytest.approx(3)
    assert plan[0].depletion_before_irrigation_mm == pytest.approx(21)
    assert not plan[0].irrigate


def test_application_cap_limits_net_depth_and_preserves_residual_depletion():
    plan = plan_irrigation(
        _days(etc=(0,)), initial_depletion_mm=80,
        taw_mm=100, depletion_fraction_p=0.5, farm_area_m2=100,
        application_efficiency=0.8, effective_rainfall_fraction=0,
        max_net_application_mm=30,
    )
    assert plan[0].net_irrigation_mm == 30
    assert plan[0].depletion_end_mm == 50
    assert any("capped" in w for w in plan[0].warnings)


@pytest.mark.parametrize("kwargs", [
    {"depletion_fraction_p": 0},
    {"application_efficiency": 0},
    {"effective_rainfall_fraction": 1.1},
    {"farm_area_m2": 0},
])
def test_invalid_parameters_rejected(kwargs):
    base = dict(initial_depletion_mm=0, taw_mm=100, depletion_fraction_p=0.5,
                farm_area_m2=100, application_efficiency=1,
                effective_rainfall_fraction=0)
    base.update(kwargs)
    with pytest.raises(IrrigationPlanError):
        plan_irrigation(_days((1,)), **base)


def test_dates_must_be_strictly_increasing():
    d = date(2026, 1, 1)
    rows = [DailyForecastInput(d, 1), DailyForecastInput(d, 2)]
    with pytest.raises(IrrigationPlanError):
        plan_irrigation(rows, initial_depletion_mm=0, taw_mm=100,
                        depletion_fraction_p=.5, farm_area_m2=100,
                        application_efficiency=1, effective_rainfall_fraction=0)

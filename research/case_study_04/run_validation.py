#!/usr/bin/env python3
"""Retrospective VariaJarvis hindcast on an independent field dataset."""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import statistics
import urllib.request
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from jarvis.water_balance_engine import (
    SoilWaterState, total_available_water_mm, update_daily_balance,
)
from jarvis.irrigation_scheduler import assess_irrigation

REPO = "https://raw.githubusercontent.com/MaritHendrickx/SWIM2/main/"
CASE, YEAR, DOI = "C58157", "2023", "10.48804/FQAAAM"


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "VariaJarvis-Research/1.0"})
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.read()


def read_rows(content: bytes) -> list[dict[str, str]]:
    return [{(k or "").strip(): (v or "").strip()
             for k, v in row.items()}
            for row in csv.DictReader(io.StringIO(content.decode("utf-8-sig")))]


def num(value: Any) -> float | None:
    raw = "" if value is None else str(value).strip()
    if not raw or raw.upper() in {"#N/A", "NA", "NAN", "NULL"}:
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def serial_date(value: str | float) -> date:
    return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()


def avg(values: list[float | None]) -> float | None:
    valid = [v for v in values if v is not None]
    return statistics.fmean(valid) if valid else None


def sensor_eq(mv: float) -> float:
    return 4.824e-10 * mv**3 - 2.278e-6 * mv**2 + 3.898e-3 * mv - 2.154


def sensor_daily(zip_bytes: bytes, planting: date) -> dict[date, float]:
    member = "2023/sensordata/dataViaAPI_C58157.csv"
    last: dict[date, dict[str, tuple[datetime, float]]] = defaultdict(dict)
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        with archive.open(member) as stream:
            reader = csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"))
            for row in reader:
                raw = (row.get("Datetime") or "").strip()
                if not raw:
                    continue
                stamp = datetime.strptime(raw, "%Y-%m-%d %H:%M:%S.%f")
                if stamp.date() < planting:
                    continue
                for key in ("Adc0 (mV)", "Adc1 (mV)", "Adc2 (mV)"):
                    mv = num(row.get(key))
                    if mv is None:
                        continue
                    raw_vwc = sensor_eq(mv)
                    if 0.01 < raw_vwc < 1.0:
                        # Pooled TEROS calibration from Hendrickx et al. (2025), as used by SWIM2.
                        vwc = -0.006 + 1.260 * raw_vwc
                        old = last[stamp.date()].get(key)
                        if old is None or stamp > old[0]:
                            last[stamp.date()][key] = (stamp, vwc)
    return {
        day: statistics.fmean(v for _, v in channels.values())
        for day, channels in last.items() if len(channels) >= 2
    }


def daily_series(rows: list[dict[str, str]], column: str) -> tuple[dict[date, float | None], int]:
    values, missing = {}, 0
    for row in rows:
        if row.get("year") != YEAR:
            continue
        day = serial_date(row["Date"])
        value = num(row.get(column))
        values[day] = value
        missing += value is None
    return values, missing


def kc_for(day_index: int, crop: dict[str, str]) -> float:
    ki = num(crop.get("Kc ini")) or 0.15
    km = num(crop.get("Kcmid2")) or 0.85
    ke = num(crop.get("Kc end")) or km
    li = int(num(crop.get("Lini")) or 0)
    ld = int(num(crop.get("Ldev")) or 0)
    lm = sum(int(num(crop.get(k)) or 0) for k in ("Lmid1", "Lmid2", "Lmid3"))
    le = int(num(crop.get("Lend")) or 0)
    if day_index <= li or ld <= 0:
        return ki
    if day_index <= li + ld:
        return ki + (km - ki) * (day_index - li) / ld
    if day_index <= li + ld + lm:
        return km
    return km + (ke - km) * min(1.0, (day_index - li - ld - lm) / max(1, le))


def zr_for(day_index: int, crop: dict[str, str]) -> float:
    zmin = max(0.30, (num(crop.get("Zr(ini)")) or 30.0) / 100)
    zmax = (num(crop.get("Zr(max)")) or 40.0) / 100
    li = int(num(crop.get("Lini")) or 0)
    ld = int(num(crop.get("Ldev")) or 0)
    lm = sum(int(num(crop.get(k)) or 0) for k in ("Lmid1", "Lmid2", "Lmid3"))
    growth = ld + math.floor(lm / 2)
    if day_index <= li or growth <= 0:
        return zmin
    if day_index >= li + growth:
        return zmax
    return zmin + (zmax - zmin) * (day_index - li) / growth


def effective_rain(rain: float, cn: float = 75.0) -> tuple[float, float]:
    retention = 25400.0 / cn - 254.0
    abstraction = 0.2 * retention
    runoff = ((rain - abstraction) ** 2 / (rain + 0.8 * retention)
              if rain > abstraction else 0.0)
    return max(0.0, rain - runoff), runoff


def score(obs: list[float], pred: list[float]) -> dict[str, Any]:
    errors = [p - o for o, p in zip(obs, pred)]
    mean_obs = statistics.fmean(obs)
    ss_tot = sum((o - mean_obs) ** 2 for o in obs)
    return {
        "n": len(obs),
        "mae_m3_m3": statistics.fmean(abs(e) for e in errors),
        "rmse_m3_m3": math.sqrt(statistics.fmean(e * e for e in errors)),
        "bias_m3_m3": statistics.fmean(errors),
        "r2": 1 - sum(e * e for e in errors) / ss_tot if ss_tot else None,
    }


def confusion(actual: list[bool], predicted: list[bool]) -> dict[str, Any]:
    tp = sum(a and p for a, p in zip(actual, predicted))
    tn = sum(not a and not p for a, p in zip(actual, predicted))
    fp = sum(not a and p for a, p in zip(actual, predicted))
    fn = sum(a and not p for a, p in zip(actual, predicted))
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else None
    return {"n": len(actual), "tp": tp, "tn": tn, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1,
            "accuracy": (tp + tn) / len(actual) if actual else None}


def run(output: Path) -> dict[str, Any]:
    zip_bytes = fetch(REPO + "2023.zip")
    names = ("ETo_212223.csv", "Irrigatie_212223.csv",
             "Neerslag_212223.csv", "soildata_212223.csv", "crop_FAO.csv")
    tables = {name: read_rows(fetch(REPO + name)) for name in names}
    soil_rows = [r for r in tables["soildata_212223.csv"]
                 if r.get("year") == YEAR and r.get("case") == CASE]
    if len(soil_rows) != 1:
        raise RuntimeError(f"Expected one soil profile; found {len(soil_rows)}")
    soil = soil_rows[0]
    crop_name = soil["Teelt1"]
    crop_rows = [r for r in tables["crop_FAO.csv"] if r.get("crop") == crop_name]
    if len(crop_rows) != 1:
        raise RuntimeError(f"Expected one crop parameter row for {crop_name}")
    crop = crop_rows[0]

    fc = avg([num(soil.get(k)) for k in ("pF2_1", "pF2_2", "pF2_3")])
    wp = avg([num(soil.get(k)) for k in ("pF4.2_1", "pF4.2_2", "pF4.2_3")])
    if fc is None or wp is None or not 0 <= wp < fc <= 1:
        raise RuntimeError(f"Invalid measured soil retention values FC={fc}, WP={wp}")
    p = num(crop.get("pFAO")) or 0.3
    efficiency = 0.85
    planting = serial_date(soil["Planting1"])

    eto, eto_missing = daily_series(tables["ETo_212223.csv"], CASE)
    rain, rain_missing = daily_series(tables["Neerslag_212223.csv"], CASE)
    irrigation, irrigation_missing = daily_series(tables["Irrigatie_212223.csv"], CASE)
    sensors = sensor_daily(zip_bytes, planting)
    if not sensors:
        raise RuntimeError("No valid post-planting sensor observations")
    first = min(sensors)
    last = min(max(d for d, v in eto.items() if v is not None),
               max(sensors))
    if last <= first:
        raise RuntimeError("No overlapping weather and sensor period")

    z0 = zr_for((first - planting).days, crop)
    taw0 = total_available_water_mm(fc, wp, z0)
    dr = min(taw0, max(0.0, (fc - sensors[first]) * 1000 * z0))
    state = SoilWaterState(dr, taw0)
    previous_observed = sensors[first]
    warmup = 7
    rows, actual_actions, recommended_actions = [], [], []
    total_rain = total_runoff = total_irrigation = 0.0
    skipped_weather = clipped_eto = 0

    day = first + timedelta(days=1)
    while day <= last:
        if day not in eto or eto[day] is None or day not in rain:
            skipped_weather += 1
            day += timedelta(days=1)
            continue
        index = (day - planting).days
        z = zr_for(index, crop)
        taw = total_available_water_mm(fc, wp, z)
        state = SoilWaterState(min(state.depletion_mm, taw), taw)
        raw_eto = float(eto[day])
        if raw_eto < 0:
            clipped_eto += 1
        et0 = max(0.0, raw_eto)
        kc = kc_for(index, crop)
        etc = et0 * kc
        rainfall = max(0.0, float(rain[day] or 0.0))
        rain_eff, runoff = effective_rain(rainfall)
        irrigation_record = irrigation.get(day)
        irrigation_gross = max(0.0, float(irrigation_record or 0.0))
        total_rain += rainfall
        total_runoff += runoff
        total_irrigation += irrigation_gross

        pre = update_daily_balance(
            state, crop_et_mm=etc, effective_rain_mm=rain_eff,
        )
        decision = assess_irrigation(pre.state, p)
        if irrigation_record is not None:
            actual_actions.append(irrigation_gross > 0)
            recommended_actions.append(decision.irrigate_now)

        # Hindcast uses the recorded irrigation, not the model recommendation.
        post = update_daily_balance(
            pre.state, crop_et_mm=0, net_irrigation_mm=irrigation_gross * efficiency,
        )
        state = post.state
        predicted = fc - state.depletion_mm / (1000 * z)
        observed = sensors.get(day)
        if observed is not None and (day - first).days > warmup:
            rows.append({
                "date": day.isoformat(),
                "observed_vwc": observed,
                "jarvis_vwc": predicted,
                "persistence_vwc": previous_observed,
                "et0_mm": et0, "kc": kc, "etc_mm": etc,
                "rain_mm": rainfall, "effective_rain_mm": rain_eff,
                "recorded_irrigation_mm": irrigation_gross,
                "depletion_before_irrigation_mm": pre.state.depletion_mm,
                "raw_mm": decision.raw_mm,
                "recommend_irrigation": decision.irrigate_now,
            })
        if observed is not None:
            previous_observed = observed
        day += timedelta(days=1)

    if len(rows) < 10:
        raise RuntimeError(f"Only {len(rows)} held-out sensor days; insufficient for evaluation")
    obs = [r["observed_vwc"] for r in rows]
    model = [r["jarvis_vwc"] for r in rows]
    baseline = [r["persistence_vwc"] for r in rows]
    model_score, baseline_score = score(obs, model), score(obs, baseline)
    improvement = ((baseline_score["mae_m3_m3"] - model_score["mae_m3_m3"])
                   / baseline_score["mae_m3_m3"] * 100
                   if baseline_score["mae_m3_m3"] else None)

    results = {
        "study": "VariaJarvis Case Study 04 — independent field-data hindcast",
        "dataset": {
            "title": "Soil moisture measurements and field data from agricultural fields in Flanders (2021–2023)",
            "doi": DOI, "license": "CC BY 4.0", "case": CASE, "year": YEAR,
            "crop": crop_name, "location": "Herent, Flanders, Belgium",
            "irrigation_method": soil.get("Irrigatiemethode"),
            "source_repository": "https://github.com/MaritHendrickx/SWIM2",
        },
        "method": {
            "model": "VariaJarvis existing ETc + root-zone bucket + RAW scheduler",
            "soil_fc_m3_m3": fc, "soil_wp_m3_m3": wp,
            "root_depth_initial_m": zr_for(0, crop),
            "root_depth_max_m": (num(crop.get("Zr(max)")) or 40) / 100,
            "p_fao": p, "irrigation_efficiency": efficiency,
            "rainfall_runoff": "SCS curve number 75",
            "initialization": first.isoformat(),
            "warmup_days_excluded": warmup,
            "sensor_aggregation": "mean of final valid daily reading from each probe; at least two probes; pooled calibration theta=-0.006+1.260*raw_theta",
            "parameter_fitting": "none; published field and FAO parameters used as supplied",
            "hindcast": "recorded ETo, rainfall and irrigation used; no future information used to initialize state",
        },
        "coverage": {
            "first_sensor_day": first.isoformat(),
            "last_sensor_day": max(sensors).isoformat(),
            "last_evaluation_day": rows[-1]["date"],
            "valid_sensor_days": len(sensors),
            "held_out_sensor_days": len(rows),
            "source_missing_eto_rows": eto_missing,
            "source_missing_rain_rows": rain_missing,
            "source_missing_irrigation_rows": irrigation_missing,
            "days_skipped_for_weather": skipped_weather,
            "negative_eto_clipped": clipped_eto,
        },
        "water_inputs": {
            "rainfall_total_mm": total_rain,
            "estimated_runoff_total_mm": total_runoff,
            "recorded_gross_irrigation_total_mm": total_irrigation,
        },
        "soil_moisture_prediction": {
            "variajarvis": model_score,
            "persistence_baseline": baseline_score,
            "mae_improvement_vs_persistence_percent": improvement,
        },
        "irrigation_decision_agreement": {
            **confusion(actual_actions, recommended_actions),
            "interpretation": "Agreement with recorded farm operations on dates with explicit irrigation values; not a ground-truth label of agronomic need.",
        },
        "daily_predictions": rows,
        "limitations": [
            "Single field, crop and year; no cross-field or cross-year generalization claim.",
            "Sensors at approximately 15 cm are compared with a root-zone bucket mean; depth mismatch limits absolute interpretation.",
            "This is a retrospective hindcast with observed forcings, not a prospective forecast test.",
            "Blank rainfall and irrigation entries are treated as zero, consistent with the published SWIM2 implementation; missingness can bias results.",
            "Simplified bucket does not represent layered flow, capillary rise, drip wetting geometry or full dual-Kc evaporation.",
            "Agreement with historical farmer actions is operational concordance, not proof those actions were optimal.",
            "This does not validate Mazafati date palm coefficients for Bam.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="research/case_study_04/results.json")
    args = parser.parse_args()
    result = run(Path(args.output))
    print(json.dumps({
        "study": result["study"],
        "dataset": result["dataset"],
        "coverage": result["coverage"],
        "soil_moisture_prediction": result["soil_moisture_prediction"],
        "irrigation_decision_agreement": result["irrigation_decision_agreement"],
        "output": args.output,
    }, indent=2))


if __name__ == "__main__":
    main()

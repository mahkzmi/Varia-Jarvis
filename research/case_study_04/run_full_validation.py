#!/usr/bin/env python3
"""Multi-crop external hindcast for VariaJarvis using the KU Leuven field dataset.

This evaluates the existing ETc + root-zone bucket + RAW decision components.
It is a retrospective one-day-ahead test: the previous day's measured soil
moisture initializes each prediction; recorded weather and irrigation are
used as forcings. It is not a prospective trial or a date-palm validation.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from itertools import product
import math
import statistics
import shutil
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from jarvis.water_balance_engine import SoilWaterState, total_available_water_mm, update_daily_balance
from jarvis.irrigation_scheduler import assess_irrigation

MIRROR = "https://raw.githubusercontent.com/hrishikesh-web/smart_irrigation_system/main/"
SWIM2 = "https://raw.githubusercontent.com/MaritHendrickx/SWIM2/main/"
DOI = "10.48804/FQAAAM"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
EXCEL_EPOCH = datetime(1899, 12, 30)


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "VariaJarvis-Research/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def read_csv(data: bytes) -> list[dict[str, str]]:
    return [{(k or "").strip(): (v or "").strip()
             for k, v in row.items()}
            for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig")))]


def read_xlsx_rows(data: bytes) -> list[dict[str, Any]]:
    """Read the first worksheet using the standard-library XLSX/OOXML reader."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = [
                "".join(node.text or "" for node in item.findall(".//m:t", NS))
                for item in root.findall("m:si", NS)
            ]
        rows: list[dict[str, Any]] = []
        with archive.open("xl/worksheets/sheet1.xml") as stream:
            headers: list[str] | None = None
            for _, element in ET.iterparse(stream, events=("end",)):
                if element.tag != f"{{{NS['m']}}}row":
                    continue
                values: dict[int, Any] = {}
                for cell in element.findall("m:c", NS):
                    ref = cell.attrib.get("r", "")
                    letters = "".join(ch for ch in ref if ch.isalpha())
                    col = 0
                    for ch in letters:
                        col = col * 26 + ord(ch.upper()) - 64
                    col -= 1
                    kind = cell.attrib.get("t")
                    value_node = cell.find("m:v", NS)
                    if kind == "inlineStr":
                        value = "".join(node.text or "" for node in cell.findall(".//m:t", NS))
                    elif value_node is None or value_node.text is None:
                        value = None
                    elif kind == "s":
                        value = shared[int(value_node.text)]
                    else:
                        value = value_node.text
                    values[col] = value
                if values:
                    width = max(values) + 1
                    row_values = [values.get(i) for i in range(width)]
                    if headers is None:
                        headers = [str(x or "").strip() for x in row_values]
                    else:
                        rows.append({
                            headers[i]: row_values[i]
                            for i in range(min(len(headers), len(row_values)))
                            if headers[i]
                        })
                element.clear()
        return rows


def number(value: Any) -> float | None:
    raw = "" if value is None else str(value).strip()
    if not raw or raw.upper() in {"#N/A", "NA", "NAN", "NULL"}:
        return None
    try:
        result = float(raw)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def excel_datetime(value: Any) -> datetime:
    return EXCEL_EPOCH + timedelta(days=float(value))


def excel_date(value: Any) -> date:
    return excel_datetime(value).date()


def mean_valid(values: list[Any]) -> float | None:
    valid = [v for item in values if (v := number(item)) is not None]
    return statistics.fmean(valid) if valid else None


def metrics(observed: list[float], predicted: list[float]) -> dict[str, Any]:
    if not observed:
        return {"n": 0, "mae": None, "rmse": None, "bias": None, "r2": None}
    errors = [p - o for o, p in zip(observed, predicted)]
    mean_obs = statistics.fmean(observed)
    ss_tot = sum((o - mean_obs) ** 2 for o in observed)
    ss_res = sum(e * e for e in errors)
    return {
        "n": len(observed),
        "mae_m3_m3": statistics.fmean(abs(e) for e in errors),
        "rmse_m3_m3": math.sqrt(statistics.fmean(e * e for e in errors)),
        "bias_m3_m3": statistics.fmean(errors),
        "r2": 1.0 - ss_res / ss_tot if ss_tot > 0 else None,
    }


def action_metrics(actual: list[bool], predicted: list[bool]) -> dict[str, Any]:
    tp = sum(a and p for a, p in zip(actual, predicted))
    tn = sum(not a and not p for a, p in zip(actual, predicted))
    fp = sum(not a and p for a, p in zip(actual, predicted))
    fn = sum(a and not p for a, p in zip(actual, predicted))
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and precision + recall else None)
    return {
        "n_explicit_irrigation_records": len(actual),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "precision": precision, "recall": recall, "f1": f1,
    }


def crop_kc(day_index: int, crop: dict[str, str]) -> float:
    k_ini = number(crop.get("Kc ini")) or 0.15
    k_mid = number(crop.get("Kcmid2")) or 0.85
    k_end = number(crop.get("Kc end")) or k_mid
    l_ini = int(number(crop.get("Lini")) or 0)
    l_dev = int(number(crop.get("Ldev")) or 0)
    l_mid = sum(int(number(crop.get(k)) or 0) for k in ("Lmid1", "Lmid2", "Lmid3"))
    l_end = int(number(crop.get("Lend")) or 0)
    if day_index <= l_ini or l_dev <= 0:
        return k_ini
    if day_index <= l_ini + l_dev:
        return k_ini + (k_mid - k_ini) * (day_index - l_ini) / l_dev
    if day_index <= l_ini + l_dev + l_mid:
        return k_mid
    fraction = min(1.0, (day_index - l_ini - l_dev - l_mid) / max(1, l_end))
    return k_mid + (k_end - k_mid) * fraction


def crop_root_depth(day_index: int, crop: dict[str, str]) -> float:
    z_ini = (number(crop.get("Zr(ini)")) or 30.0) / 100.0
    z_mid = (number(crop.get("Zr(mid)")) or 40.0) / 100.0
    z_max = (number(crop.get("Zr(max)")) or z_mid * 100.0) / 100.0
    l_ini = int(number(crop.get("Lini")) or 0)
    l_dev = int(number(crop.get("Ldev")) or 0)
    l_mid = sum(int(number(crop.get(k)) or 0) for k in ("Lmid1", "Lmid2", "Lmid3"))
    growth = l_dev + math.floor(l_mid / 2)
    if day_index <= l_ini or growth <= 0:
        return z_ini
    if day_index >= l_ini + growth:
        return z_max
    fraction = (day_index - l_ini) / growth
    return z_ini + (z_max - z_ini) * fraction


def effective_rainfall_scs(rain_mm: float, curve_number: float = 75.0) -> tuple[float, float]:
    rain = max(0.0, rain_mm)
    retention = 25400.0 / curve_number - 254.0
    abstraction = 0.2 * retention
    runoff = ((rain - abstraction) ** 2 / (rain + 0.8 * retention)
              if rain > abstraction else 0.0)
    return max(0.0, rain - runoff), runoff


def sensor_daily(data: bytes) -> dict[str, dict[date, float]]:
    """Daily end-of-day sensor means using the published pooled calibration."""
    last: dict[tuple[str, date], dict[str, tuple[datetime, float]]] = defaultdict(dict)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
        shared = [
            "".join(node.text or "" for node in item.findall(".//m:t", NS))
            for item in shared_root.findall("m:si", NS)
        ]
        with archive.open("xl/worksheets/sheet1.xml") as stream:
            headers: list[str] | None = None
            for _, element in ET.iterparse(stream, events=("end",)):
                if element.tag != f"{{{NS['m']}}}row":
                    continue
                values: dict[int, Any] = {}
                for cell in element.findall("m:c", NS):
                    ref = cell.attrib.get("r", "")
                    letters = "".join(ch for ch in ref if ch.isalpha())
                    col = 0
                    for ch in letters:
                        col = col * 26 + ord(ch.upper()) - 64
                    col -= 1
                    kind = cell.attrib.get("t")
                    v = cell.find("m:v", NS)
                    if v is None or v.text is None:
                        value = None
                    elif kind == "s":
                        value = shared[int(v.text)]
                    else:
                        value = v.text
                    values[col] = value
                if values:
                    row = [values.get(i) for i in range(max(values) + 1)]
                    if headers is None:
                        headers = [str(x or "").strip() for x in row]
                    else:
                        record = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}
                        if record.get("Datetime") is None:
                            element.clear()
                            continue
                        stamp = excel_datetime(record.get("Datetime"))
                        sensor = str(record.get("Sensor") or "")
                        if not sensor:
                            element.clear()
                            continue
                        for channel in ("vwc0 (m3/m3)", "vwc1 (m3/m3)", "vwc2 (m3/m3)"):
                            raw = number(record.get(channel))
                            if raw is None or not 0.01 < raw < 1.0:
                                continue
                            calibrated = -0.006 + 1.260 * raw
                            old = last[(sensor, stamp.date())].get(channel)
                            if old is None or stamp > old[0]:
                                last[(sensor, stamp.date())][channel] = (stamp, calibrated)
                element.clear()

    result: dict[str, dict[date, float]] = defaultdict(dict)
    for (sensor, day), channels in last.items():
        if channels:
            result[sensor][day] = statistics.fmean(value for _, value in channels.values())
    return result


def build_series(rows: list[dict[str, str]]) -> dict[str, dict[tuple[int, date], float | None]]:
    series: dict[str, dict[tuple[int, date], float | None]] = defaultdict(dict)
    for row in rows:
        try:
            year = int(row["year"])
            day = excel_date(row["Date"])
        except (KeyError, ValueError, TypeError):
            continue
        for key, raw in row.items():
            if key in {"year", "Date"}:
                continue
            series[key][(year, day)] = number(raw)
    return series


def irrigation_efficiency(method: str) -> float:
    method = (method or "").lower()
    if "druppel" in method:
        return 0.85
    if "haspel" in method:
        return 0.75
    return 0.80


def evaluate_cycle(
    summary: dict[str, Any],
    sensor_values: dict[date, float],
    eto: dict[tuple[int, date], float | None],
    rain: dict[tuple[int, date], float | None],
    irrigation: dict[tuple[int, date], float | None],
    crop: dict[str, str],
    end_date: date,
) -> dict[str, Any] | None:
    year = int(summary["year"])
    sensor_id = str(summary["sensor"])
    planting = excel_date(summary["planting_date"])
    fc = mean_valid([summary.get(k) for k in ("pF2_1", "pF2_2", "pF2_3")])
    wp = mean_valid([summary.get(k) for k in ("pF4.2_1", "pF4.2_2", "pF4.2_3")])
    if fc is None or wp is None or not 0 <= wp < fc <= 1:
        return None
    p = number(crop.get("pFAO")) or 0.3
    efficiency = irrigation_efficiency(str(summary.get("irr_method") or ""))
    dates = sorted(d for d in sensor_values if d.year == year and planting <= d <= end_date)
    if len(dates) < 12:
        return None

    actual_actions: list[bool] = []
    predicted_actions: list[bool] = []
    observed: list[float] = []
    predicted: list[float] = []
    persistence: list[float] = []
    total_pairs = skipped_weather = 0
    rain_total = irrigation_total = 0.0

    for previous_day, current_day in zip(dates, dates[1:]):
        if (current_day - previous_day).days != 1:
            continue
        key = (year, current_day)
        if key not in eto or eto[key] is None or key not in rain:
            skipped_weather += 1
            continue
        total_pairs += 1
        day_index = (current_day - planting).days
        z = crop_root_depth(day_index, crop)
        taw = total_available_water_mm(fc, wp, z)
        theta_previous = sensor_values[previous_day]
        depletion = min(taw, max(0.0, (fc - theta_previous) * 1000.0 * z))
        state = SoilWaterState(depletion, taw)

        et0 = max(0.0, float(eto[key] or 0.0))
        kc = crop_kc(day_index, crop)
        etc = et0 * kc
        rainfall = max(0.0, float(rain[key] or 0.0))
        rain_effective, _ = effective_rainfall_scs(rainfall)
        irrigation_record = irrigation.get(key)
        gross_irrigation = max(0.0, float(irrigation_record or 0.0))
        rain_total += rainfall
        irrigation_total += gross_irrigation

        pre_irrigation = update_daily_balance(
            state, crop_et_mm=etc, effective_rain_mm=rain_effective,
        )
        decision = assess_irrigation(pre_irrigation.state, p)
        if irrigation_record is not None:
            actual_actions.append(gross_irrigation > 0)
            predicted_actions.append(decision.irrigate_now)

        post_irrigation = update_daily_balance(
            pre_irrigation.state,
            crop_et_mm=0.0,
            net_irrigation_mm=gross_irrigation * efficiency,
        )
        theta_predicted = fc - post_irrigation.state.depletion_mm / (1000.0 * z)
        theta_observed = sensor_values[current_day]
        observed.append(theta_observed)
        predicted.append(theta_predicted)
        persistence.append(theta_previous)

    if len(observed) < 10:
        return None
    model_metrics = metrics(observed, predicted)
    baseline_metrics = metrics(observed, persistence)
    baseline_mae = baseline_metrics["mae_m3_m3"]
    improvement = (
        (baseline_mae - model_metrics["mae_m3_m3"]) / baseline_mae * 100
        if baseline_mae else None
    )
    return {
        "year": year,
        "sensor": sensor_id,
        "crop": summary.get("crop"),
        "location": summary.get("location"),
        "irrigation_method": summary.get("irr_method"),
        "soil_type": summary.get("soil_type"),
        "planting_date": planting.isoformat(),
        "end_date": dates[-1].isoformat(),
        "sensor_days": len(dates),
        "evaluated_one_day_pairs": len(observed),
        "weather_pairs_skipped": skipped_weather,
        "soil_fc_m3_m3": fc,
        "soil_wp_m3_m3": wp,
        "crop_p_fao": p,
        "irrigation_efficiency_assumption": efficiency,
        "rainfall_total_mm": rain_total,
        "recorded_gross_irrigation_total_mm": irrigation_total,
        "variajarvis": model_metrics,
        "persistence_baseline": baseline_metrics,
        "mae_improvement_vs_persistence_percent": improvement,
        "irrigation_action_agreement": action_metrics(actual_actions, predicted_actions),
    }


def simulate_two_layer_interval(interval: dict[str, Any], params: dict[str, float]) -> tuple[float, float]:
    """Two 30 cm buckets; ETc split into surface evaporation and depth-distributed uptake."""
    fc = interval["fc"]
    wp = interval["wp"]
    theta_top = interval["initial_theta_0_30"]
    theta_lower = interval["initial_theta_30_60"]
    layer_mm = 300.0
    for day in interval["daily_inputs"]:
        etc = max(0.0, day["eto"] * day["kc"])
        evaporation = etc * params["evap_fraction"]
        transpiration = max(0.0, etc - evaporation)
        root_depth = day["root_depth"]
        if root_depth <= 0.30:
            top_fraction = 1.0
        elif root_depth < 0.60:
            top_fraction = 1.0 - (1.0 - params["root_top_fraction"]) * ((root_depth - 0.30) / 0.30)
        else:
            top_fraction = params["root_top_fraction"]
        top_uptake = transpiration * top_fraction
        lower_uptake = transpiration - top_uptake

        rain_effective, _ = effective_rainfall_scs(day["rain"], params["curve_number"])
        irrigation_net = day["irrigation"] * min(1.0, day["efficiency"] * params["efficiency_scale"])

        top_storage = theta_top * layer_mm + rain_effective + irrigation_net - evaporation - top_uptake
        top_capacity = fc * layer_mm
        top_minimum = wp * layer_mm
        drainage = max(0.0, top_storage - top_capacity)
        top_storage = min(top_capacity, max(top_minimum, top_storage))

        lower_storage = theta_lower * layer_mm + drainage - lower_uptake
        lower_capacity = fc * layer_mm
        lower_minimum = wp * layer_mm
        lower_storage = min(lower_capacity, max(lower_minimum, lower_storage))

        theta_top = top_storage / layer_mm
        theta_lower = lower_storage / layer_mm
    return theta_top, theta_lower


def gravimetric_two_layer_validation(
    sample_rows: list[dict[str, str]],
    summary_rows: list[dict[str, Any]],
    eto_series: dict[str, dict[tuple[int, date], float | None]],
    rain_series: dict[str, dict[tuple[int, date], float | None]],
    irrigation_series: dict[str, dict[tuple[int, date], float | None]],
    crop_lookup: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Sample-to-sample holdout using measured 0–30 and 30–60 cm gravimetric samples."""
    metadata: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    for row in summary_rows:
        try:
            metadata[(int(row["year"]), str(row["sensor"]))].append(row)
        except (KeyError, ValueError, TypeError):
            continue
    for rows in metadata.values():
        rows.sort(key=lambda row: excel_date(row["planting_date"]))

    grouped_samples: dict[tuple[int, str, date], dict[str, list[float]]] = defaultdict(lambda: {"top": [], "lower": []})
    for row in sample_rows:
        try:
            key = (int(row["year"]), str(row["sensor"]), excel_date(row["Date"]))
        except (KeyError, ValueError, TypeError):
            continue
        top = number(row.get("0_30(grav%)"))
        lower = number(row.get("30_60(grav%)"))
        if top is not None:
            grouped_samples[key]["top"].append(top)
        if lower is not None:
            grouped_samples[key]["lower"].append(lower)

    sample_series: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    for (year, sensor, day), values in grouped_samples.items():
        meta_rows = metadata.get((year, sensor), [])
        if not meta_rows:
            continue
        bd = number(meta_rows[0].get("bd_mean"))
        if bd is None or bd <= 0:
            continue
        top_g = statistics.fmean(values["top"]) if values["top"] else None
        lower_g = statistics.fmean(values["lower"]) if values["lower"] else None
        if top_g is None or lower_g is None:
            continue
        # Gravimetric % (g/g) × bulk density (g/cm³) -> volumetric m³/m³.
        theta_top = top_g / 100.0 * bd
        theta_lower = lower_g / 100.0 * bd
        if not (0.0 < theta_top < 1.0 and 0.0 < theta_lower < 1.0):
            continue
        sample_series[(year, sensor)].append({
            "date": day,
            "theta_0_30": theta_top,
            "theta_30_60": theta_lower,
            "replicates_top": len(values["top"]),
            "replicates_lower": len(values["lower"]),
            "bulk_density_g_cm3": bd,
        })

    intervals_by_case: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    skipped_intervals = 0
    for (year, sensor), samples in sample_series.items():
        samples.sort(key=lambda item: item["date"])
        cycles = metadata.get((year, sensor), [])
        if not cycles:
            continue
        for previous, current in zip(samples, samples[1:]):
            if current["date"] <= previous["date"]:
                continue
            first_meta = cycles[0]
            fc = mean_valid([first_meta.get(k) for k in ("pF2_1", "pF2_2", "pF2_3")])
            wp = mean_valid([first_meta.get(k) for k in ("pF4.2_1", "pF4.2_2", "pF4.2_3")])
            if fc is None or wp is None or not 0 <= wp < fc <= 1:
                skipped_intervals += 1
                continue
            daily_inputs = []
            day = previous["date"] + timedelta(days=1)
            while day <= current["date"]:
                key = (year, day)
                eto = eto_series.get(sensor, {}).get(key)
                if eto is None:
                    skipped_intervals += 1
                    daily_inputs = []
                    break
                active = [row for row in cycles if excel_date(row["planting_date"]) <= day]
                crop_meta = active[-1] if active else cycles[0]
                crop = crop_lookup.get(str(crop_meta.get("crop") or "").strip())
                if crop is None:
                    daily_inputs = []
                    skipped_intervals += 1
                    break
                planting = excel_date(crop_meta["planting_date"])
                day_index = max(0, (day - planting).days)
                daily_inputs.append({
                    "date": day.isoformat(),
                    "eto": max(0.0, float(eto)),
                    "kc": crop_kc(day_index, crop),
                    "root_depth": crop_root_depth(day_index, crop),
                    "rain": max(0.0, float(rain_series.get(sensor, {}).get(key) or 0.0)),
                    "irrigation": max(0.0, float(irrigation_series.get(sensor, {}).get(key) or 0.0)),
                    "efficiency": irrigation_efficiency(str(crop_meta.get("irr_method") or "")),
                })
                day += timedelta(days=1)
            if not daily_inputs:
                continue
            intervals_by_case[(year, sensor)].append({
                "year": year,
                "sensor": sensor,
                "crop": current["date"].isoformat(),
                "start_date": previous["date"].isoformat(),
                "end_date": current["date"].isoformat(),
                "n_days": len(daily_inputs),
                "initial_theta_0_30": previous["theta_0_30"],
                "initial_theta_30_60": previous["theta_30_60"],
                "observed_theta_0_30": current["theta_0_30"],
                "observed_theta_30_60": current["theta_30_60"],
                "fc": fc,
                "wp": wp,
                "daily_inputs": daily_inputs,
            })

    train_intervals: list[dict[str, Any]] = []
    test_intervals: list[dict[str, Any]] = []
    for case_key, intervals in intervals_by_case.items():
        intervals.sort(key=lambda item: item["end_date"])
        if len(intervals) < 2:
            skipped_intervals += len(intervals)
            continue
        train_count = max(1, int(len(intervals) * 0.4))
        train_count = min(train_count, len(intervals) - 1)
        train_intervals.extend(intervals[:train_count])
        test_intervals.extend(intervals[train_count:])

    if not train_intervals or not test_intervals:
        return {
            "status": "insufficient_gravimetric_holdout_data",
            "train_intervals": len(train_intervals),
            "test_intervals": len(test_intervals),
            "skipped_intervals": skipped_intervals,
        }

    default_params = {
        "evap_fraction": 0.20,
        "root_top_fraction": 0.60,
        "curve_number": 75.0,
        "efficiency_scale": 1.0,
    }
    grid = product(
        (0.10, 0.20, 0.30, 0.40),
        (0.40, 0.60, 0.80),
        (60.0, 75.0, 90.0),
        (0.80, 1.00, 1.20),
    )
    best_params = None
    best_train_mae = float("inf")
    for evap_fraction, root_top_fraction, curve_number, efficiency_scale in grid:
        params = {
            "evap_fraction": evap_fraction,
            "root_top_fraction": root_top_fraction,
            "curve_number": curve_number,
            "efficiency_scale": efficiency_scale,
        }
        errors = []
        for interval in train_intervals:
            pred_top, pred_lower = simulate_two_layer_interval(interval, params)
            errors.extend((
                abs(pred_top - interval["observed_theta_0_30"]),
                abs(pred_lower - interval["observed_theta_30_60"]),
            ))
        train_mae = statistics.fmean(errors)
        if train_mae < best_train_mae:
            best_train_mae = train_mae
            best_params = params

    def score(intervals: list[dict[str, Any]], params: dict[str, float]) -> dict[str, Any]:
        observed_all, predicted_all, persistence_all = [], [], []
        observed_top, predicted_top, persistence_top = [], [], []
        observed_lower, predicted_lower, persistence_lower = [], [], []
        per_case: dict[tuple[int, str], dict[str, list[float]]] = defaultdict(
            lambda: {"obs": [], "pred": [], "base": []}
        )
        for interval in intervals:
            pred_top, pred_lower = simulate_two_layer_interval(interval, params)
            obs = (interval["observed_theta_0_30"], interval["observed_theta_30_60"])
            pred = (pred_top, pred_lower)
            base = (interval["initial_theta_0_30"], interval["initial_theta_30_60"])
            observed_all.extend(obs); predicted_all.extend(pred); persistence_all.extend(base)
            observed_top.append(obs[0]); predicted_top.append(pred[0]); persistence_top.append(base[0])
            observed_lower.append(obs[1]); predicted_lower.append(pred[1]); persistence_lower.append(base[1])
            key = (interval["year"], interval["sensor"])
            per_case[key]["obs"].extend(obs)
            per_case[key]["pred"].extend(pred)
            per_case[key]["base"].extend(base)
        model_metrics = metrics(observed_all, predicted_all)
        baseline_metrics = metrics(observed_all, persistence_all)
        improvement = (
            (baseline_metrics["mae_m3_m3"] - model_metrics["mae_m3_m3"])
            / baseline_metrics["mae_m3_m3"] * 100
            if baseline_metrics["mae_m3_m3"] else None
        )
        return {
            "combined": model_metrics,
            "persistence_baseline": baseline_metrics,
            "mae_improvement_vs_persistence_percent": improvement,
            "layer_0_30": {
                "model": metrics(observed_top, predicted_top),
                "persistence": metrics(observed_top, persistence_top),
            },
            "layer_30_60": {
                "model": metrics(observed_lower, predicted_lower),
                "persistence": metrics(observed_lower, persistence_lower),
            },
            "per_case": {
                f"{year}|{sensor}": {
                    "model": metrics(values["obs"], values["pred"]),
                    "persistence": metrics(values["obs"], values["base"]),
                }
                for (year, sensor), values in per_case.items()
            },
        }

    default_test = score(test_intervals, default_params)
    calibrated_test = score(test_intervals, best_params)
    return {
        "status": "evaluated",
        "method": "Two-layer 0–30 cm / 30–60 cm water-balance hindcast initialized from manual gravimetric samples; first 40% of intervals per field used for global parameter selection, remaining intervals held out chronologically.",
        "sample_conversion": "Volumetric water content = gravimetric fraction × field mean bulk density (g/cm³). Bulk density is measured at 15 cm and is applied to both sampled layers as an explicit approximation.",
        "sensor_reference": "Manual oven-dried 30 cm auger samples; replicate means for 0–30 cm and 30–60 cm layers.",
        "train_intervals": len(train_intervals),
        "test_intervals": len(test_intervals),
        "skipped_intervals": skipped_intervals,
        "default_parameters": default_params,
        "calibrated_parameters": best_params,
        "best_train_mae_m3_m3": best_train_mae,
        "default_test": default_test,
        "calibrated_test": calibrated_test,
        "test_interval_details": [
            {
                "year": item["year"],
                "sensor": item["sensor"],
                "start_date": item["start_date"],
                "end_date": item["end_date"],
                "n_days": item["n_days"],
            }
            for item in test_intervals
        ],
        "limitations": [
            "The field bulk density was measured at 15 cm and is assumed to apply to both 0–30 cm and 30–60 cm disturbed samples.",
            "The model uses a simplified two-layer bucket, uniform FC/PWP across layers, and a fixed partition of ETc into surface evaporation and root uptake.",
            "The model does not represent preferential flow, drip wetting-front geometry, capillary rise or within-layer moisture gradients.",
            "Global parameters are calibrated on the first 40% of sample intervals and evaluated on later intervals; transfer to other regions and crops is not established.",
            "The dataset covers vegetable crops in Flanders, not date palm in Bam.",
        ],
    }


def run(output: Path) -> dict[str, Any]:
    sensor_xlsx = download(MIRROR + "data/sensordata2021_2022_2023.xlsx")
    summary_xlsx = download(MIRROR + "data/Summary_sensors.xlsx")
    eto_rows = read_csv(download(MIRROR + "data/ETo_212223.csv"))
    irrigation_rows = read_csv(download(MIRROR + "data/irrigation_212223.csv"))
    rain_rows = read_csv(download(MIRROR + "data/precipitation_212223.csv"))
    soil_sample_rows = read_csv(download(MIRROR + "data/soilsampmeas_212223.csv"))
    crop_rows = read_csv(download(SWIM2 + "crop_FAO.csv"))

    sensor_daily_values = sensor_daily(sensor_xlsx)
    summary_rows = read_xlsx_rows(summary_xlsx)
    eto_series = build_series(eto_rows)
    irrigation_series = build_series(irrigation_rows)
    rain_series = build_series(rain_rows)
    crop_lookup = {str(row.get("crop", "")).strip(): row for row in crop_rows}

    grouped: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    for row in summary_rows:
        try:
            grouped[(int(row["year"]), str(row["sensor"]))].append(row)
        except (KeyError, ValueError, TypeError):
            continue

    results: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for (year, sensor_id), cycles in grouped.items():
        cycles.sort(key=lambda row: excel_date(row["planting_date"]))
        readings = sensor_daily_values.get(sensor_id, {})
        year_readings = [day for day in readings if day.year == year]
        if not year_readings:
            skipped.append({"year": year, "sensor": sensor_id, "reason": "No sensor observations for this year"})
            continue
        for index, row in enumerate(cycles):
            crop_name = str(row.get("crop") or "").strip()
            crop = crop_lookup.get(crop_name)
            if crop is None:
                skipped.append({"year": year, "sensor": sensor_id, "crop": crop_name, "reason": "No matching FAO crop row"})
                continue
            planting = excel_date(row["planting_date"])
            if index + 1 < len(cycles):
                next_planting = excel_date(cycles[index + 1]["planting_date"])
                cycle_end = min(next_planting - timedelta(days=1), max(year_readings))
            else:
                cycle_end = max(year_readings)
            case_result = evaluate_cycle(
                row,
                readings,
                eto_series.get(sensor_id, {}),
                rain_series.get(sensor_id, {}),
                irrigation_series.get(sensor_id, {}),
                crop,
                cycle_end,
            )
            if case_result is None:
                skipped.append({"year": year, "sensor": sensor_id, "crop": crop_name, "reason": "Insufficient valid consecutive sensor/weather days or soil data"})
                continue
            results.append(case_result)

    improvements = [
        row["mae_improvement_vs_persistence_percent"]
        for row in results
        if row["mae_improvement_vs_persistence_percent"] is not None
    ]
    better = sum(value > 0 for value in improvements)
    total_pairs = sum(row["evaluated_one_day_pairs"] for row in results)
    def pooled(metric_key: str, field: str) -> float | None:
        if not total_pairs:
            return None
        return sum(
            row[metric_key]["n"] * row[metric_key][field]
            for row in results
        ) / total_pairs
    pooled_jarvis_mae = pooled("variajarvis", "mae_m3_m3")
    pooled_baseline_mae = pooled("persistence_baseline", "mae_m3_m3")
    pooled_jarvis_rmse = math.sqrt(sum(
        row["variajarvis"]["n"] * row["variajarvis"]["rmse_m3_m3"] ** 2
        for row in results
    ) / total_pairs) if total_pairs else None
    pooled_baseline_rmse = math.sqrt(sum(
        row["persistence_baseline"]["n"] * row["persistence_baseline"]["rmse_m3_m3"] ** 2
        for row in results
    ) / total_pairs) if total_pairs else None
    action_totals = {
        key: sum(row["irrigation_action_agreement"][key] for row in results)
        for key in ("tp", "tn", "fp", "fn", "n_explicit_irrigation_records")
    }
    action_precision = (
        action_totals["tp"] / (action_totals["tp"] + action_totals["fp"])
        if action_totals["tp"] + action_totals["fp"] else None
    )
    action_recall = (
        action_totals["tp"] / (action_totals["tp"] + action_totals["fn"])
        if action_totals["tp"] + action_totals["fn"] else None
    )
    action_f1 = (
        2 * action_precision * action_recall / (action_precision + action_recall)
        if action_precision is not None and action_recall is not None and action_precision + action_recall else None
    )
    overall = {
        "case_cycles_evaluated": len(results),
        "case_cycles_skipped": len(skipped),
        "total_one_day_pairs": total_pairs,
        "cycles_beating_persistence_mae": better,
        "median_mae_improvement_vs_persistence_percent": statistics.median(improvements) if improvements else None,
        "mean_mae_improvement_vs_persistence_percent": statistics.fmean(improvements) if improvements else None,
        "pooled_variajarvis_mae_m3_m3": pooled_jarvis_mae,
        "pooled_persistence_mae_m3_m3": pooled_baseline_mae,
        "pooled_mae_improvement_vs_persistence_percent": (
            (pooled_baseline_mae - pooled_jarvis_mae) / pooled_baseline_mae * 100
            if pooled_baseline_mae else None
        ),
        "pooled_variajarvis_rmse_m3_m3": pooled_jarvis_rmse,
        "pooled_persistence_rmse_m3_m3": pooled_baseline_rmse,
        "aggregate_irrigation_decision": {
            **action_totals,
            "precision": action_precision,
            "recall": action_recall,
            "f1": action_f1,
        },
        "median_model_mae_m3_m3": statistics.median(row["variajarvis"]["mae_m3_m3"] for row in results) if results else None,
        "median_persistence_mae_m3_m3": statistics.median(row["persistence_baseline"]["mae_m3_m3"] for row in results) if results else None,
    }
    results.sort(key=lambda row: (row["year"], row["sensor"], row["planting_date"]))
    gravimetric_validation = gravimetric_two_layer_validation(
        soil_sample_rows, summary_rows, eto_series, rain_series, irrigation_series, crop_lookup
    )
    report = {
        "study": "VariaJarvis Case Study 04 — multi-crop independent field-data hindcast",
        "dataset": {
            "title": "Soil moisture measurements and field data from agricultural fields in Flanders (2021–2023)",
            "doi": DOI,
            "license": "CC BY 4.0",
            "source_repository": "https://github.com/hrishikesh-web/smart_irrigation_system",
            "model_source_repository": "https://github.com/MaritHendrickx/SWIM2",
            "sensor_calibration": "Pooled calibration theta_cal = -0.006 + 1.260 * theta_raw, following the published SWIM2 preprocessing code.",
            "sensor_depth_cm": 15,
            "sensors_per_module": 3,
        },
        "protocol": {
            "design": "Retrospective one-day-ahead hindcast with previous-day sensor initialization.",
            "inputs": "Field-specific daily ETo, rainfall, recorded irrigation, soil retention and crop FAO parameters.",
            "model": "VariaJarvis ETc + root-zone bucket + RAW irrigation scheduler.",
            "benchmark": "Persistence baseline: next-day soil moisture equals previous-day observed soil moisture.",
            "parameter_fitting": "None. Crop and soil parameters are taken from the published dataset and crop table.",
            "irrigation_efficiency": "Assumed 0.85 for drip, 0.75 for hose-reel irrigation, 0.80 otherwise.",
            "rainfall_runoff": "SCS curve number 75, used as a common modelling assumption.",
            "decision_evaluation": "Compared with explicit recorded irrigation values only; farmer actions are not treated as ground truth for agronomic need.",
        },
        "overall": overall,
        "gravimetric_two_layer_validation": gravimetric_validation,
        "case_cycles": results,
        "skipped_cycles": skipped,
        "limitations": [
            "The dataset covers vegetable crops in Flanders, not Mazafati date palm in Bam.",
            "The TEROS 10 observations are at 15 cm depth (three sensors per module); the modelled state is a root-zone bucket average. Treating the 15 cm reading as a root-zone state is a proxy, not a validated observation operator.",
            "The current bucket does not represent layered flow, the 15 cm sensor observation operator, drip wetting-front geometry, capillary rise or a full dual-Kc evaporation layer.",
            "Irrigation efficiency and runoff curve number are assumptions, not measured for every case.",
            "Recorded weather and irrigation are used retrospectively; this does not validate live weather-forecast skill.",
            "The one-day test uses the previous day's measured soil moisture as state initialization; it does not validate long-horizon free-running predictions.",
            "Agreement with historical irrigation operations is operational concordance, not proof that the historical schedule was optimal.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    # Publish the calculator and decision-support UI alongside the research dashboard.
    public_dir = Path("public")
    web_dir = Path("web")
    for filename in ("app.js", "calculator.js", "styles.css", "decision.js", "decision.css", "favicon.svg"):
        source = web_dir / filename
        if source.exists():
            shutil.copy2(source, public_dir / filename)
    calculator_html = web_dir / "index.html"
    if calculator_html.exists():
        shutil.copy2(calculator_html, public_dir / "calculator.html")
    decision_html = web_dir / "decision.html"
    if decision_html.exists():
        page = decision_html.read_text(encoding="utf-8").replace('href="index.html"', 'href="calculator.html"')
        (public_dir / "decision.html").write_text(page, encoding="utf-8")
    print(json.dumps({"study": report["study"], "overall": overall, "gravimetric_two_layer_validation": gravimetric_validation, "case_cycles": results, "skipped_cycles": skipped}, ensure_ascii=False))
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="research/case_study_04/results_full.json")
    args = parser.parse_args()
    run(Path(args.output))


if __name__ == "__main__":
    main()

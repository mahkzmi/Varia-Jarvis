/* VariaJarvis transparent root-zone irrigation decision engine.
 * Inputs are explicit; no crop coefficient, soil property, or forecast is inferred.
 * Model: single uniform root-zone bucket. Not a spatial drip wetting-front model.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.VariaDecisionEngine = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  function finite(name, value, min, max, minExclusive) {
    const n = Number(value);
    if (!Number.isFinite(n) || (minExclusive ? n <= min : n < min) || (max !== undefined && n > max)) {
      throw new RangeError(name + " is outside its valid range");
    }
    return n;
  }

  function assessDay(input, depletionStartMm) {
    const fc = finite("thetaFc", input.thetaFc, 0, 1);
    const wp = finite("thetaWp", input.thetaWp, 0, 1);
    if (wp >= fc) throw new RangeError("thetaWp must be lower than thetaFc");
    const rootDepth = finite("rootDepthM", input.rootDepthM, 0, 10, true);
    const p = finite("depletionFractionP", input.depletionFractionP, 0, 1, true);
    const efficiency = finite("applicationEfficiency", input.applicationEfficiency, 0, 1, true);
    const rainFraction = finite("effectiveRainfallFraction", input.effectiveRainfallFraction, 0, 1);
    const area = finite("effectiveRootZoneAreaM2PerPalm", input.effectiveRootZoneAreaM2PerPalm, 0, 100000, true);
    const palms = finite("palmsInZone", input.palmsInZone, 0, 1000000, true);
    const emitters = finite("emittersPerPalm", input.emittersPerPalm, 0, 1000, true);
    const flow = finite("measuredEmitterFlowLph", input.measuredEmitterFlowLph, 0, 10000, true);
    const eto = finite("et0MmDay", input.et0MmDay, 0, 30);
    const kc = finite("kc", input.kc, 0, 3, true);
    const rain = finite("rainfallMm", input.rainfallMm || 0, 0, 1000);
    const taw = 1000 * (fc - wp) * rootDepth;
    const start = finite("depletionStartMm", depletionStartMm, 0, taw);
    const raw = taw * p;
    const etcPotential = eto * kc;
    const ks = start <= raw || raw >= taw ? 1 : Math.max(0, (taw - start) / (taw - raw));
    const etc = etcPotential * ks;
    const effectiveRain = rain * rainFraction;
    const depletionBeforeDecision = Math.min(taw, Math.max(0, start + etc - effectiveRain));
    const irrigate = depletionBeforeDecision > 0 && depletionBeforeDecision >= raw;
    const netDepth = irrigate ? depletionBeforeDecision : 0;
    const grossDepth = netDepth / efficiency;
    const netLitersPerPalm = netDepth * area;
    const grossLitersPerPalm = grossDepth * area;
    const flowPerPalm = emitters * flow;
    const runtimeMinutesPerPalm = grossLitersPerPalm / flowPerPalm * 60;
    const zoneGrossLiters = grossLitersPerPalm * palms;
    const zoneFlowLph = flowPerPalm * palms;
    const runtimeZoneMinutes = zoneGrossLiters / zoneFlowLph * 60;
    const warnings = [
      "Single uniform root-zone bucket: drip wetting geometry, layered soil, runoff, capillary rise and spatial variability are not represented.",
      "ETc is calculated from supplied ET0 and Kc and adjusted with a FAO-56-style Ks stress factor; both crop parameters and local stress behaviour require validation.",
      "Effective rainfall is the supplied rainfall multiplied by a user-defined fraction; this fraction is not locally calibrated.",
      "The effective root-zone area per palm is an explicit modelling assumption and is not the full orchard spacing unless entered that way.",\n      "Salinity effects, leaching requirement, capillary rise and salt balance are not modelled."
    ];
    if (input.soilObservationSource !== "measured") warnings.push("Initial depletion is user-entered/modelled, not derived from a verified in-situ soil-moisture profile.");
    if (input.weatherSource !== "station") warnings.push("Weather values are not identified as on-farm weather-station observations.");
    return {
      date: String(input.date || ""),
      et0MmDay: eto, kc: kc, etcPotentialMmDay: etcPotential, ks: ks, etcMmDay: etc, rainfallMm: rain,
      effectiveRainfallMm: effectiveRain, tawMm: taw, rawMm: raw,
      depletionStartMm: start, depletionBeforeDecisionMm: depletionBeforeDecision,
      irrigate: irrigate, netIrrigationDepthMm: netDepth, grossIrrigationDepthMm: grossDepth,
      netLitersPerPalm: netLitersPerPalm, grossLitersPerPalm: grossLitersPerPalm,
      zoneGrossLiters: zoneGrossLiters, zoneFlowLph: zoneFlowLph,
      runtimeMinutesPerPalm: runtimeMinutesPerPalm, runtimeZoneMinutes: runtimeZoneMinutes,
      depletionEndMm: irrigate ? 0 : depletionBeforeDecision,
      status: irrigate ? "IRRIGATE" : "WAIT",
      decisionBasis: irrigate
        ? "Root-zone depletion after crop use and effective rainfall reached or exceeded RAW."
        : "Root-zone depletion after crop use and effective rainfall remains below RAW.",
      warnings: warnings
    };
  }

  function updateStorageBalance(input) {
    const start = finite("storageStartMm", input.storageStartMm, 0, 100000);
    const etc = finite("cropEtMm", input.cropEtMm, 0, 1000);
    const rain = finite("effectiveRainfallMm", input.effectiveRainfallMm || 0, 0, 1000);
    const irrigation = finite("netIrrigationMm", input.netIrrigationMm || 0, 0, 1000);
    const drainage = finite("drainageMm", input.drainageMm || 0, 0, 1000);
    const raw = start + rain + irrigation - etc - drainage;
    return Object.freeze({
      storageStartMm: start, cropEtMm: etc, effectiveRainfallMm: rain,
      netIrrigationMm: irrigation, drainageMm: drainage,
      storageEndMm: Math.max(0, raw),
      unmetEtMm: Math.max(0, -raw)
    });
  }

  function simulateStorageSeries(initialStorageMm, days) {
    if (!Array.isArray(days) || days.length < 1 || days.length > 366) {
      throw new RangeError("days must contain 1 to 366 daily records");
    }
    let storage = finite("initialStorageMm", initialStorageMm, 0, 100000);
    return days.map((day) => {
      const result = updateStorageBalance({ ...day, storageStartMm: storage });
      storage = result.storageEndMm;
      return { date: String(day.date || ""), ...result };
    });
  }

  function simulatePeriod(profile, days) {
    if (!Array.isArray(days) || days.length < 1 || days.length > 90) {
      throw new RangeError("days must contain 1 to 90 daily records");
    }
    let depletion = finite("initialDepletionMm", profile.initialDepletionMm, 0,
      1000 * (Number(profile.thetaFc) - Number(profile.thetaWp)) * Number(profile.rootDepthM));
    const rows = [];
    let totalNet = 0, totalGross = 0, irrigationDays = 0;
    for (let i = 0; i < days.length; i++) {
      if (i && String(days[i].date) <= String(days[i - 1].date)) {
        throw new RangeError("Daily records must be in strictly increasing date order");
      }
      const result = assessDay({
        ...profile,
        ...days[i]
      }, depletion);
      depletion = result.depletionEndMm;
      totalNet += result.netLitersPerPalm * Number(profile.palmsInZone);
      totalGross += result.zoneGrossLiters;
      if (result.irrigate) irrigationDays += 1;
      rows.push(result);
    }
    return {
      days: rows,
      summary: {
        daysSimulated: rows.length,
        irrigationDays: irrigationDays,
        totalNetWaterLiters: totalNet,
        totalGrossWaterLiters: totalGross,
        endingDepletionMm: depletion,
        endingStatus: rows[rows.length - 1].status
      },
      model: "single_uniform_root_zone_bucket",
      scope: "scenario decision support; not an automated irrigation controller"
    };
  }

  return Object.freeze({ assessDay, simulatePeriod, updateStorageBalance, simulateStorageSeries });
});

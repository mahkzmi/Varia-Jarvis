const assert = require("node:assert/strict");
const { assessDay, simulatePeriod } = require("../web/decision-engine.js");

const profile = {
  thetaFc: 0.30,
  thetaWp: 0.15,
  rootDepthM: 1.0,
  depletionFractionP: 0.40,
  effectiveRainfallFraction: 0.80,
  effectiveRootZoneAreaM2PerPalm: 2.5,
  palmsInZone: 10,
  applicationEfficiency: 0.80,
  emittersPerPalm: 4,
  measuredEmitterFlowLph: 8,
  soilObservationSource: "measured",
  weatherSource: "station"
};

const wait = assessDay({ ...profile, et0MmDay: 5, kc: 0.8, rainfallMm: 0, date: "2026-06-01" }, 50);
assert.equal(wait.tawMm, 150);
assert.equal(wait.rawMm, 60);
assert.equal(wait.etcMmDay, 4);
assert.equal(wait.depletionBeforeDecisionMm, 54);
assert.equal(wait.status, "WAIT");
assert.equal(wait.netLitersPerPalm, 0);

const irrigate = assessDay({ ...profile, et0MmDay: 5, kc: 0.8, rainfallMm: 0, date: "2026-06-02" }, 58);
assert.equal(irrigate.depletionBeforeDecisionMm, 62);
assert.equal(irrigate.status, "IRRIGATE");
assert.equal(irrigate.netIrrigationDepthMm, 62);
assert.equal(irrigate.netLitersPerPalm, 155);
assert.equal(irrigate.grossLitersPerPalm, 193.75);
assert.equal(irrigate.zoneGrossLiters, 1937.5);
assert.ok(Math.abs(irrigate.runtimeMinutesPerPalm - 363.28125) < 1e-9);
assert.equal(irrigate.depletionEndMm, 0);

const rainy = assessDay({ ...profile, et0MmDay: 5, kc: 0.8, rainfallMm: 10 }, 58);
assert.equal(rainy.effectiveRainfallMm, 8);
assert.equal(rainy.depletionBeforeDecisionMm, 54);
assert.equal(rainy.status, "WAIT");

const plan = simulatePeriod({ ...profile, initialDepletionMm: 58 }, [
  { date: "2026-06-01", et0MmDay: 5, kc: 0.8, rainfallMm: 0 },
  { date: "2026-06-02", et0MmDay: 5, kc: 0.8, rainfallMm: 0 }
]);
assert.deepEqual(plan.days.map(x => x.status), ["IRRIGATE", "WAIT"]);
assert.equal(plan.summary.irrigationDays, 1);
assert.equal(plan.summary.endingDepletionMm, 4);
assert.ok(plan.summary.totalGrossWaterLiters > 0);

assert.throws(() => assessDay({ ...profile, thetaWp: 0.31, et0MmDay: 5, kc: 0.8 }, 10), RangeError);
assert.throws(() => simulatePeriod({ ...profile, initialDepletionMm: 10 }, [
  { date: "2026-06-02", et0MmDay: 5, kc: 0.8 },
  { date: "2026-06-01", et0MmDay: 5, kc: 0.8 }
]), RangeError);

console.log("VariaJarvis decision engine tests passed.");

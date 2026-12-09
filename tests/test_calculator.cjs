const assert = require("node:assert/strict");
const { calculateIrrigation } = require("../web/calculator.js");

const result = calculateIrrigation({
  netLitersPerPalm: 120,
  emittersPerPalm: 4,
  measuredFlowLph: 8,
  efficiencyPercent: 90,
  palmsInZone: 100
});

assert.equal(result.grossLitersPerPalm, 120 / 0.9);
assert.equal(result.flowPerPalmLph, 32);
assert.equal(result.totalNetLiters, 12000);
assert.ok(Math.abs(result.totalGrossLiters - (12000 / 0.9)) < 1e-8);
assert.equal(result.zoneFlowLph, 3200);
assert.ok(Math.abs(result.runtimeMinutes - 250) < 1e-9);
assert.equal(result.roundedRuntimeMinutes, 250);

assert.throws(() => calculateIrrigation({
  netLitersPerPalm: 120, emittersPerPalm: 0, measuredFlowLph: 8,
  efficiencyPercent: 90, palmsInZone: 10
}), RangeError);
assert.throws(() => calculateIrrigation({
  netLitersPerPalm: 120, emittersPerPalm: 4, measuredFlowLph: 8,
  efficiencyPercent: 101, palmsInZone: 10
}), RangeError);
assert.throws(() => calculateIrrigation({
  netLitersPerPalm: 120, emittersPerPalm: 4.5, measuredFlowLph: 8,
  efficiencyPercent: 90, palmsInZone: 10
}), RangeError);
assert.throws(() => calculateIrrigation({
  netLitersPerPalm: 120, emittersPerPalm: 4, measuredFlowLph: 8,
  efficiencyPercent: 90, palmsInZone: 0
}), RangeError);

const rounding = calculateIrrigation({
  netLitersPerPalm: 1, emittersPerPalm: 1, measuredFlowLph: 7,
  efficiencyPercent: 100, palmsInZone: 1
});
assert.equal(rounding.roundedRuntimeMinutes, 9);
console.log("Drip irrigation calculator tests passed.");

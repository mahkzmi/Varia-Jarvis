(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.VariaCalculator = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  function positiveNumber(name, value) {
    const number = Number(value);
    if (!Number.isFinite(number) || number <= 0) {
      throw new RangeError(name + " must be a finite number greater than zero.");
    }
    return number;
  }

  function positiveInteger(name, value) {
    const number = positiveNumber(name, value);
    if (!Number.isInteger(number)) {
      throw new RangeError(name + " must be a whole number.");
    }
    return number;
  }

  function calculateIrrigation(input) {
    const netLitersPerPalm = positiveNumber("Net target", input.netLitersPerPalm);
    const emittersPerPalm = positiveInteger("Emitters per palm", input.emittersPerPalm);
    const measuredFlowLph = positiveNumber("Measured emitter flow", input.measuredFlowLph);
    const efficiencyPercent = positiveNumber("Application efficiency", input.efficiencyPercent);
    const palmsInZone = positiveInteger("Palms in zone", input.palmsInZone);

    if (efficiencyPercent > 100) {
      throw new RangeError("Application efficiency cannot exceed 100%.");
    }
    if (netLitersPerPalm > 100000 || emittersPerPalm > 100 ||
        measuredFlowLph > 1000 || palmsInZone > 100000) {
      throw new RangeError("An input exceeds the supported operating range.");
    }

    const efficiency = efficiencyPercent / 100;
    const grossLitersPerPalm = netLitersPerPalm / efficiency;
    const flowPerPalmLph = emittersPerPalm * measuredFlowLph;
    const runtimeHours = grossLitersPerPalm / flowPerPalmLph;
    const runtimeMinutes = runtimeHours * 60;
    const roundedRuntimeMinutes = Math.ceil(runtimeMinutes - 1e-10);
    const totalNetLiters = netLitersPerPalm * palmsInZone;
    const totalGrossLiters = grossLitersPerPalm * palmsInZone;
    const totalEmitters = emittersPerPalm * palmsInZone;

    const result = {
      netLitersPerPalm,
      grossLitersPerPalm,
      flowPerPalmLph,
      runtimeHours,
      runtimeMinutes,
      roundedRuntimeMinutes,
      totalNetLiters,
      totalGrossLiters,
      totalEmitters,
      zoneFlowLph: totalEmitters * measuredFlowLph,
      palmsInZone,
      emittersPerPalm,
      measuredFlowLph,
      efficiencyPercent
    };

    if (!Object.values(result).every(Number.isFinite)) {
      throw new RangeError("The calculation produced a non-finite result.");
    }
    return Object.freeze(result);
  }

  return Object.freeze({ calculateIrrigation });
});
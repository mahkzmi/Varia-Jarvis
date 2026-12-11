const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const context = { window: {} };
vm.runInNewContext(fs.readFileSync("web/energy-engine.js", "utf8"), context);
const engine = context.window.VariaEnergy;

function input(overrides = {}) {
  return {
    area: 10000, production: 10000, electricity: 100, water: 100,
    gasM3: 10, gasolineL: 0, dieselL: 0,
    laborMaleH: 0, laborFemaleH: 0, nitrogenKg: 1, phosphateKg: 1,
    potassiumKg: 1, manureKg: 0, pesticideKg: 0, seedKg: 0, plasticKg: 0,
    levelerH: 0, bundTractorH: 0, bundManualH: 0, cultivatorH: 0,
    ploughH: 0, diskHarrowH: 0, sprayerH: 0,
    ...overrides
  };
}

test("calculates cucumber energy input/output with published coefficients", () => {
  const result = engine.calculateEnergy(input());
  const expectedInput = 100 * 11.93 + 100 * 1.02 + 10 * 49.5 + 66.14 + 12.44 + 11.15;
  const expectedOutput = 10000 * 0.8;
  assert.ok(Math.abs(result.input_energy_mj - expectedInput) < 1e-9);
  assert.ok(Math.abs(result.output_energy_mj - expectedOutput) < 1e-9);
  assert.ok(Math.abs(result.energy_use_efficiency - expectedOutput / expectedInput) < 1e-12);
  assert.ok(Math.abs(result.specific_energy_mj_per_kg - expectedInput / 10000) < 1e-12);
  assert.equal(result.input_energy_mj_ha, expectedInput);
  assert.equal(result.energy_breakdown.length, 21);
});

test("normalizes total input energy by greenhouse area", () => {
  const result = engine.calculateEnergy(input({ area: 5000 }));
  assert.equal(result.area_ha, 0.5);
  assert.ok(Math.abs(result.input_energy_mj_ha - result.input_energy_mj * 2) < 1e-9);
});

test("rejects missing inputs rather than silently treating them as zero", () => {
  const values = input();
  delete values.plasticKg;
  assert.throws(() => engine.calculateEnergy(values), /پلاستیک/);
});

test("rejects negative values and zero production", () => {
  assert.throws(() => engine.calculateEnergy(input({ dieselL: -1 })), /نامنفی/);
  assert.throws(() => engine.calculateEnergy(input({ production: 0 })), /بزرگ‌تر از صفر/);
});

test("limits published sample comparisons to Kerman cucumber and excludes aggregate fuel mix", () => {
  const result = engine.calculateEnergy({...input(), crop:"خیار", location:"جیرفت، کرمان"});
  assert.equal(result.reference_comparison.length, 10);
  const fuel = result.reference_comparison.find(x => x.key === "fuel");
  assert.equal(fuel.comparison_available, false);
  assert.equal(fuel.z_score, null);\n  assert.equal(fuel.observed_mj_ha, null);
  const tomato = engine.calculateEnergy({...input(), crop:"گوجه‌فرنگی", location:"کرمان"});
  assert.equal(tomato.reference_comparison.length, 0);
});

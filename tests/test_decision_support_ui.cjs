const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const engine = require("../web/decision-engine.js");

function element(value = "") {
  return { value, textContent: "", innerHTML: "", hidden: false, listeners: {},
    addEventListener(name, fn) { this.listeners[name] = fn; },
    reportValidity() { return true; },
    scrollIntoView() {} };
}
const ids = {
  decisionForm: element(), results: element(), formError: element(), languageToggle: element(),
  thetaFc: element("0.30"), thetaWp: element("0.15"), rootDepthM: element("1"),
  initialDepletionMm: element("45"), depletionFractionP: element("0.40"),
  effectiveRootZoneAreaM2PerPalm: element("2.5"), palmsInZone: element("100"),
  applicationEfficiency: element("0.90"), emittersPerPalm: element("4"),
  measuredEmitterFlowLph: element("8"), effectiveRainfallFraction: element("0.80"),
  soilObservationSource: element("modelled"), weatherSource: element("manual"),
  dailyRows: element([
    "2026-06-01,5.0,0.80,0","2026-06-02,5.2,0.80,0","2026-06-03,5.4,0.80,0",
    "2026-06-04,4.8,0.80,3","2026-06-05,5.1,0.80,0","2026-06-06,5.3,0.80,0",
    "2026-06-07,5.0,0.80,0"
  ].join("\n")),
  summary: element(), resultRows: element(), warningList: element(), copyReport: element()
};
const document = {
  documentElement: { lang: "fa", dir: "rtl" },
  getElementById(id) { return ids[id]; },
  querySelectorAll() { return []; }
};
const context = { document, window: { VariaDecisionEngine: engine }, navigator: {}, alert() {} };
vm.runInNewContext(fs.readFileSync(require.resolve("../web/decision-support.js"), "utf8"), context);
ids.decisionForm.listeners.submit({ preventDefault() {} });
assert.equal(ids.results.hidden, false);
assert.match(ids.resultRows.innerHTML, /آبیاری توصیه می‌شود/);
assert.match(ids.summary.innerHTML, /17,500|۱۷٬۵۰۰/);
assert.match(ids.warningList.innerHTML, /single uniform root-zone bucket/i);
ids.languageToggle.listeners.click();
assert.equal(document.documentElement.lang, "en");
assert.match(ids.resultRows.innerHTML, /Irrigate/);
console.log("Decision-support UI flow test passed.");

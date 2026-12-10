(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const form = $("decisionForm");
  const results = $("results");
  const error = $("formError");
  const languageButton = $("languageToggle");
  let language = "fa";
  let latestReport = "";

  const labels = {
    fa: { wait: "فعلاً آبیاری نشود", irrigate: "آبیاری توصیه می‌شود", copied: "گزارش کپی شد.", copyFail: "امکان کپی خودکار وجود ندارد." },
    en: { wait: "Wait", irrigate: "Irrigate", copied: "Report copied.", copyFail: "Automatic copy is unavailable." }
  };
  function n(id) {
    const value = Number($(id).value);
    if (!Number.isFinite(value)) throw new RangeError("Invalid input: " + id);
    return value;
  }
  function fmt(value, digits = 1) {
    return new Intl.NumberFormat(language === "fa" ? "fa-IR" : "en-US", { maximumFractionDigits: digits }).format(value);
  }
  function readProfile() {
    return {
      thetaFc: n("thetaFc"), thetaWp: n("thetaWp"), rootDepthM: n("rootDepthM"),
      initialDepletionMm: n("initialDepletionMm"), depletionFractionP: n("depletionFractionP"),
      effectiveRootZoneAreaM2PerPalm: n("effectiveRootZoneAreaM2PerPalm"),
      palmsInZone: n("palmsInZone"), applicationEfficiency: n("applicationEfficiency"),
      emittersPerPalm: n("emittersPerPalm"), measuredEmitterFlowLph: n("measuredEmitterFlowLph"),
      effectiveRainfallFraction: n("effectiveRainfallFraction"),
      soilObservationSource: $("soilObservationSource").value,
      weatherSource: $("weatherSource").value
    };
  }
  function readDays() {
    return $("dailyRows").value.split(/\r?\n/).map(x => x.trim()).filter(Boolean).map((line, index) => {
      const parts = line.split(",").map(x => x.trim());
      if (parts.length !== 4 || !/^\d{4}-\d{2}-\d{2}$/.test(parts[0])) {
        throw new RangeError("Invalid daily row " + (index + 1) + ". Expected date,ET0,Kc,rainfall.");
      }
      const date = new Date(parts[0] + "T00:00:00Z");
      if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== parts[0]) throw new RangeError("Invalid calendar date in row " + (index + 1));
      const values = parts.slice(1).map(Number);
      if (values.some(x => !Number.isFinite(x))) throw new RangeError("Non-numeric value in daily row " + (index + 1));
      return { date: parts[0], et0MmDay: values[0], kc: values[1], rainfallMm: values[2], source: "user_supplied" };
    });
  }
  function render(report) {
    const summary = report.summary;
    const metrics = [
      [language === "fa" ? "روزهای شبیه‌سازی" : "Days simulated", summary.daysSimulated, 0],
      [language === "fa" ? "روزهای دارای توصیه آبیاری" : "Irrigation days", summary.irrigationDays, 0],
      [language === "fa" ? "آب ناخالص کل زون (لیتر)" : "Zone gross water (L)", summary.totalGrossWaterLiters, 0],
      [language === "fa" ? "تخلیه نهایی خاک (mm)" : "Ending depletion (mm)", summary.endingDepletionMm, 1]
    ];
    $("summary").innerHTML = metrics.map(([label, value, digits]) =>
      '<div class="metric"><span>' + label + '</span><strong>' + fmt(value, digits) + '</strong></div>').join("");
    $("resultRows").innerHTML = report.days.map(row => {
      const decision = row.irrigate ? labels[language].irrigate : labels[language].wait;
      return "<tr><td>" + row.date + "</td><td>" + fmt(row.etcMmDay, 2) +
        "</td><td>" + fmt(row.ks, 2) + "</td><td>" + fmt(row.rawMm, 1) + "</td><td>" + fmt(row.depletionBeforeDecisionMm, 1) +
        '</td><td class="' + (row.irrigate ? "decision-yes" : "decision-no") + '">' + decision +
        "</td><td>" + fmt(row.grossLitersPerPalm, 1) + "</td><td>" + fmt(row.runtimeMinutesPerPalm, 1) + "</td></tr>";
    }).join("");
    const warnings = [...new Set(report.days.flatMap(row => row.warnings))];
    $("warningList").innerHTML = warnings.map(item => "<li>" + item + "</li>").join("");
    latestReport = [
      "VariaJarvis — irrigation decision support",
      "Model: " + report.model,
      "Days: " + summary.daysSimulated,
      "Irrigation days: " + summary.irrigationDays,
      "Total gross zone water (L): " + summary.totalGrossWaterLiters.toFixed(2),
      "Ending depletion (mm): " + summary.endingDepletionMm.toFixed(2),
      ...report.days.map(row => [row.date, row.status, "ETc=" + row.etcMmDay.toFixed(2) + " mm", "depletion=" + row.depletionBeforeDecisionMm.toFixed(2) + " mm", "gross=" + row.grossLitersPerPalm.toFixed(2) + " L/palm", "runtime=" + row.runtimeMinutesPerPalm.toFixed(2) + " min/palm"].join(" | ")),
      "Warnings: " + warnings.join(" ")
    ].join("\n");
    results.hidden = false;
    results.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  function setLanguage(next) {
    language = next;
    document.documentElement.lang = next;
    document.documentElement.dir = next === "fa" ? "rtl" : "ltr";
    document.querySelectorAll("[data-fa][data-en]").forEach(el => { el.textContent = el.getAttribute("data-" + next); });
    languageButton.textContent = next === "fa" ? "EN" : "فا";
    if (!results.hidden && latestReport) {
      // Re-rendering requires no recalculation; preserve numeric model output by rerunning the same inputs.
      try { render(window.VariaDecisionEngine.simulatePeriod(readProfile(), readDays())); } catch (_) {}
    }
  }
  form.addEventListener("submit", event => {
    event.preventDefault();
    error.textContent = "";
    if (!form.reportValidity()) return;
    try {
      const report = window.VariaDecisionEngine.simulatePeriod(readProfile(), readDays());
      render(report);
    } catch (exception) {
      error.textContent = exception.message || (language === "fa" ? "ورودی‌ها معتبر نیستند." : "Inputs are invalid.");
      results.hidden = true;
    }
  });
  languageButton.addEventListener("click", () => setLanguage(language === "fa" ? "en" : "fa"));
  $("copyReport").addEventListener("click", async () => {
    if (!latestReport) return;
    try { await navigator.clipboard.writeText(latestReport); alert(labels[language].copied); }
    catch (_) { alert(labels[language].copyFail); }
  });
  setLanguage("fa");
})();

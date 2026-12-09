(() => {
  "use strict";

  const $ = (selector) => document.querySelector(selector);
  const form = $("#calculatorForm");
  const error = $("#formError");
  const resultPanel = $("#resultPanel");
  const resultEmpty = $("#resultEmpty");
  const resultContent = $("#resultContent");
  const languageButton = $("#languageToggle");
  const toast = $("#toast");
  let language = "fa";
  let latestResult = null;
  let toastTimer = null;

  const messages = {
    fa: {
      invalid: "لطفاً همه مقادیر را با عدد معتبر و در بازه مجاز وارد کن.",
      success: "محاسبه انجام شد.",
      copied: "نتیجه کپی شد.",
      copyFailed: "کپی خودکار ممکن نیست؛ از گزینه چاپ استفاده کن.",
      explanation: (r) => "برای هر نخل " + format(r.grossLitersPerPalm, "fa") +
        " لیتر آب ناخالص لازم است. با " + r.emittersPerPalm + " قطره‌چکان و دبی " +
        format(r.measuredFlowLph, "fa") + " لیتر بر ساعت برای هر قطره‌چکان، زمان کارکرد زون " +
        format(r.palmsInZone, "fa") + " نخل حدود " + format(r.roundedRuntimeMinutes, "fa") +
        " دقیقه است. زمان به دقیقه رو به بالا گرد شده است.",
      copyText: (r) => "VariaJarvis | محاسبه زمان آبیاری قطره‌ای\n" +
        "تعداد نخل در زون: " + r.palmsInZone + "\n" +
        "آب خالص هدف هر نخل: " + r.netLitersPerPalm.toFixed(2) + " L\n" +
        "آب ناخالص هر نخل: " + r.grossLitersPerPalm.toFixed(2) + " L\n" +
        "تعداد قطره‌چکان هر نخل: " + r.emittersPerPalm + "\n" +
        "دبی اندازه‌گیری‌شده هر قطره‌چکان: " + r.measuredFlowLph + " L/h\n" +
        "راندمان کاربرد: " + r.efficiencyPercent + "%\n" +
        "آب خالص کل زون: " + r.totalNetLiters.toFixed(2) + " L\n" +
        "آب ناخالص کل زون: " + r.totalGrossLiters.toFixed(2) + " L\n" +
        "دبی کل زون: " + r.zoneFlowLph.toFixed(2) + " L/h\n" +
        "زمان کارکرد: " + r.roundedRuntimeMinutes + " minutes (rounded up)\n" +
        "این ابزار مقدار آب هدف را تعیین نمی‌کند."
    },
    en: {
      invalid: "Enter valid numbers in every required field and stay within the allowed ranges.",
      success: "Calculation complete.",
      copied: "Result copied.",
      copyFailed: "Automatic copy is unavailable. Use Print instead.",
      explanation: (r) => "Each palm requires " + format(r.grossLitersPerPalm, "en") +
        " L gross. With " + r.emittersPerPalm + " emitters per palm at " +
        format(r.measuredFlowLph, "en") + " L/h each, the zone runtime for " +
        format(r.palmsInZone, "en") + " palms is about " +
        format(r.roundedRuntimeMinutes, "en") + " minutes. Runtime is rounded up to the next whole minute.",
      copyText: (r) => "VariaJarvis | Drip irrigation runtime\n" +
        "Palms in zone: " + r.palmsInZone + "\n" +
        "Net target per palm: " + r.netLitersPerPalm.toFixed(2) + " L\n" +
        "Gross volume per palm: " + r.grossLitersPerPalm.toFixed(2) + " L\n" +
        "Emitters per palm: " + r.emittersPerPalm + "\n" +
        "Measured emitter flow: " + r.measuredFlowLph + " L/h\n" +
        "Application efficiency: " + r.efficiencyPercent + "%\n" +
        "Total net zone volume: " + r.totalNetLiters.toFixed(2) + " L\n" +
        "Total gross zone volume: " + r.totalGrossLiters.toFixed(2) + " L\n" +
        "Total zone flow: " + r.zoneFlowLph.toFixed(2) + " L/h\n" +
        "Runtime: " + r.roundedRuntimeMinutes + " minutes (rounded up)\n" +
        "This tool does not determine the irrigation target."
    }
  };

  function format(value, locale) {
    return new Intl.NumberFormat(locale === "fa" ? "fa-IR" : "en-US", {
      maximumFractionDigits: 1
    }).format(value);
  }

  function showToast(message) {
    toast.textContent = message;
    toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("show"), 2600);
  }

  function setLanguage(next) {
    language = next;
    document.documentElement.lang = next;
    document.documentElement.dir = next === "fa" ? "rtl" : "ltr";
    document.querySelectorAll("[data-fa][data-en]").forEach((element) => {
      element.textContent = element.getAttribute("data-" + next);
    });
    document.querySelectorAll("[data-fa-placeholder][data-en-placeholder]").forEach((element) => {
      element.placeholder = element.getAttribute("data-" + next + "-placeholder");
    });
    languageButton.textContent = next === "fa" ? "EN" : "فا";
    languageButton.setAttribute("aria-label", next === "fa" ? "Switch to English" : "تغییر زبان به فارسی");
    if (latestResult) renderResult(latestResult);
    if (error.textContent) error.textContent = messages[next].invalid;
  }

  function normalizeNumericInput(value) {
    return String(value).trim()
      .replace(/[۰-۹]/g, digit => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
      .replace(/[٠-٩]/g, digit => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
      .replace(/[٫،,]/g, ".");
  }

  function readInput() {
    return {
      netLitersPerPalm: normalizeNumericInput($("#netLiters").value),
      emittersPerPalm: normalizeNumericInput($("#emittersPerPalm").value),
      measuredFlowLph: normalizeNumericInput($("#flowLph").value),
      efficiencyPercent: normalizeNumericInput($("#efficiency").value),
      palmsInZone: normalizeNumericInput($("#palmCount").value)
    };
  }

  function renderResult(result) {
    const rounded = result.roundedRuntimeMinutes;
    const hours = Math.floor(rounded / 60);
    const minutes = rounded % 60;
    $("#runtimeClock").textContent =
      String(hours).padStart(2, "0") + ":" + String(minutes).padStart(2, "0");
    $("#runtimeExact").textContent = format(result.runtimeMinutes, language);
    $("#totalNet").textContent = format(result.totalNetLiters, language);
    $("#totalGross").textContent = format(result.totalGrossLiters, language);
    $("#zoneFlow").textContent = format(result.zoneFlowLph, language);
    $("#grossPerPalm").textContent = format(result.grossLitersPerPalm, language);
    $("#resultExplanation").textContent = messages[language].explanation(result);
    $("#resultStatus").textContent = language === "fa" ? "محاسبه شد" : "CALCULATED";
    resultEmpty.hidden = true;
    resultContent.hidden = false;
    resultPanel.classList.add("has-result");
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    error.textContent = "";
    if (!form.reportValidity()) return;
    try {
      latestResult = window.VariaCalculator.calculateIrrigation(readInput());
      renderResult(latestResult);
      showToast(messages[language].success);
    } catch (exception) {
      error.textContent = messages[language].invalid;
      resultEmpty.hidden = false;
      resultContent.hidden = true;
      resultPanel.classList.remove("has-result");
    }
  });

  languageButton.addEventListener("click", () => setLanguage(language === "fa" ? "en" : "fa"));

  $("#copyResult").addEventListener("click", async () => {
    if (!latestResult) return;
    try {
      await navigator.clipboard.writeText(messages[language].copyText(latestResult));
      showToast(messages[language].copied);
    } catch (_) {
      showToast(messages[language].copyFailed);
    }
  });

  $("#printResult").addEventListener("click", () => {
    if (latestResult) window.print();
  });

  form.addEventListener("input", () => {
    if (error.textContent) error.textContent = "";
    if (latestResult) {
      latestResult = null;
      resultEmpty.hidden = false;
      resultContent.hidden = true;
      resultPanel.classList.remove("has-result");
      $("#resultStatus").textContent = language === "fa" ? "در انتظار ورودی" : "AWAITING INPUT";
    }
  });

  setLanguage("fa");
})();
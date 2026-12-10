(() => {
  const API_BASE = "https://variajarvis-decision-api.onrender.com";
  const $ = (id) => document.getElementById(id);
  let language = "fa";
  let latest = null;

  const messages = {
    fa: {
      ready: "موتور تصمیم‌یار در دسترس است.",
      offline: "موتور در دسترس نیست یا در حال بیدارشدن است؛ دوباره تلاش کن.",
      invalid: "ورودی‌ها را بررسی کن. مقادیر خاک، Kc و وضعیت آب باید معتبر باشند.",
      loading: "در حال دریافت پیش‌بینی و محاسبه...",
      todayIrrigate: "آبیاری امروز توصیه می‌شود",
      todayWait: "فعلاً آبیاری توصیه نمی‌شود",
      todayReason: (r) => "تخلیه پیش‌بینی‌شده " + fmt(r.depletion_before_irrigation_mm) + " میلی‌متر است؛ آستانه RAW برابر " + fmt(r.raw_mm) + " میلی‌متر است.",
      yes: "آبیاری",
      no: "عدم نیاز",
      low: "اطمینان پایین",
      medium: "اطمینان متوسط",
      missingRuntime: "ورودی دبی لازم است",
      source: (r) => "هواشناسی: " + r.weather.source + " · Kc: " + r.crop.kc_source + " · خاک: " + r.soil.source + " · وضعیت خاک: " + r.soil.state_source + (r.soil.theta_root_zone_estimate == null ? "" : " · رطوبت برآوردی میانگین ناحیه ریشه: " + fmt(r.soil.theta_root_zone_estimate, 3)) + " · دریافت: " + new Date(r.weather.retrieved_at).toLocaleString("fa-IR"),
      errors: "درخواست ناموفق بود. اتصال API را بررسی کن."
    },
    en: {
      ready: "Decision engine is available.",
      offline: "The engine is unavailable or waking up. Try again.",
      invalid: "Check the inputs. Soil, Kc and water-state values must be valid.",
      loading: "Fetching the forecast and calculating...",
      todayIrrigate: "Irrigation is recommended today",
      todayWait: "Irrigation is not recommended yet",
      todayReason: (r) => "Predicted depletion is " + fmt(r.depletion_before_irrigation_mm) + " mm; RAW threshold is " + fmt(r.raw_mm) + " mm.",
      yes: "Irrigate",
      no: "No irrigation",
      low: "Low confidence",
      medium: "Medium confidence",
      missingRuntime: "Flow inputs required",
      source: (r) => "Weather: " + r.weather.source + " · Kc: " + r.crop.kc_source + " · Soil: " + r.soil.source + " · State: " + r.soil.state_source + (r.soil.theta_root_zone_estimate == null ? "" : " · Estimated root-zone θv: " + fmt(r.soil.theta_root_zone_estimate, 3)) + " · Retrieved: " + new Date(r.weather.retrieved_at).toLocaleString("en-GB"),
      errors: "Request failed. Check the API connection."
    }
  };

  function fmt(value, digits = 1) {
    return new Intl.NumberFormat(language === "fa" ? "fa-IR" : "en-US", { maximumFractionDigits: digits }).format(value ?? 0);
  }

  function setLanguage(next) {
    language = next;
    document.documentElement.lang = next;
    document.documentElement.dir = next === "fa" ? "rtl" : "ltr";
    document.querySelectorAll("[data-fa][data-en]").forEach((el) => {
      el.textContent = el.getAttribute("data-" + next);
    });
    $("languageToggle").textContent = next === "fa" ? "EN" : "فا";
    if (latest) render(latest);
  }

  function setApiStatus(ok) {
    $("apiStatus").classList.toggle("online", ok);
    $("apiStatusText").textContent = ok ? messages[language].ready : messages[language].offline;
  }

  async function checkApi() {
    try {
      const response = await fetch(API_BASE + "/health");
      setApiStatus(response.ok);
    } catch (_) {
      setApiStatus(false);
    }
  }

  function toggleStateFields() {
    const mode = $("stateMode").value;
    const sensor = mode === "sensor";
    const profile = mode === "profile";
    $("sensorFields").hidden = !sensor;
    $("profileFields").hidden = !profile;
    $("measurementDateFields").hidden = !(sensor || profile);
    $("depletionFields").hidden = mode !== "depletion";
    $("initialDepletion").required = mode === "depletion";
    $("thetaVWC").required = sensor;
    $("measurementDepth").required = sensor;
    $("observationDate").required = sensor || profile;
  }

  function value(id) {
    const raw = $(id).value.trim();
    if (raw === "") throw new Error("missing");
    const number = Number(raw);
    if (!Number.isFinite(number)) throw new Error("invalid");
    return number;
  }

  function buildPayload() {
    const body = {
      latitude: value("latitude"),
      longitude: value("longitude"),
      forecast_days: value("forecastDays"),
      kc: value("kc"),
      kc_source: $("kcSource").value.trim(),
      kc_locally_validated: $("kcValidated").checked,
      theta_fc: value("thetaFC"),
      theta_wp: value("thetaWP"),
      soil_source: $("soilSource").value.trim(),
      root_depth_m: value("rootDepth"),
      depletion_fraction_p: value("depletionP"),
      farm_area_m2: value("area"),
      application_efficiency: value("efficiency") / 100,
      effective_rainfall_fraction: value("rainFraction") / 100,
      safety_margin_mm: value("safetyMargin")
    };
    const count = $("emitterCount").value.trim();
    const flow = $("emitterFlow").value.trim();
    if (count || flow) {
      if (!count || !flow) throw new Error("emitter-pair");
      body.emitter_count = Number(count);
      body.emitter_flow_lph = Number(flow);
    }
    const mode = $("stateMode").value;
    if (mode === "sensor") {
      body.theta_vwc = value("thetaVWC");
      body.soil_observation_date = $("observationDate").value;
      body.measurement_depth_cm = value("measurementDepth");
    } else if (mode === "profile") {
      body.soil_observation_date = $("observationDate").value;
      const readings = [];
      for (let index = 1; index <= 3; index += 1) {
        const depth = $("profileDepth" + index).value.trim();
        const theta = $("profileTheta" + index).value.trim();
        if (depth || theta) {
          if (!depth || !theta) throw new Error("profile-pair");
          readings.push({ depth_cm: Number(depth), theta_vwc: Number(theta) });
        }
      }
      if (readings.length < 2) throw new Error("profile-count");
      body.soil_profile_readings = readings;
    } else {
      body.initial_depletion_mm = value("initialDepletion");
    }
    return body;
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[char]));
  }

  function render(result) {
    latest = result;
    const today = result.decision.today;
    $("emptyState").hidden = true;
    $("resultContent").hidden = false;
    $("confidenceBadge").hidden = false;
    $("confidenceBadge").textContent = messages[language][result.decision.confidence] || result.decision.confidence;
    $("todayDecision").classList.toggle("needs-water", today.irrigate);
    $("todayLabel").textContent = today.date;
    $("todayStatus").textContent = today.irrigate ? messages[language].todayIrrigate : messages[language].todayWait;
    $("todayReason").textContent = messages[language].todayReason(today);
    $("tawValue").textContent = fmt(result.soil.taw_mm);
    $("rawValue").textContent = fmt(result.soil.raw_mm);
    $("volumeValue").textContent = fmt(today.gross_volume_liters);
    $("runtimeValue").textContent = today.runtime_hours == null ? "—" : fmt(today.runtime_hours, 2);
    $("runtimeUnit").textContent = today.runtime_hours == null ? messages[language].missingRuntime : (language === "fa" ? "ساعت" : "hours");

    const html = result.daily_plan.map((row) => {
      const decision = row.irrigate ? messages[language].yes : messages[language].no;
      const volume = row.gross_volume_liters == null ? "—" : fmt(row.gross_volume_liters, 0);
      const runtime = row.runtime_hours == null ? "—" : fmt(row.runtime_hours, 2);
      return "<tr><td>" + escapeHtml(row.date) + "</td>" +
        "<td>" + fmt(row.et0_mm) + "</td>" +
        "<td>" + fmt(row.etc_mm) + "</td>" +
        "<td>" + fmt(row.rainfall_mm) + "</td>" +
        "<td>" + fmt(row.depletion_before_irrigation_mm) + "</td>" +
        '<td><span class="decision-pill ' + (row.irrigate ? "yes" : "no") + '">' + decision + "</span></td>" +
        "<td>" + volume + "</td><td>" + runtime + "</td></tr>";
    }).join("");
    $("planRows").innerHTML = html;
    $("sourceLine").textContent = messages[language].source(result);
    $("warningList").innerHTML = [result.decision.confidence_note].concat(result.warnings).map((w) => "<li>" + escapeHtml(w) + "</li>").join("");
  }

  $("decisionForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("formError").textContent = "";
    $("submitButton").disabled = true;
    $("submitButton").classList.add("busy");
    $("submitButton").querySelector("span").textContent = messages[language].loading;
    try {
      const response = await fetch(API_BASE + "/v1/demo/forecast-plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload())
      });
      const result = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(result.detail)
          ? result.detail.map((item) => item.msg || JSON.stringify(item)).join("; ")
          : result.detail;
        throw new Error(detail || messages[language].errors);
      }
      render(result);
    } catch (error) {
      $("formError").textContent = ["missing", "invalid", "emitter-pair", "profile-pair", "profile-count"].includes(error.message)
        ? messages[language].invalid
        : error.message || messages[language].errors;
    } finally {
      $("submitButton").disabled = false;
      $("submitButton").classList.remove("busy");
      $("submitButton").querySelector("span").textContent = language === "fa" ? "محاسبه برنامه آبیاری" : "Generate irrigation plan";
    }
  });

  $("stateMode").addEventListener("change", toggleStateFields);
  $("languageToggle").addEventListener("click", () => setLanguage(language === "fa" ? "en" : "fa"));

  $("loadExample").addEventListener("click", () => {
    const sample = {
      latitude: 50.91549, longitude: 4.69538, forecastDays: 7, kc: 0.85,
      kcSource: "FAO crop table — witloof mid-season; not locally validated",
      thetaFC: 0.34, thetaWP: 0.0767, soilSource: "KU Leuven RDR field dataset, case C58157, 2023", rootDepth: 0.4, depletionP: 0.3,
      initialDepletion: 40, area: 1000, efficiency: 85, rainFraction: 80,
      safetyMargin: 0, emitterCount: 1000, emitterFlow: 8
    };
    Object.entries(sample).forEach(([id, val]) => { $(id).value = val; });
    $("stateMode").value = "depletion";
    $("kcValidated").checked = false;
    toggleStateFields();
    $("formError").textContent = language === "fa"
      ? "مثال پژوهشی: پارامترهای خاک و Kc از داده Herent/2023 هستند؛ تخلیه و مشخصات هیدرولیکی صرفاً برای نمایش وارد شده‌اند."
      : "Research example: soil and Kc parameters come from the Herent/2023 dataset; depletion and hydraulic inputs are illustrative only.";
  });

  $("observationDate").value = new Date().toISOString().slice(0, 10);
  toggleStateFields();
  setLanguage("fa");
  checkApi();
})();

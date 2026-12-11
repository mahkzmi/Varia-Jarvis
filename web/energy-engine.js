/* Published energy-equivalent coefficients for greenhouse cucumber production.
 * Source: Behroozeh et al. (2024), Frontiers in Sustainable Food Systems 8:1427530,
 * Table 1, DOI 10.3389/fsufs.2024.1427530.
 * Outputs are energy-accounting indicators, NOT DEA efficiency scores.
 */
(() => {
  "use strict";
  const COEFFICIENTS = Object.freeze({
    laborMale: 1.96, laborFemale: 1.57,
    gas: 49.5, gasoline: 56.31, diesel: 38.6,
    nitrogen: 66.14, phosphate: 12.44, potassium: 11.15,
    manure: 0.30, pesticide: 120, water: 1.02, electricity: 11.93,
    seed: 1, plastic: 158.2, cucumber: 0.8,
    machinery: Object.freeze({
      leveler: 4.703, bundFormerTractor: 2.063, bundFormerManual: 0.502,
      cultivator: 3.135, mbPlough: 2.508, diskHarrow: 7.336, sprayer: 0.502
    })
  });
  const INPUTS = Object.freeze([
    ["electricity","برق","kWh",COEFFICIENTS.electricity],
    ["water","آب آبیاری","m³",COEFFICIENTS.water],
    ["gasM3","گاز طبیعی","m³",COEFFICIENTS.gas],
    ["gasolineL","بنزین","L",COEFFICIENTS.gasoline],
    ["dieselL","گازوئیل","L",COEFFICIENTS.diesel],
    ["laborMaleH","نیروی کار مرد","h",COEFFICIENTS.laborMale],
    ["laborFemaleH","نیروی کار زن","h",COEFFICIENTS.laborFemale],
    ["nitrogenKg","ازت (N)","kg",COEFFICIENTS.nitrogen],
    ["phosphateKg","فسفات (P₂O₅)","kg",COEFFICIENTS.phosphate],
    ["potassiumKg","پتاس (K₂O)","kg",COEFFICIENTS.potassium],
    ["manureKg","کود دامی","kg",COEFFICIENTS.manure],
    ["pesticideKg","مواد شیمیایی/سموم","kg",COEFFICIENTS.pesticide],
    ["seedKg","بذر","kg",COEFFICIENTS.seed],
    ["plasticKg","پلاستیک","kg",COEFFICIENTS.plastic]
  ]);
  const MACHINERY = Object.freeze([
    ["levelerH","تسطیح‌کننده",COEFFICIENTS.machinery.leveler],
    ["bundTractorH","جوی‌ساز تراکتوری",COEFFICIENTS.machinery.bundFormerTractor],
    ["bundManualH","جوی‌ساز دستی",COEFFICIENTS.machinery.bundFormerManual],
    ["cultivatorH","کولتیواتور",COEFFICIENTS.machinery.cultivator],
    ["ploughH","گاوآهن",COEFFICIENTS.machinery.mbPlough],
    ["diskHarrowH","دیسک",COEFFICIENTS.machinery.diskHarrow],
    ["sprayerH","سمپاش",COEFFICIENTS.machinery.sprayer]
  ]);
  const number = (v, name) => {
    const n = Number(v ?? 0);
    if (!Number.isFinite(n) || n < 0) throw new Error(name + " باید عددی نامنفی باشد.");
    return n;
  };
  const KERMAN_REFERENCE = Object.freeze([
    {key:"fertilizers",label:"کودهای شیمیایی",inputs:["nitrogenKg","phosphateKg","potassiumKg"],mean:8747.1,sd:4501.3},
    {key:"labor",label:"نیروی انسانی",inputs:["laborMaleH","laborFemaleH"],mean:10287.2,sd:1002.3},
    {key:"chemicals",label:"مواد شیمیایی",inputs:["pesticideKg"],mean:9919,sd:1068.4},
    {key:"electricity",label:"برق",inputs:["electricity"],mean:239724,sd:16009.7},
    {key:"water",label:"آب آبیاری",inputs:["water"],mean:12466.2,sd:897.9},
    {key:"manure",label:"کود دامی",inputs:["manureKg"],mean:8530.9,sd:3895.3},
    {key:"fuel",label:"سوخت",inputs:["gasM3","gasolineL","dieselL"],mean:819739.1,sd:10117276},
    {key:"seed",label:"بذر",inputs:["seedKg"],mean:1.03,sd:0.2},
    {key:"machinery",label:"ماشین‌آلات",inputs:["levelerH","bundTractorH","bundManualH","cultivatorH","ploughH","diskHarrowH","sprayerH"],mean:123.6,sd:34.6},
    {key:"plastic",label:"پلاستیک",inputs:["plasticKg"],mean:765299.5,sd:124273.8}
  ]);
  function calculateEnergy(input) {
    const areaM2 = number(input.area, "مساحت");
    const productionKg = number(input.production, "تولید قابل‌فروش");
    if (areaM2 <= 0 || productionKg <= 0) throw new Error("مساحت و تولید باید بزرگ‌تر از صفر باشند.");
    const areaHa = areaM2 / 10000;
    const entries = [];
    for (const [key,label,unit,factor] of INPUTS) {
      if (input[key] === undefined || input[key] === null || input[key] === "") throw new Error("مقدار «" + label + "» ثبت نشده است؛ اگر مصرف صفر است عدد ۰ وارد کن.");
      const quantity = number(input[key], label);
      entries.push({key,label,unit,quantity,coefficient_mj_per_unit:factor,energy_mj:quantity*factor});
    }
    for (const [key,label,factor] of MACHINERY) {
      if (input[key] === undefined || input[key] === null || input[key] === "") throw new Error("مقدار «" + label + "» ثبت نشده است؛ اگر مصرف صفر است عدد ۰ وارد کن.");
      const quantity = number(input[key], label);
      entries.push({key,label,unit:"h",quantity,coefficient_mj_per_unit:factor,energy_mj:quantity*factor});
    }
    const inputEnergyMJ = entries.reduce((sum,row)=>sum+row.energy_mj,0);
    const outputEnergyMJ = productionKg * COEFFICIENTS.cucumber;
    if (inputEnergyMJ <= 0) throw new Error("برای محاسبه شاخص انرژی، حداقل یک نهاده با مصرف مثبت لازم است.");
    const perHa = entries.map(row=>({...row,energy_mj_ha:row.energy_mj/areaHa,share_pct:row.energy_mj/inputEnergyMJ*100}));
    const sorted = [...perHa].sort((a,b)=>b.energy_mj-a.energy_mj);
    const kermanCucumber = input.crop === "خیار" && /کرمان|جیرفت|کهنوج|عنبرآباد|قلعه.?گنج|kerman|jiroft/i.test(String(input.location || ""));
    const valueByKey = Object.fromEntries(perHa.map(row=>[row.key,row.energy_mj_ha]));
    const referenceComparison = kermanCucumber ? KERMAN_REFERENCE.map(ref=>{
      const observed = ref.inputs.reduce((sum,key)=>sum+(valueByKey[key]||0),0);
      const fuelComparable = ref.key !== "fuel";
      return {key:ref.key,label:ref.label,observed_mj_ha:fuelComparable?observed:null,reference_mean_mj_ha:ref.mean,
        reference_sd_mj_ha:ref.sd,z_score:fuelComparable?(observed-ref.mean)/ref.sd:null,
        comparison_available:fuelComparable,
        interpretation:"مقایسه توصیفی با میانگین نمونه پژوهش؛ نه هدف بهینه یا حکم کارایی."};
    }) : [];
    return {
      method:"Energy input-output accounting using published energy equivalents",
      method_code:"KERMAN_CUCUMBER_ENERGY_EQUIVALENTS_V1",
      source:{authors:"Behroozeh et al.",year:2024,journal:"Frontiers in Sustainable Food Systems",volume:8,article:"1427530",doi:"10.3389/fsufs.2024.1427530",table:"Table 1"},
      area_ha:areaHa,
      input_energy_mj:inputEnergyMJ,
      input_energy_mj_ha:inputEnergyMJ/areaHa,
      output_energy_mj:outputEnergyMJ,
      output_energy_mj_ha:outputEnergyMJ/areaHa,
      energy_use_efficiency:outputEnergyMJ/inputEnergyMJ,
      specific_energy_mj_per_kg:inputEnergyMJ/productionKg,
      energy_productivity_kg_per_mj:productionKg/inputEnergyMJ,
      net_energy_mj:outputEnergyMJ-inputEnergyMJ,
      input_breakdown:perHa, energy_breakdown:perHa,
      dominant_inputs:sorted.filter(x=>x.energy_mj>0).slice(0,5),
      reference_comparison:referenceComparison,
      reference_scope:kermanCucumber?"مطالعه خیار گلخانه‌ای استان کرمان، فصل ۲۰۲۰–۲۰۲۱، n=356؛ جدول ۶، میانگین ± انحراف معیار.":"برای مقایسه پژوهشی، محصول باید خیار و موقعیت در محدوده استان کرمان باشد.",
      warnings:[
        "این نسبت، شاخص حسابداری انرژی (انرژی خروجی محصول ÷ انرژی ورودی نهاده‌ها) است و امتیاز DEA یا نمره کارایی فنی نیست.",
        "ضرایب انرژی نهاده‌های کشاورزی از جدول ۱ مقاله مرجع گرفته شده‌اند؛ ضریب گازوئیل ۳۸٫۶ MJ/L از گزارش National Centre for Engineering in Agriculture (NEC1101) گرفته شده است و با جدول ۱ مقاله کرمان یکی نیست.",
        "انرژی نهاده‌ها فقط به اندازه اقلام واردشده پوشش داده می‌شود. مقدار صفر به معنی مصرف صفر است؛ اگر داده‌ای ندارید، آن را صفر وارد نکنید و تحلیل را ناقص تلقی کنید.",
        "مقایسه توصیفی دسته‌ای با میانگین و انحراف معیار جدول ۶ فقط برای خیار گلخانه‌ای استان کرمان ارائه می‌شود؛ ردیف سوخت به‌دلیل منتشر نشدن ترکیب نوع سوخت مقایسه نمی‌شود. این مقایسه هدف بهینه یا امتیاز DEA نیست."
      ]
    };
  }
  window.VariaEnergy = Object.freeze({COEFFICIENTS,INPUTS,MACHINERY,calculateEnergy});
})();

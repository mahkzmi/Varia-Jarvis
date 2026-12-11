(() => {
  "use strict";
  const STORE = "varia.greenhouse.assessments.v1";
  const $ = (s, root=document) => root.querySelector(s);
  const $$ = (s, root=document) => [...root.querySelectorAll(s)];
  const nf = new Intl.NumberFormat("fa-IR", {maximumFractionDigits:2});
  const money = n => nf.format(Math.round(Number(n)||0)) + " تومان";
  const num = n => nf.format(Number(n)||0);
  const round = (n,d=2) => Number.isFinite(n) ? Number(n.toFixed(d)) : null;
  let activeRecord = null;
  let toastTimer;
  const sample = {
    farmName:"گلخانه آموزشی خیار", location:"جیرفت، کرمان", crop:"خیار", area:1000, days:120, period:"سناریوی آموزشی با داده فرضی",
    production:28000, water:3200, electricity:4200, gasM3:1000, gasolineL:0, dieselL:0,
    laborMaleH:600, laborFemaleH:400, nitrogenKg:30, phosphateKg:15, potassiumKg:25,
    manureKg:0, pesticideKg:2, seedKg:0.5, plasticKg:50,
    levelerH:0, bundTractorH:0, bundManualH:0, cultivatorH:0, ploughH:0, diskHarrowH:0, sprayerH:8,
    salePrice:30000, waterPrice:0, electricityPrice:0, fuelCost:0,
    fertilizerCost:0, laborCost:0, otherCost:0,
    targetWater:null, targetEnergy:null, targetYield:null, isDemo:true
  };
  function readRecords(){try{const keys=[...window.VariaEnergy.INPUTS.map(x=>x[0]),...window.VariaEnergy.MACHINERY.map(x=>x[0])];return JSON.parse(localStorage.getItem(STORE)||"[]").filter(x=>x&&x.id&&x.inputs&&keys.every(k=>Object.prototype.hasOwnProperty.call(x.inputs,k)))}catch{return []}}
  function writeRecords(items){try{localStorage.setItem(STORE,JSON.stringify(items));return true}catch{return false}}
  function toast(message){const el=$("#toast");el.textContent=message;el.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove("show"),2600)}
  function showPage(name){
    $$(".page").forEach(p=>{const on=p.id==="page-"+name;p.classList.toggle("active",on);p.hidden=!on});
    $$(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.page===name));
    const titles={dashboard:"نمای کلی",assessment:"تحلیل جدید",records:"تحلیل‌های ذخیره‌شده",method:"روش و محدودیت‌ها"};
    $("#pageTitle").textContent=titles[name]||"نمای کلی";
    $("#sidebar").classList.remove("open");
    window.scrollTo({top:0,behavior:"smooth"});
    if(name==="records")renderRecords();
  }
  function parseForm(form){
    const fd=new FormData(form), raw=Object.fromEntries(fd.entries());
    const required=["area","days","production","water","electricity","gasM3","gasolineL","dieselL","laborMaleH","laborFemaleH","nitrogenKg","phosphateKg","potassiumKg","manureKg","pesticideKg","seedKg","plasticKg","levelerH","bundTractorH","bundManualH","cultivatorH","ploughH","diskHarrowH","sprayerH","salePrice"];
    const data={...raw};
    for(const k of required){data[k]=Number(raw[k]);if(!Number.isFinite(data[k])||data[k]<0)throw new Error("لطفاً همه مقادیر مصرف را با عدد معتبر و نامنفی وارد کن؛ برای مصرف صفر عدد ۰ بگذار.");}
    for(const k of ["waterPrice","electricityPrice","fuelCost","fertilizerCost","laborCost","otherCost"]){data[k]=Number(raw[k]||0);if(!Number.isFinite(data[k])||data[k]<0)throw new Error("مقادیر هزینه باید عددی و نامنفی باشند.");}
    for(const k of ["targetWater","targetEnergy","targetYield"]){data[k]=raw[k]===""?null:Number(raw[k]);if(data[k]!==null&&(!Number.isFinite(data[k])||data[k]<=0))throw new Error("هدف‌های مقایسه‌ای باید بزرگ‌تر از صفر باشند.");}
    if(!data.farmName?.trim()||!data.location?.trim())throw new Error("نام گلخانه و موقعیت را وارد کن.");
    if(data.area<=0||data.days<=0||data.production<=0||data.salePrice<0)throw new Error("مساحت، مدت و تولید باید مثبت باشند.");
    data.isDemo=false;return data;
  }
  function calculate(d){
    const energy=window.VariaEnergy.calculateEnergy(d);
    const revenue=d.production*d.salePrice;
    const costs={water:d.water*d.waterPrice,electricity:d.electricity*d.electricityPrice,fuel:d.fuelCost,fertilizer:d.fertilizerCost,labor:d.laborCost,other:d.otherCost};
    const totalCost=Object.values(costs).reduce((a,b)=>a+b,0);
    const waterProductivity=d.water>0?d.production/d.water:null;
    const energyIntensity=energy.specific_energy_mj_per_kg;
    const yieldPerArea=d.production/d.area;
    const completeness=100;
    return {energy,energyInputMJ:energy.input_energy_mj,energyOutputMJ:energy.output_energy_mj,
      energyEfficiency:energy.energy_use_efficiency,energyIntensity,energyProductivity:energy.energy_productivity_kg_per_mj,
      revenue,costs,totalCost,grossMargin:revenue-totalCost,costPerKg:totalCost/d.production,
      marginPerKg:(revenue-totalCost)/d.production,waterProductivity,yieldPerArea,completeness};
  }
  function status(actual,target,lowerIsBetter=false){
    if(target===null||actual===null)return {label:"هدف ثبت نشده",kind:"neutral"};
    const ok=lowerIsBetter?actual<=target:actual>=target;
    return {label:ok?"در محدوده هدف واردشده":"نیازمند بررسی نسبت به هدف",kind:ok?"good":"warn"};
  }
  function insightCards(d,c){
    const items=[];
    const w=status(c.waterProductivity,d.targetWater,false);
    const e=status(c.energyIntensity,d.targetEnergy,true);
    const y=status(c.yieldPerArea,d.targetYield,false);
    items.push({tag:w.label,kind:w.kind,title:"بهره‌وری آب",text:d.targetWater===null?"برای این شاخص هنوز هدف مقایسه‌ای وارد نشده است. در دوره بعد، مصرف آب و تولید را با همین تعریف ثبت کن.":w.kind==="good"?"بهره‌وری آب به هدف ثبت‌شده رسیده است؛ روش اندازه‌گیری و دوره زمانی را ثابت نگه دار.":"بهره‌وری آب پایین‌تر از هدف ثبت‌شده است؛ ابتدا صحت کنتور، تلفات شبکه و تناسب آب مصرفی با سطح زیرکشت را بررسی کن."});
    items.push({tag:"حسابداری انرژی",kind:"neutral",title:"بهره‌وری انرژی "+num(c.energyEfficiency),text:"نسبت انرژی معادل محصول برداشت‌شده به مجموع انرژی نهاده‌های ثبت‌شده است. این شاخص با امتیاز DEA مقاله یکسان نیست؛ فهرست نهاده‌های ثبت‌شده را در گزارش بررسی کن."});
    items.push({tag:y.label,kind:y.kind,title:"عملکرد در واحد سطح",text:d.targetYield===null?"بدون هدف هم‌شرایط، عملکرد سطح به‌تنهایی قابل رتبه‌بندی نیست. رقم، تراکم بوته، فصل و طول دوره را ثبت کن.":y.kind==="good"?"عملکرد سطح به حداقل هدف واردشده رسیده است؛ کیفیت محصول و هزینه برداشت را هم در نظر بگیر.":"عملکرد سطح از حداقل هدف پایین‌تر است؛ تراکم، طول دوره، کیفیت نشا، تنش‌ها و سهم محصول غیرقابل‌فروش را بررسی کن."});
    if(c.grossMargin<0)items.push({tag:"هشدار اقتصادی",kind:"warn",title:"حاشیه ناخالص منفی",text:"درآمد ثبت‌شده از هزینه‌های متغیر واردشده کمتر است. قیمت فروش، افت محصول و کامل بودن هزینه‌ها را بازبینی کن."});
    else items.push({tag:"برآورد اقتصادی",kind:"good",title:"هزینه به‌ازای محصول",text:"هزینه‌های ثبت‌شده به ازای هر کیلوگرم محاسبه شده‌اند؛ هزینه‌های ثابت و موارد ثبت‌نشده هنوز در این برآورد نیستند."});
    if(c.completeness<100)items.push({tag:"کیفیت داده",kind:"neutral",title:"تکمیل اطلاعات",text:"بخشی از اطلاعات پایه ثبت نشده است؛ پیش از مقایسه دوره‌ها، واحدها و پوشش داده‌ها را یکسان کن."});
    return items;
  }
  function renderRecord(record){
    activeRecord=record;
    const d=record.inputs,c=calculate(d);
    $("#dashboardEmpty").hidden=true;$("#dashboardResults").hidden=false;
    $("#sampleWarning").hidden=!d.isDemo;
    $("#currentFarmName").textContent=d.farmName;
    $("#currentFarmMeta").textContent=[d.crop,d.location,d.period||("دوره "+num(d.days)+" روزه")].join(" · ");
    $("#kpiYield").textContent=num(c.yieldPerArea);
    $("#kpiWater").textContent=c.waterProductivity===null?"—":num(c.waterProductivity);
    $("#kpiEnergy").textContent=num(c.energyEfficiency);
    $("#kpiMargin").textContent=compactMoney(c.grossMargin);
    $("#grossMarginLarge").textContent=money(c.grossMargin);
    $("#marginPerKg").textContent="حاشیه ناخالص به ازای هر کیلوگرم: "+money(c.marginPerKg);
    const resource=c.energy.energy_breakdown.filter(x=>x.energy_mj>0).sort((a,b)=>b.energy_mj-a.energy_mj).map(x=>[x.label,num(x.energy_mj)+" MJ · "+num(x.energy_mj_ha)+" MJ/ha · "+num(x.share_pct)+"%"]);resource.unshift(["انرژی ویژه",num(c.energyIntensity)+" MJ/kg محصول"]);resource.unshift(["انرژی خالص",num(c.energy.net_energy_mj)+" MJ"]);resource.unshift(["انرژی خروجی محصول",num(c.energy.output_energy_mj)+" MJ"]);resource.unshift(["کل انرژی ورودی",num(c.energy.input_energy_mj)+" MJ · "+num(c.energy.input_energy_mj_ha)+" MJ/ha"]);resource.unshift(["بهره‌وری انرژی",num(c.energyEfficiency)+" MJ خروجی / MJ ورودی"]);if(c.energy.reference_comparison.length){resource.push(["مرجع پژوهشی کرمان","میانگین ± انحراف معیار نمونه ۳۵۶ گلخانه · MJ/ha"]);c.energy.reference_comparison.forEach(x=>{const diff=x.comparison_available?(x.z_score>=0?"+":"")+num(x.z_score)+" SD":"قابل‌مقایسه نیست (ترکیب سوخت مرجع نامشخص است)";const actual=x.comparison_available?num(x.observed_mj_ha)+" در برابر ":"مرجع: ";resource.push(["مقایسه "+x.label,actual+num(x.reference_mean_mj_ha)+" ± "+num(x.reference_sd_mj_ha)+" MJ/ha · "+diff])})}
    $("#resourceList").innerHTML=resource.map(([name,value])=>'<div class="resource-row"><span class="resource-name">'+name+'</span><strong class="resource-value">'+value+'</strong></div>').join("");
    const rows=[["درآمد فروش",c.revenue],["هزینه آب",c.costs.water],["هزینه برق",c.costs.electricity],["هزینه سوخت",c.costs.fuel],["کود و نهاده",c.costs.fertilizer],["نیروی انسانی",c.costs.labor],["سایر هزینه‌ها",c.costs.other],["مجموع هزینه ثبت‌شده",c.totalCost]];
    $("#economicsList").innerHTML=rows.map(([label,value],i)=>'<div class="economics-row '+(i===7?"total":"")+'"><span>'+label+'</span><strong>'+money(value)+'</strong></div>').join("");
    $("#insightsList").innerHTML=insightCards(d,c).map(x=>'<article class="insight-item '+x.kind+'"><span class="insight-tag">'+x.tag+'</span><strong>'+x.title+'</strong><p>'+x.text+'</p></article>').join("");
    $("#analysisTimestamp").textContent="ثبت شده: "+new Date(record.createdAt).toLocaleString("fa-IR");
    $("#dashboardBadge").textContent=d.isDemo?"سناریوی آموزشی": "آخرین تحلیل ذخیره‌شده";
  }
  function compactMoney(n){const a=Math.abs(n);if(a>=1e9)return (n/1e9).toLocaleString("fa-IR",{maximumFractionDigits:2})+" میلیارد";if(a>=1e6)return (n/1e6).toLocaleString("fa-IR",{maximumFractionDigits:1})+" میلیون";return money(n)}
  function loadDemo(){
    const record={id:"demo-"+Date.now(),createdAt:new Date().toISOString(),inputs:{...sample}};
    renderRecord(record);showPage("dashboard");toast("سناریوی آموزشی بارگذاری شد؛ داده‌ها فرضی‌اند.");
  }
  function formFill(data){
    const form=$("#assessmentForm");
    Object.entries(data).forEach(([k,v])=>{const el=form.elements.namedItem(k);if(el)el.value=v??""});
    showPage("assessment");
  }
  function saveAnalysis(data){
    const record={id:crypto.randomUUID?crypto.randomUUID():String(Date.now()),createdAt:new Date().toISOString(),inputs:data};
    const all=readRecords();all.unshift(record);
    if(!writeRecords(all.slice(0,100)))toast("ذخیره‌سازی مرورگر در دسترس نیست؛ گزارش را دریافت کن.");
    renderRecord(record);showPage("dashboard");toast("تحلیل محاسبه و در همین مرورگر ذخیره شد.");
  }
  function renderRecords(){
    const records=readRecords();$("#recordCount").textContent=num(records.length)+" مورد";
    if(!records.length){$("#recordsList").innerHTML='<div class="record-empty">هنوز تحلیلی ذخیره نشده است.</div>';return}
    $("#recordsList").innerHTML=records.map(r=>{const c=calculate(r.inputs);return '<div class="record-row"><div><strong>'+escapeHtml(r.inputs.farmName)+'</strong><small>'+escapeHtml(r.inputs.crop)+' · '+escapeHtml(r.inputs.location)+' · '+new Date(r.createdAt).toLocaleDateString("fa-IR")+'</small></div><div class="record-metric">عملکرد سطح<br><b>'+num(c.yieldPerArea)+' kg/m²</b></div><div class="record-metric">بهره‌وری آب<br><b>'+(c.waterProductivity===null?"—":num(c.waterProductivity))+' kg/m³</b></div><div class="record-actions"><button data-open="'+r.id+'">مشاهده</button><button data-delete="'+r.id+'">حذف</button></div></div>'}).join("");
  }
  function escapeHtml(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
  function downloadJson(){
    if(!activeRecord)return;const calc=calculate(activeRecord.inputs);const blob=new Blob([JSON.stringify({product:"VariaJarvis Greenhouse Intelligence",record:activeRecord,calculated:calc,scientific_energy_accounting:calc.energy,notes:"User-entered values. Demo data, if present, is synthetic. Not a validated agronomic recommendation."},null,2)],{type:"application/json"});
    downloadBlob(blob,"variajarvis-greenhouse-analysis.json");
  }
  function downloadBlob(blob,name){const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;a.click();URL.revokeObjectURL(url)}
  function exportRecord(id){const r=readRecords().find(x=>x.id===id);if(!r)return;activeRecord=r;downloadJson()}
  function init(){
    $$("[data-page]").forEach(b=>b.addEventListener("click",()=>showPage(b.dataset.page)));
    $("#menuToggle").addEventListener("click",()=>$("#sidebar").classList.toggle("open"));
    $("#loadDemo").addEventListener("click",loadDemo);$("#loadDemoEmpty").addEventListener("click",loadDemo);$("#fillSample").addEventListener("click",()=>formFill(sample));
    $("#assessmentForm").addEventListener("submit",e=>{e.preventDefault();try{saveAnalysis(parseForm(e.currentTarget))}catch(err){toast(err.message||"اطلاعات واردشده معتبر نیست.")}});
    $("#printCurrent").addEventListener("click",()=>window.print());
    $("#downloadCurrent").addEventListener("click",downloadJson);
    $("#viewMethod").addEventListener("click",()=>showPage("method"));
    $("#recordsList").addEventListener("click",e=>{const open=e.target.closest("[data-open]"),del=e.target.closest("[data-delete]");if(open){const r=readRecords().find(x=>x.id===open.dataset.open);if(r){renderRecord(r);showPage("dashboard")}}if(del){const id=del.dataset.delete;writeRecords(readRecords().filter(x=>x.id!==id));renderRecords();toast("تحلیل حذف شد.")}});
    $("#dashboardBadge").addEventListener("click",()=>showPage("records"));
    let stored=[];try{stored=JSON.parse(localStorage.getItem(STORE)||"[]")}catch{}const records=readRecords();if(stored.length>records.length)toast("تحلیل‌های نسخه قبلی با روش جدید قابل محاسبه نیستند؛ داده‌های قدیمی حذف نشده‌اند.");if(records.length){renderRecord(records[0])}
    else{$("#dashboardEmpty").hidden=false;$("#dashboardResults").hidden=true;$("#dashboardBadge").textContent="هنوز تحلیلی ثبت نشده"}
  }
  document.addEventListener("DOMContentLoaded",init);
})();
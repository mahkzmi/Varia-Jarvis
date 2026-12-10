(() => {
  let lang="en", report=null;
  const $=id=>document.getElementById(id);
  const fmt=(v,d=3)=>v==null?"—":new Intl.NumberFormat(lang==="fa"?"fa-IR":"en-US",{maximumFractionDigits:d}).format(v);
  const pct=(v)=>v==null?"—":(v>0?"+":"")+fmt(v,1)+"%";
  const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  function setLang(next){
    lang=next;document.documentElement.lang=next;document.documentElement.dir=next==="fa"?"rtl":"ltr";
    document.querySelectorAll("[data-fa][data-en]").forEach(el=>el.textContent=el.getAttribute("data-"+next));
    $("lang").textContent=next==="fa"?"EN":"فا";
    if(report)render(report);
  }
  function render(r){
    report=r;
    const o=r.overall||{}, median=o.median_mae_improvement_vs_persistence_percent;
    $("cycles").textContent=fmt(o.case_cycles_evaluated,0);
    $("pairs").textContent=fmt(o.total_one_day_pairs,0);
    $("better").textContent=fmt(o.cycles_beating_persistence_mae,0)+" / "+fmt(o.case_cycles_evaluated,0);
    $("improvement").textContent=pct(median);
    $("caseCount").textContent=fmt((r.case_cycles||[]).length,0)+" "+(lang==="fa"?"چرخه":"cycles");
    const validated=median!=null&&median>0&&(o.cycles_beating_persistence_mae/o.case_cycles_evaluated)>=.5;
    $("validationStatus").classList.toggle("positive",validated);
    $("validationStatus").classList.toggle("caution",!validated);
    $("statusTitle").textContent=validated
      ?(lang==="fa"?"شواهد اولیه بهبود نسبت به خط مبنا":"Initial evidence of improvement over baseline")
      :(lang==="fa"?"برتری پیش‌بینی هنوز اثبات نشده":"Predictive superiority not yet established");
    $("statusDescription").textContent=validated
      ?(lang==="fa"?"در حداقل نیمی از چرخه‌ها و در میانه نتایج، MAE از خط مبنا کمتر است؛ اعتبارسنجی مزرعه‌ای آینده همچنان لازم است.":"Median MAE improves and at least half the crop cycles beat the baseline; prospective field validation is still required.")
      :(lang==="fa"?"مدل در این مجموعه‌داده به‌طور پایدار از persistence بهتر نیست. این نتیجه را پنهان نمی‌کنیم؛ برای نسخه بعدی باید مدل خاک، تبخیر سطحی و هندسه خیس‌شدگی اصلاح شود.":"The model does not consistently outperform persistence on this dataset. We report this openly; the next version needs better soil, surface-evaporation and wetting-geometry physics.");
    $("statusMark").textContent=validated?"✓":"!";
    const rows=(r.case_cycles||[]).slice().sort((a,b)=>a.year-b.year||String(a.sensor).localeCompare(String(b.sensor)));
    $("caseRows").innerHTML=rows.length?rows.map(x=>{
      const imp=x.mae_improvement_vs_persistence_percent;
      const rec=x.irrigation_action_agreement?.recall;
      return "<tr><td>"+esc(x.year)+"</td><td>"+esc(x.crop)+"</td><td>"+esc(x.location)+"</td><td>"+esc(x.irrigation_method)+"</td><td>"+fmt(x.evaluated_one_day_pairs,0)+"</td><td>"+fmt(x.variajarvis.mae_m3_m3)+"</td><td>"+fmt(x.persistence_baseline.mae_m3_m3)+"</td><td class='"+(imp>0?"good":"bad")+"'>"+pct(imp)+"</td><td>"+fmt(x.variajarvis.r2,2)+"</td><td>"+(rec==null?"—":fmt(rec*100,0)+"%")+"</td></tr>";
    }).join(""):"<tr><td colspan='10'>"+(lang==="fa"?"هیچ چرخه‌ای با داده کافی ارزیابی نشد.":"No crop cycles met the data sufficiency threshold.")+"</td></tr>";
    $("limitations").innerHTML=(r.limitations||[]).map(x=>"<li>"+esc(x)+"</li>").join("");
    $("dataStatus").textContent=lang==="fa"?"نتایج مستقل بارگذاری شد":"Independent results loaded";
  }
  async function load(){
    try{
      const response=await fetch("results_full.json",{cache:"no-store"});
      if(!response.ok)throw new Error("results file missing");
      render(await response.json());
    }catch(e){
      $("dataStatus").textContent=lang==="fa"?"اجرای پژوهش کامل نشده یا فایل نتیجه موجود نیست":"Research run incomplete or results file unavailable";
      $("statusTitle").textContent=lang==="fa"?"نتیجه هنوز آماده نیست":"Results not ready";
      $("statusDescription").textContent=String(e.message||e);
    }
  }
  $("lang").addEventListener("click",()=>setLang(lang==="en"?"fa":"en"));
  setLang("en");load();
})();

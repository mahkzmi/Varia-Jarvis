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
    const o=r.overall||{}, median=o.median_mae_improvement_vs_persistence_percent, pooled=o.pooled_mae_improvement_vs_persistence_percent, action=o.aggregate_irrigation_decision||{}, g=r.gravimetric_two_layer_validation||{}, gd=g.default_test||{}, gc=g.calibrated_test||{};
    $("cycles").textContent=fmt(o.case_cycles_evaluated,0);
    $("pairs").textContent=fmt(o.total_one_day_pairs,0);
    $("better").textContent=fmt(o.cycles_beating_persistence_mae,0)+" / "+fmt(o.case_cycles_evaluated,0);
    $("improvement").textContent=pct(pooled);
    $("decisionScore").textContent=(action.precision==null?"—":fmt(action.precision*100,1)+"%")+" / "+(action.recall==null?"—":fmt(action.recall*100,1)+"%");
    $("gravTrain").textContent=fmt(g.train_intervals,0);
    $("gravTest").textContent=fmt(g.test_intervals,0);
    $("gravTestCount").textContent=fmt(g.test_intervals,0)+" "+(lang==="fa"?"بازه آزمون":"held-out intervals");
    $("gravDefaultImprove").textContent=pct(gd.mae_improvement_vs_persistence_percent);
    $("gravCalibratedImprove").textContent=pct(gc.mae_improvement_vs_persistence_percent);
    const gravRows=[];
    const addGravRow=(label,model,base)=>{
      if(!model||!base)return;
      const change=base.mae_m3_m3?((base.mae_m3_m3-model.mae_m3_m3)/base.mae_m3_m3*100):null;
      gravRows.push("<tr><td>"+label+"</td><td>"+fmt(model.mae_m3_m3)+"</td><td>"+fmt(model.rmse_m3_m3)+"</td><td>"+fmt(base.mae_m3_m3)+"</td><td class='"+(change>0?"good":"bad")+"'>"+pct(change)+"</td></tr>");
    };
    addGravRow(lang==="fa"?"پیش‌فرض · ترکیبی":"Default · combined",gd.combined,gd.persistence_baseline);
    addGravRow(lang==="fa"?"پیش‌فرض · ۰–۳۰ cm":"Default · 0–30 cm",gd.layer_0_30?.model,gd.layer_0_30?.persistence);
    addGravRow(lang==="fa"?"پیش‌فرض · ۳۰–۶۰ cm":"Default · 30–60 cm",gd.layer_30_60?.model,gd.layer_30_60?.persistence);
    addGravRow(lang==="fa"?"کالیبره · ترکیبی":"Calibrated · combined",gc.combined,gc.persistence_baseline);
    addGravRow(lang==="fa"?"کالیبره · ۰–۳۰ cm":"Calibrated · 0–30 cm",gc.layer_0_30?.model,gc.layer_0_30?.persistence);
    addGravRow(lang==="fa"?"کالیبره · ۳۰–۶۰ cm":"Calibrated · 30–60 cm",gc.layer_30_60?.model,gc.layer_30_60?.persistence);
    $("gravRows").innerHTML=gravRows.length?gravRows.join(""):"<tr><td colspan='5'>"+(lang==="fa"?"داده کافی موجود نیست":"Insufficient data")+"</td></tr>";
    $("caseCount").textContent=fmt((r.case_cycles||[]).length,0)+" "+(lang==="fa"?"چرخه":"cycles");
    const validated=pooled!=null&&pooled>0&&o.case_cycles_evaluated>0&&(o.cycles_beating_persistence_mae/o.case_cycles_evaluated)>=.5;
    $("validationStatus").classList.toggle("positive",validated);
    $("validationStatus").classList.toggle("caution",!validated);
    $("statusTitle").textContent=validated
      ?(lang==="fa"?"شواهد اولیه بهبود؛ هنوز نیازمند پایلوت":"Initial improvement evidence; pilot still required")
      :(lang==="fa"?"هنوز برای تصمیم عملیاتی اعتبارسنجی نشده":"Not yet validated for operational decisions");
    $("statusDescription").textContent=validated
      ?(lang==="fa"?"MAE تجمیعی از persistence بهتر است و حداقل نیمی از چرخه‌ها نیز بهبود دارند؛ بااین‌حال پایلوت آینده همچنان لازم است.":"Pooled MAE beats persistence and at least half the crop cycles improve; prospective field validation is still required.")
      :(lang==="fa"?"MAE تجمیعی "+pct(pooled)+" نسبت به persistence است؛ "+fmt(o.cycles_beating_persistence_mae,0)+" از "+fmt(o.case_cycles_evaluated,0)+" چرخه به‌صورت جداگانه بهترند، اما دقت تصمیم آبیاری "+(action.precision==null?"—":fmt(action.precision*100,1)+"%")+" است. مدل هنوز برای توصیه عملیاتی قابل اتکا نیست.":"Pooled MAE change is "+pct(pooled)+" vs persistence. "+fmt(o.cycles_beating_persistence_mae,0)+" of "+fmt(o.case_cycles_evaluated,0)+" cycles improve individually, but irrigation-decision precision is "+(action.precision==null?"—":fmt(action.precision*100,1)+"%")+". The model is not yet reliable for operational recommendations.");
    $("statusMark").textContent=validated?"✓":"!";
    const rows=(r.case_cycles||[]).slice().sort((a,b)=>a.year-b.year||String(a.sensor).localeCompare(String(b.sensor)));
    $("caseRows").innerHTML=rows.length?rows.map(x=>{
      const imp=x.mae_improvement_vs_persistence_percent;
      const prec=x.irrigation_action_agreement?.precision, rec=x.irrigation_action_agreement?.recall;
      const pr=(prec==null?"—":fmt(prec*100,0)+"%")+" / "+(rec==null?"—":fmt(rec*100,0)+"%");
      return "<tr><td>"+esc(x.year)+"</td><td>"+esc(x.crop)+"</td><td>"+esc(x.location)+"</td><td>"+esc(x.irrigation_method)+"</td><td>"+fmt(x.evaluated_one_day_pairs,0)+"</td><td>"+fmt(x.variajarvis.mae_m3_m3)+"</td><td>"+fmt(x.persistence_baseline.mae_m3_m3)+"</td><td class='"+(imp>0?"good":"bad")+"'>"+pct(imp)+"</td><td>"+fmt(x.variajarvis.r2,2)+"</td><td>"+pr+"</td></tr>";
    }).join(""):"<tr><td colspan='10'>"+(lang==="fa"?"هیچ چرخه‌ای با داده کافی ارزیابی نشد.":"No crop cycles met the data sufficiency threshold.")+"</td></tr>";
    $("limitations").innerHTML=[...(r.limitations||[]),...(g.limitations||[])].map(x=>"<li>"+esc(x)+"</li>").join("");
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

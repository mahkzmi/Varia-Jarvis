(() => {
  "use strict";
  const SUPABASE_URL = "https://vnqcvabaygrtneclayzo.supabase.co";
  const SUPABASE_KEY = "sb_publishable_jC30HZB6rfeDi3-iQAhmpg_7PaX03Tz";
  const TABLE = "greenhouse_assessments";
  let client, currentUser = null, records = [];
  let resolveReady;
  const ready = new Promise(resolve => { resolveReady = resolve; });

  function mountAuth() {
    if (document.getElementById("authGate")) return;
    const gate = document.createElement("div");
    gate.id = "authGate";
    gate.className = "auth-gate";
    gate.innerHTML = `
      <section class="auth-card" role="dialog" aria-modal="true" aria-labelledby="authTitle">
        <div class="auth-brand"><span class="brand-mark">V</span><div><strong>Varia<span>Jarvis</span></strong><small>GREENHOUSE INTELLIGENCE</small></div></div>
        <div class="auth-kicker">SECURE WORKSPACE</div>
        <h1 id="authTitle">فضای کاری گلخانه</h1>
        <p class="auth-copy">برای ذخیره امن تحلیل‌ها و دسترسی به سوابق خود وارد حساب شوید.</p>
        <form id="authForm">
          <label class="auth-field">ایمیل<input id="authEmail" type="email" autocomplete="email" required placeholder="name@example.com"></label>
          <label class="auth-field">رمز عبور<input id="authPassword" type="password" autocomplete="current-password" minlength="8" required placeholder="حداقل ۸ کاراکتر"></label>
          <button class="btn btn-primary auth-submit" id="authSubmit" type="submit">ورود به فضای کاری</button>
        </form>
        <button class="auth-switch" id="authMode" type="button">حساب ندارید؟ ثبت‌نام کنید</button>
        <button class="auth-reset" id="authReset" type="button">بازیابی رمز عبور</button>
        <p class="auth-message" id="authMessage" role="status" aria-live="polite"></p>
        <small class="auth-security">داده‌های هر حساب به‌صورت مجزا و با سیاست دسترسی مالک ذخیره می‌شوند.</small>
      </section>`;
    document.body.appendChild(gate);
    let mode = "login";
    const form = gate.querySelector("#authForm");
    const message = gate.querySelector("#authMessage");
    const submit = gate.querySelector("#authSubmit");
    const setMessage = (s, bad=false) => { message.textContent=s; message.classList.toggle("error",bad); };
    gate.querySelector("#authMode").addEventListener("click", () => {
      mode = mode === "login" ? "signup" : "login";
      gate.querySelector("#authTitle").textContent = mode === "login" ? "فضای کاری گلخانه" : "ساخت حساب کاربری";
      submit.textContent = mode === "login" ? "ورود به فضای کاری" : "ایجاد حساب";
      gate.querySelector("#authMode").textContent = mode === "login" ? "حساب ندارید؟ ثبت‌نام کنید" : "حساب دارید؟ وارد شوید";
      gate.querySelector("#authPassword").autocomplete = mode === "login" ? "current-password" : "new-password";
      setMessage("");
    });
    form.addEventListener("submit", async e => {
      e.preventDefault();
      submit.disabled = true; setMessage("در حال اتصال امن...");
      const email = gate.querySelector("#authEmail").value.trim();
      const password = gate.querySelector("#authPassword").value;
      const result = mode === "login"
        ? await client.auth.signInWithPassword({email,password})
        : await client.auth.signUp({email,password,options:{emailRedirectTo:location.origin}});
      submit.disabled = false;
      if (result.error) { setMessage(result.error.message || "ورود ناموفق بود.", true); return; }
      if (mode === "signup" && !result.data.session) {
        setMessage("حساب ساخته شد. ایمیل تأیید را باز کنید، سپس وارد شوید.");
        return;
      }
      if (result.data.session) {
        try { await loadWorkspace(result.data.session.user); }
        catch (err) { setMessage("ورود انجام شد، اما بارگذاری فضای کاری ناموفق بود: "+(err.message||"خطای سرور"), true); }
      }
    });
    gate.querySelector("#authReset").addEventListener("click", async () => {
      const email = gate.querySelector("#authEmail").value.trim();
      if (!email) { setMessage("ابتدا ایمیل خود را وارد کنید.", true); return; }
      const {error} = await client.auth.resetPasswordForEmail(email,{redirectTo:location.origin});
      setMessage(error ? error.message : "اگر این ایمیل ثبت شده باشد، لینک بازیابی ارسال می‌شود.", !!error);
    });
  }

  async function loadWorkspace(user) {
    currentUser = user;
    const {data,error} = await client.from(TABLE)
      .select("id,farm_name,location,crop,period_label,inputs_json,created_at")
      .order("created_at",{ascending:false}).limit(100);
    if (error) throw error;
    records = (data || []).map(row => ({
      id: row.id, createdAt: row.created_at,
      inputs: {...row.inputs_json, farmName:row.farm_name, location:row.location, crop:row.crop, period:row.period_label || row.inputs_json.period || ""}
    }));
    window.VariaCloud.records = records;
    const gate = document.getElementById("authGate");
    if (gate) gate.hidden = true;
    document.body.classList.remove("auth-locked");
    const bar = document.querySelector(".topbar-right");
    if (bar && !document.getElementById("workspaceIdentity")) {
      const identity = document.createElement("span"); identity.id="workspaceIdentity"; identity.className="account-identity"; bar.appendChild(identity);
      const logout = document.createElement("button"); logout.id="workspaceLogout"; logout.className="account-logout"; logout.type="button"; logout.textContent="خروج";
      logout.addEventListener("click", async()=>{await client.auth.signOut();}); bar.appendChild(logout);
    }
    const label = document.getElementById("workspaceIdentity");
    if (label) label.textContent = user.email || "حساب کاربری";
    window.dispatchEvent(new CustomEvent("varia:workspace-ready"));
  }

  async function init() {
    mountAuth();
    client = window.supabase.createClient(SUPABASE_URL,SUPABASE_KEY,{
      auth:{autoRefreshToken:true,persistSession:true,detectSessionInUrl:true}
    });
    window.VariaCloud = {
      ready, records,
      get user(){return currentUser;},
      async save(record) {
        if (!currentUser) throw new Error("برای ذخیره تحلیل وارد حساب شوید.");
        const d=record.inputs;
        const payload={owner_id:currentUser.id,farm_name:d.farmName,location:d.location,crop:d.crop,
          period_label:d.period||null,area_m2:d.area,crop_days:d.days,marketable_yield_kg:d.production,
          inputs_json:d,calculation_version:"kerman-cucumber-energy-v1"};
        const {data,error}=await client.from(TABLE).insert(payload)
          .select("id,farm_name,location,crop,period_label,inputs_json,created_at").single();
        if(error) throw error;
        const saved={id:data.id,createdAt:data.created_at,inputs:{...data.inputs_json,farmName:data.farm_name,location:data.location,crop:data.crop,period:data.period_label||""}};
        records.unshift(saved); window.VariaCloud.records=records;
        return saved;
      },
      async remove(id) {
        const {error}=await client.from(TABLE).delete().eq("id",id);
        if(error) throw error;
        records=records.filter(r=>r.id!==id); window.VariaCloud.records=records;
      },
      async signOut(){await client.auth.signOut();}
    };
    const {data,error}=await client.auth.getSession();
    if(error) throw error;
    if(data.session) await loadWorkspace(data.session.user);
    else document.body.classList.add("auth-locked");
    client.auth.onAuthStateChange((event,session)=>{
      if(event==="SIGNED_OUT"){currentUser=null;records=[];window.VariaCloud.records=records;document.body.classList.add("auth-locked");const gate=document.getElementById("authGate");if(gate)gate.hidden=false;}
      if(event==="TOKEN_REFRESHED" && session) currentUser=session.user;
    });
    resolveReady(true);
  }

  document.addEventListener("DOMContentLoaded",()=>{init().catch(err=>{
    const gate=document.getElementById("authGate"); if(gate) gate.hidden=false;
    const message=document.getElementById("authMessage"); if(message) message.textContent="اتصال به فضای ذخیره‌سازی برقرار نشد: "+(err.message||"خطای ناشناخته");
    resolveReady(false);
  });});
  window.VariaCloud = {records,ready};
})();
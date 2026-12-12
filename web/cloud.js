(()=>{"use strict";
const SUPABASE_URL="https://vnqcvabaygrtneclayzo.supabase.co";
const SUPABASE_KEY="sb_publishable_jC30HZB6rfeDi3-iQAhmpg_7PaX03Tz";
const DATA_KEY="agricost:v1:data";
const client=window.supabase.createClient(SUPABASE_URL,SUPABASE_KEY,{auth:{persistSession:true,autoRefreshToken:true,detectSessionInUrl:true}});
let session=null,applyingRemote=false,pushTimer=null,lastSynced=null;
const $=s=>document.querySelector(s);
const localData=()=>{try{const x=JSON.parse(localStorage.getItem(DATA_KEY)||"{}");return x&&Array.isArray(x.seasons)&&Array.isArray(x.costs)?x:{version:1,seasons:[],costs:[]};}catch{return{version:1,seasons:[],costs:[]};}};
const hasRecords=d=>d.seasons.length>0||d.costs.length>0;
const notify=(m)=>{const e=$("#cloudMessage");if(e){e.textContent=m;e.hidden=false;}};
function renderAccount(){const b=$("#accountButton"),s=$("#cloudStatus");if(!b)return;b.textContent=session?(session.user.email||"Account"):"Sign in";s.textContent=session?"Cloud sync enabled":"Local only";s.classList.toggle("connected",!!session);const authForm=$("#cloudAuthForm"),signOut=$("#cloudSignOut"),reset=$("#cloudReset");if(authForm)authForm.hidden=!!session;if(signOut)signOut.hidden=!session;if(reset)reset.hidden=!!session;const label=$("#storageLabel");if(label)label.textContent=session?(document.documentElement.lang==="fa"?"همگام‌سازی ابری فعال":"Cloud sync active"):(document.documentElement.lang==="fa"?"اطلاعات روی این دستگاه":"Your data stays on this device");}
function mount(){const html=`
<div id="cloudPanel" class="cloud-panel" hidden>
 <div class="cloud-panel-head"><div><b>AgriCost account</b><small id="cloudStatus">Local only</small></div><button type="button" id="cloudClose" aria-label="Close">×</button></div>
 <div id="cloudMessage" class="cloud-message" hidden></div>
 <form id="cloudAuthForm">
  <label>Email<input id="cloudEmail" type="email" autocomplete="email" required maxlength="254"></label>
  <label>Password<input id="cloudPassword" type="password" autocomplete="current-password" minlength="8" required></label>
  <div class="cloud-actions"><button class="primary" type="submit" id="cloudSignIn">Sign in</button><button class="secondary" type="button" id="cloudSignUp">Create account</button></div>
 </form>
 <form id="cloudRecoveryForm" hidden><label>New password<input id="cloudNewPassword" type="password" minlength="8" required autocomplete="new-password"></label><button class="primary" type="submit">Update password</button></form>
 <div class="cloud-foot"><button type="button" id="cloudReset">Forgot password?</button><button type="button" id="cloudSignOut" hidden>Sign out</button></div>
 <p class="cloud-privacy">Your farm data is stored in your private account. Database row-level security restricts access to your own workspace. Keep your password private.</p>
</div>`;
 document.body.insertAdjacentHTML("beforeend",html);
 const p=$("#cloudPanel");
 $("#accountButton").addEventListener("click",()=>{p.hidden=!p.hidden;});
 $("#cloudClose").addEventListener("click",()=>p.hidden=true);
 $("#cloudSignOut").addEventListener("click",async()=>{await client.auth.signOut();notify("Signed out. This device's local copy remains available.");});
 $("#cloudAuthForm").addEventListener("submit",async e=>{e.preventDefault();await signIn();});
 $("#cloudRecoveryForm").addEventListener("submit",async e=>{e.preventDefault();const password=$("#cloudNewPassword").value;const {error}=await client.auth.updateUser({password});if(error){notify(error.message);return;}$("#cloudRecoveryForm").hidden=true;$("#cloudAuthForm").hidden=false;notify("Password updated. You can now sign in with the new password.");});
 $("#cloudSignUp").addEventListener("click",signUp);
 $("#cloudReset").addEventListener("click",resetPassword);
}
async function signIn(){const email=$("#cloudEmail").value.trim(),password=$("#cloudPassword").value;notify("Signing in…");const {data,error}=await client.auth.signInWithPassword({email,password});if(error){notify(error.message);return;}session=data.session;renderAccount();notify('Signed in. Preparing your cloud workspace…');}
async function signUp(){const email=$("#cloudEmail").value.trim(),password=$("#cloudPassword").value;if(password.length<8){notify("Use a password with at least 8 characters.");return;}notify("Creating your account…");const {data,error}=await client.auth.signUp({email,password,options:{emailRedirectTo:location.origin+location.pathname}});if(error){notify(error.message);return;}if(data.session){session=data.session;renderAccount();notify('Account ready. Preparing your cloud workspace…');}else notify("Account created. Check your email to confirm the address, then sign in.");}
async function resetPassword(){const email=$("#cloudEmail").value.trim();if(!email){notify("Enter your email address first.");return;}const {error}=await client.auth.resetPasswordForEmail(email,{redirectTo:location.origin+location.pathname});notify(error?error.message:"Password reset email sent if the account exists.");}
async function syncOnLogin(){if(!session)return;notify("Checking your cloud workspace…");const {data:row,error}=await client.from("agricost_workspaces").select("data_json,updated_at").eq("owner_id",session.user.id).maybeSingle();if(error){notify("Cloud read failed: "+error.message);return;}const local=localData();
 if(!row){const {error:writeError}=await client.from("agricost_workspaces").insert({owner_id:session.user.id,data_json:local,schema_version:1});if(writeError){notify("Could not create cloud workspace: "+writeError.message);return;}lastSynced=JSON.stringify(local);notify("Cloud workspace created. Your device data is now backed up.");return;}
 const remote=row.data_json||{version:1,seasons:[],costs:[]};
 if(hasRecords(local)&&JSON.stringify(local)!==JSON.stringify(remote)){
  const useCloud=window.confirm("A cloud workspace and local records both exist. OK = use the cloud copy on this device. Cancel = upload this device's copy and replace the cloud copy.");
  if(useCloud)applyRemote(remote);else await saveCloud(local);
 }else if(JSON.stringify(local)!==JSON.stringify(remote)){applyRemote(remote);}
 lastSynced=JSON.stringify(localData());notify("Connected. Your workspace is synced to the cloud.");
}
function applyRemote(data){applyingRemote=true;try{localStorage.setItem(DATA_KEY,JSON.stringify(data));lastSynced=JSON.stringify(data);location.reload();}finally{applyingRemote=false;}}
async function saveCloud(data){if(!session||applyingRemote)return;const safe={version:1,seasons:Array.isArray(data.seasons)?data.seasons:[],costs:Array.isArray(data.costs)?data.costs:[],activeSeasonId:data.activeSeasonId||""};const {error}=await client.from("agricost_workspaces").upsert({owner_id:session.user.id,data_json:safe,schema_version:1},{onConflict:"owner_id"});if(error){notify("Cloud sync error: "+error.message);return;}lastSynced=JSON.stringify(safe);notify("All changes saved to your cloud workspace.");}
function queueSync(){if(!session||applyingRemote)return;clearTimeout(pushTimer);pushTimer=setTimeout(()=>saveCloud(localData()),900);}
const originalSet=Storage.prototype.setItem;
Storage.prototype.setItem=function(key,value){originalSet.call(this,key,value);if(key===DATA_KEY)queueSync();};
async function init(){mount();renderAccount();const {data}=await client.auth.getSession();session=data.session;if(session){await syncOnLogin();}if(location.hash.includes("type=recovery")||new URLSearchParams(location.search).get("type")==="recovery"){$("#cloudPanel").hidden=false;$("#cloudAuthForm").hidden=true;$("#cloudRecoveryForm").hidden=false;notify("Choose a new password for your account.");}renderAccount();client.auth.onAuthStateChange((event,next)=>{session=next;if(event==="PASSWORD_RECOVERY"){$("#cloudPanel").hidden=false;$("#cloudAuthForm").hidden=true;$("#cloudRecoveryForm").hidden=false;notify("Choose a new password for your account.");}if(event==="SIGNED_IN"){setTimeout(()=>syncOnLogin(),0);}if(event==="SIGNED_OUT"){lastSynced=null;notify("Signed out. Local records are still on this device.");}renderAccount();});}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
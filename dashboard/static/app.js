const $=s=>document.querySelector(s);
const sessionId=crypto.randomUUID();
const activity=[];
const apiKeyStorage='ai-agent-manager-api-key';
function log(text){activity.unshift({text,time:new Date().toLocaleTimeString('fa-IR')});$('#activityList').innerHTML=activity.map(x=>`<div class="activity">${x.text}<small style="display:block;color:#69758f;margin-top:5px">${x.time}</small></div>`).join('')}
function headers(extra={}){const key=sessionStorage.getItem(apiKeyStorage);return key?{...extra,'X-API-Key':key}:extra}
async function api(url,opt={}){const r=await fetch(url,{...opt,headers:headers(opt.headers||{})});const data=await r.json().catch(()=>({}));if(!r.ok)throw new Error(data.error||`HTTP ${r.status}`);return data}
async function health(){try{const d=await api('/api/health');$('#healthDot').style.background='#49c58a';$('#healthText').textContent='API متصل';$('#apiStatus').textContent=d.status==='ok'?'فعال':'فعال'}catch(e){$('#healthDot').style.background='#e05b63';$('#healthText').textContent='API قطع است';$('#apiStatus').textContent='قطع'}}
async function agents(){try{const list=await api('/api/agents');const items=Array.isArray(list)?list:(list.agents||[]);$('#agentCount').textContent=items.filter(a=>a.enabled!==false).length;$('#agentsList').innerHTML=items.map(a=>`<div class="agent"><div><div class="agent-name">${a.name||a.agent||'Agent'}</div><div class="agent-meta">${a.enabled===false?'غیرفعال':'فعال'}</div></div><button class="toggle ${a.enabled===false?'':'on'}" data-agent="${a.name||a.agent}" data-enabled="${a.enabled!==false}">${a.enabled===false?'فعال‌سازی':'فعال'}</button></div>`).join('')||'<div class="empty">ایجنتی ثبت نشده است.</div>';document.querySelectorAll('.toggle').forEach(b=>b.onclick=async()=>{const name=b.dataset.agent;const endpoint=b.dataset.enabled==='true'?'disable':'enable';try{await api(`/api/agents/${encodeURIComponent(name)}/${endpoint}`,{method:'POST'});log(`${endpoint==='enable'?'فعال‌سازی':'غیرفعال‌سازی'} ${name}`);agents()}catch(e){log(`خطا: ${e.message}`)}})}catch(e){$('#agentsList').innerHTML=`<div class="empty">خطا در دریافت Agentها: ${e.message}</div>`}}
async function run(){const text=$('#requestInput').value.trim();if(!text)return;const btn=$('#runBtn');btn.disabled=true;$('#runState').textContent='در حال اجرای Manager...';$('#sessionId').textContent=sessionId;$('#sessionStatus').textContent='در حال اجرا';log(`شروع Session: ${sessionId}`);try{const d=await api('/api/session/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session_id:sessionId,request:text})});if(d.status==='waiting_for_user'){const answer=prompt(d.question||'اطلاعات تکمیلی را وارد کنید:');if(answer&&answer.trim()){const next=await api(`/api/session/${sessionId}/answer`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer})});show(next)}else show(d)}else show(d)}catch(e){$('#output').textContent=`خطا: ${e.message}`;$('#sessionStatus').textContent='خطا';log(`خطا: ${e.message}`)}finally{btn.disabled=false;$('#runState').textContent=''}}
function show(d){$('#output').textContent=JSON.stringify(d.output??d,null,2);$('#sessionStatus').textContent=d.status||'نامشخص';$('#sessionState').textContent=d.status||'آماده';log(`Session ${sessionId}: ${d.status}`)}
async function studioHealth(){try{const d=await api('/api/real-estate-studio/status');$('#studioStatus').textContent=d.available?'ComfyUI متصل':'ComfyUI در دسترس نیست';$('#studioStatus').className='badge '+(d.available?'good':'bad');}catch(e){$('#studioStatus').textContent='خطا در بررسی موتور تصویر';$('#studioStatus').className='badge bad'}}
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let currentConceptPayload=null;
async function generatePoster(){
 const btn=$('#posterBtn');
 const payload={property_type:$('#propertyType').value.trim(),location:$('#propertyLocation').value.trim(),headline:$('#propertyHeadline').value.trim(),details:$('#propertyDetails').value.trim(),price:$('#propertyPrice').value.trim(),brand:$('#propertyBrand').value.trim(),scene:$('#propertyScene').value,style:$('#propertyStyle').value};
 if(!payload.property_type||!payload.location||!payload.headline){$('#posterState').textContent='نوع ملک، محدوده و عنوان الزامی هستند.';return}
 currentConceptPayload=payload;btn.disabled=true;$('#posterState').textContent='در حال ثبت درخواست تولید سه طرح...';$('#posterResult').textContent='در صف تولید سه تصویر متفاوت...';
 try{
  const created=await api('/api/real-estate-studio/concepts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...payload,count:3})});
  let job;
  for(let i=0;i<900;i++){await sleep(2000);job=await api(`/api/real-estate-studio/jobs/${created.job_id}`);$('#posterState').textContent=job.status==='processing'?'در حال تولید طرح‌ها به‌ترتیب با GPU محلی...':job.status==='queued'?'در صف انتظار ComfyUI...':job.status;if(job.status==='completed'||job.status==='failed')break}
  if(job?.status==='failed')throw new Error(job.error||'تولید طرح‌ها ناموفق بود.');
  if(job?.status!=='completed')throw new Error('زمان انتظار تولید طرح‌ها به پایان رسید.');
  const cards=job.result.candidates.map((item,index)=>`<label class="concept-card"><input type="radio" name="conceptChoice" value="${item.candidate_id}" ${index===0?'checked':''}><img src="${item.url}" alt="طرح مفهومی ${index+1}"><span>طرح شماره ${index+1}</span></label>`).join('');
  $('#posterResult').innerHTML=`<div class="concept-disclosure">${job.result.disclosure}</div><div class="concept-gallery">${cards}</div><button id="finalizePoster" class="primary">ساخت پوستر با طرح انتخاب‌شده</button>`;
  $('#finalizePoster').onclick=finalizePoster;
  $('#posterState').textContent='سه طرح آماده شد؛ یکی را انتخاب کن.';
  log('سه تصویر مفهومی ملک تولید شد.');
 }catch(e){$('#posterResult').textContent=`خطا: ${e.message}` ;$('#posterState').textContent='تولید ناموفق';log(`خطای استودیو املاک: ${e.message}`)}
 finally{btn.disabled=false}
}
async function finalizePoster(){
 const selected=document.querySelector('input[name="conceptChoice"]:checked');
 if(!selected||!currentConceptPayload)return;
 const btn=$('#finalizePoster');btn.disabled=true;$('#posterState').textContent='در حال ساخت پوستر نهایی...';
 try{
  const result=await api('/api/real-estate-studio/posters/from-concept',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...currentConceptPayload,candidate_id:selected.value})});
  const response=await fetch(result.url,{headers:headers()});if(!response.ok)throw new Error('دریافت پوستر ناموفق بود.');
  const objectUrl=URL.createObjectURL(await response.blob());
  $('#posterResult').innerHTML=`<img class="poster-image" src="${objectUrl}" alt="پوستر نهایی ملک"><a class="primary download-link" href="${objectUrl}" download="real-estate-poster.jpg">دریافت پوستر نهایی</a><p class="concept-disclosure">${result.disclosure}</p>`;
  $('#posterState').textContent='پوستر نهایی آماده شد.';log('پوستر نهایی از طرح انتخاب‌شده ساخته شد.');
 }catch(e){$('#posterState').textContent=`خطا: ${e.message}`;btn.disabled=false}
}
document.querySelectorAll('.nav').forEach(n=>n.onclick=()=>{document.querySelectorAll('.nav').forEach(x=>x.classList.remove('active'));n.classList.add('active');document.querySelectorAll('.view').forEach(x=>x.classList.remove('active-view'));$('#'+n.dataset.view).classList.add('active-view');$('#viewTitle').textContent=n.textContent;if(n.dataset.view==='real-estate')studioHealth()});
$('#runBtn').onclick=run;$('#refresh').onclick=()=>{health();agents();studioHealth()};
$('#posterBtn').onclick=generatePoster;
$('#apiKey').value=sessionStorage.getItem(apiKeyStorage)||'';
$('#saveKey').onclick=()=>{const key=$('#apiKey').value.trim();if(key)sessionStorage.setItem(apiKeyStorage,key);else sessionStorage.removeItem(apiKeyStorage);$('#keyState').textContent=key?'کلید ذخیره شد':'کلید پاک شد';health();agents();studioHealth()};
$('#clearKey').onclick=()=>{sessionStorage.removeItem(apiKeyStorage);$('#apiKey').value='';$('#keyState').textContent='کلید پاک شد';health();agents();studioHealth()};
health();agents();log('داشبورد آماده شد');

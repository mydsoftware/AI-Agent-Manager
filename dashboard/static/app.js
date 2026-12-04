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


// ویرایش عکس واقعی و قلم ماسک برای بازسازی ناحیه‌ای
async function editRealPhoto(){
 const file=$('#realPhotoFile').files[0];
 if(!file){$('#photoEditState').textContent='ابتدا عکس ملک را انتخاب کن.';return}
 const btn=$('#editRealPhotoBtn');btn.disabled=true;$('#photoEditState').textContent='در حال اصلاح عکس...';
 try{
  const form=new FormData();form.append('image',file);
  ['brightness','contrast','color','sharpness','upscale'].forEach(key=>form.append(key,$('#photo'+key[0].toUpperCase()+key.slice(1)).value));
  const result=await api('/api/real-estate-studio/photos/edit',{method:'POST',body:form});
  const response=await fetch(result.url,{headers:headers()});if(!response.ok)throw new Error('دریافت عکس ویرایش‌شده ناموفق بود.');
  const url=URL.createObjectURL(await response.blob());
  $('#editedPhotoResult').innerHTML='<img class="photo-result-image" src="'+url+'" alt="عکس واقعی ویرایش‌شده"><a class="primary download-link" href="'+url+'" download="real-estate-edited.jpg">دریافت عکس ویرایش‌شده</a><p>'+result.width+' × '+result.height+' پیکسل</p>';
  $('#photoEditState').textContent='ویرایش عکس واقعی تکمیل شد.';log('عکس واقعی ملک با حفظ ساختار اصلاح شد.');
 }catch(e){$('#photoEditState').textContent='خطا: '+e.message;log('خطای ویرایش عکس: '+e.message)}
 finally{btn.disabled=false}
}
let maskCanvas=null,maskContext=null,painting=false,maskDirty=false,maskTool='brush';
function setupMaskCanvas(){
 const file=$('#realPhotoFile').files[0];if(!file)return;
 const image=new Image();
 image.onload=()=>{
  maskCanvas=$('#maskCanvas');maskCanvas.width=image.naturalWidth;maskCanvas.height=image.naturalHeight;
  maskContext=maskCanvas.getContext('2d');maskContext.clearRect(0,0,maskCanvas.width,maskCanvas.height);
  maskCanvas.style.backgroundImage='url("'+URL.createObjectURL(file)+'")';
  maskCanvas.style.backgroundSize='100% 100%';maskCanvas.style.backgroundRepeat='no-repeat';
  maskContext.lineCap='round';maskContext.lineJoin='round';maskContext.strokeStyle='rgba(255,35,65,0.78)';
  maskContext.lineWidth=Math.max(6,Math.round(image.naturalWidth*Number($('#maskBrushSize').value)));
  maskContext.globalCompositeOperation='source-over';
 };
 image.src=URL.createObjectURL(file);
}
function maskPoint(event){
 const rect=maskCanvas.getBoundingClientRect();
 return {x:(event.clientX-rect.left)*maskCanvas.width/rect.width,y:(event.clientY-rect.top)*maskCanvas.height/rect.height};
}
$('#realPhotoFile').onchange=()=>{
 const file=$('#realPhotoFile').files[0];if(!file)return;
 if(!file.type.startsWith('image/')){$('#photoEditState').textContent='فایل انتخاب‌شده تصویر نیست.';return}
 $('#realPhotoPreview').src=URL.createObjectURL(file);maskDirty=false;setupMaskCanvas();
 $('#photoEditState').textContent='عکس آماده ویرایش است.';
};
[['photoBrightness','brightnessValue'],['photoContrast','contrastValue'],['photoColor','colorValue'],['photoSharpness','sharpnessValue']].forEach(([input,out])=>{
 $('#'+input).oninput=()=>$('#'+out).textContent=Number($('#'+input).value).toFixed(2);
});
$('#editRealPhotoBtn').onclick=editRealPhoto;
function applyMaskTool(){
 if(!maskContext)return;
 maskContext.globalCompositeOperation=maskTool==='erase'?'destination-out':'source-over';
 maskContext.strokeStyle='rgba(255,35,65,0.78)';
 maskContext.lineWidth=Math.max(6,Math.round(maskCanvas.width*Number($('#maskBrushSize').value)));
 $('#maskBrushBtn').classList.toggle('on',maskTool==='brush');
 $('#maskEraserBtn').classList.toggle('on',maskTool==='erase');
}
$('#maskBrushBtn').onclick=()=>{maskTool='brush';applyMaskTool()};
$('#maskEraserBtn').onclick=()=>{maskTool='erase';applyMaskTool()};
$('#maskBrushSize').oninput=applyMaskTool;
$('#maskCanvas').addEventListener('pointerdown',e=>{
 if(!maskContext)return;painting=true;maskCanvas.setPointerCapture(e.pointerId);applyMaskTool();
 const p=maskPoint(e);maskContext.beginPath();maskContext.moveTo(p.x,p.y);maskContext.lineTo(p.x+0.1,p.y+0.1);maskContext.stroke();maskDirty=true;
});
$('#maskCanvas').addEventListener('pointermove',e=>{if(!painting)return;const p=maskPoint(e);maskContext.lineTo(p.x,p.y);maskContext.stroke()});
['pointerup','pointercancel','lostpointercapture'].forEach(name=>$('#maskCanvas').addEventListener(name,()=>{painting=false;if(maskContext)maskContext.globalCompositeOperation='source-over'}));
$('#clearMaskBtn').onclick=()=>{if(maskContext){maskContext.clearRect(0,0,maskCanvas.width,maskCanvas.height);maskDirty=false;maskContext.globalCompositeOperation='source-over'}};
async function runInpaint(){
 const file=$('#realPhotoFile').files[0],prompt=$('#inpaintPrompt').value.trim();
 if(!file||!maskCanvas||!maskDirty){$('#inpaintState').textContent='عکس را انتخاب و ناحیه موردنظر را با قلم مشخص کن.';return}
 if(!prompt){$('#inpaintState').textContent='توضیح جایگزین را وارد کن.';return}
 const btn=$('#inpaintBtn');btn.disabled=true;$('#inpaintState').textContent='در حال ارسال ناحیه به موتور هوش مصنوعی...';
 try{
  const maskBlob=await new Promise(resolve=>maskCanvas.toBlob(resolve,'image/png'));
  if(!maskBlob)throw new Error('ساخت ماسک تصویر ناموفق بود.');
  const form=new FormData();form.append('image',file);form.append('mask',maskBlob,'mask.png');
  form.append('prompt',prompt);form.append('strength',$('#inpaintStrength').value);
  const created=await api('/api/real-estate-studio/photos/inpaint',{method:'POST',body:form});
  let job;
  for(let i=0;i<900;i++){await sleep(2000);job=await api('/api/real-estate-studio/jobs/'+created.job_id);$('#inpaintState').textContent=job.status==='processing'?'در حال بازسازی ناحیه روی GPU محلی...':job.status;if(job.status==='completed'||job.status==='failed')break}
  if(job.status==='failed')throw new Error(job.error||'بازسازی ناموفق بود.');
  if(job.status!=='completed')throw new Error('زمان انتظار بازسازی به پایان رسید.');
  const result=job.result,response=await fetch(result.url,{headers:headers()});if(!response.ok)throw new Error('دریافت تصویر بازسازی‌شده ناموفق بود.');
  const url=URL.createObjectURL(await response.blob());
  $('#editedPhotoResult').innerHTML='<img class="photo-result-image" src="'+url+'" alt="تصویر بازسازی‌شده با هوش مصنوعی"><a class="primary download-link" href="'+url+'" download="real-estate-inpaint.jpg">دریافت تصویر بازسازی‌شده</a><p>'+result.disclosure+'</p>';
  $('#inpaintState').textContent='بازسازی تمام شد؛ خروجی را با عکس اصلی مقایسه کن.';log('بازسازی هوشمند ناحیه ماسک‌شده انجام شد.');
 }catch(e){$('#inpaintState').textContent='خطا: '+e.message;log('خطای بازسازی تصویر: '+e.message)}
 finally{btn.disabled=false}
}
$('#inpaintBtn').onclick=runInpaint;


// Virtual Staging: استفاده مجدد از عکس و ماسک مشترک و مقایسه قبل/بعد
async function runVirtualStaging(){
 const file=$('#realPhotoFile').files[0];
 if(!file||!maskCanvas||!maskDirty){$('#virtualStagingState').textContent='ابتدا عکس را انتخاب و محدوده چیدمان را با قلم مشخص کن.';return}
 const btn=$('#virtualStagingBtn');btn.disabled=true;$('#virtualStagingState').textContent='در حال ساخت چیدمان پیشنهادی...';
 try{
  const maskBlob=await new Promise(resolve=>maskCanvas.toBlob(resolve,'image/png'));
  if(!maskBlob)throw new Error('ساخت ماسک ناموفق بود.');
  const form=new FormData();form.append('image',file);form.append('mask',maskBlob,'staging-mask.png');
  form.append('scene',$('#stagingScene').value);form.append('style',$('#stagingStyle').value);
  form.append('details',$('#stagingDetails').value);form.append('treatment',$('#stagingTreatment').value);form.append('strength',$('#stagingStrength').value);
  const created=await api('/api/real-estate-studio/photos/virtual-staging',{method:'POST',body:form});
  let job;
  for(let i=0;i<900;i++){await sleep(2000);job=await api('/api/real-estate-studio/jobs/'+created.job_id);$('#virtualStagingState').textContent=job.status==='processing'?'در حال چیدمان مجازی روی GPU محلی...':job.status;if(job.status==='completed'||job.status==='failed')break}
  if(job.status==='failed')throw new Error(job.error||'چیدمان مجازی ناموفق بود.');
  if(job.status!=='completed')throw new Error('زمان انتظار چیدمان به پایان رسید.');
  const result=job.result,response=await fetch(result.url,{headers:headers()});if(!response.ok)throw new Error('دریافت تصویر خروجی ناموفق بود.');
  const url=URL.createObjectURL(await response.blob());
  $('#stagingBefore').src=URL.createObjectURL(file);
  $('#stagingAfter').innerHTML='<img class="photo-result-image" src="'+url+'" alt="دکوراسیون پیشنهادی هوش مصنوعی"><a class="primary download-link" href="'+url+'" download="virtual-staging.png">دریافت تصویر چیدمان مجازی</a><p><strong>'+result.label+'</strong></p><p>'+result.disclosure+'</p>';
  $('#virtualStagingState').textContent='چیدمان مجازی آماده شد؛ قبل و بعد را مقایسه کن.';
  log('چیدمان مجازی با برچسب پیشنهاد هوش مصنوعی تولید شد.');
 }catch(e){$('#virtualStagingState').textContent='خطا: '+e.message;log('خطای Virtual Staging: '+e.message)}
 finally{btn.disabled=false}
}
$('#virtualStagingBtn').onclick=runVirtualStaging;

[object Object]

async function editRealPhoto(){
 const file=$('#realPhotoFile').files[0];
 if(!file){$('#photoEditState').textContent='ابتدا عکس ملک را انتخاب کن.';return}
 const btn=$('#editRealPhotoBtn');btn.disabled=true;$('#photoEditState').textContent='در حال اصلاح عکس...';
 try{
  const form=new FormData();form.append('image',file);
  form.append('brightness',$('#photoBrightness').value);
  form.append('contrast',$('#photoContrast').value);
  form.append('color',$('#photoColor').value);
  form.append('sharpness',$('#photoSharpness').value);
  form.append('upscale',$('#photoUpscale').value);
  const result=await api('/api/real-estate-studio/photos/edit',{method:'POST',body:form});
  const response=await fetch(result.url,{headers:headers()});if(!response.ok)throw new Error('دریافت عکس ویرایش‌شده ناموفق بود.');
  const url=URL.createObjectURL(await response.blob());
  $('#editedPhotoResult').innerHTML='<img class="photo-result-image" src="'+url+'" alt="عکس واقعی ویرایش‌شده"><a class="primary download-link" href="'+url+'" download="real-estate-edited.jpg">دریافت عکس ویرایش‌شده</a><p>'+result.width+' × '+result.height+' پیکسل</p>';
  $('#photoEditState').textContent='ویرایش عکس واقعی تکمیل شد.';
  log('عکس واقعی ملک با حفظ ساختار اصلاح شد.');
 }catch(e){$('#photoEditState').textContent='خطا: '+e.message;log('خطای ویرایش عکس: '+e.message)}
 finally{btn.disabled=false}
}
$('#realPhotoFile').onchange=()=>{
 const file=$('#realPhotoFile').files[0];if(!file)return;
 if(!file.type.startsWith('image/')){$('#photoEditState').textContent='فایل انتخاب‌شده تصویر نیست.';return}
 $('#realPhotoPreview').src=URL.createObjectURL(file);
 $('#photoEditState').textContent='عکس آماده ویرایش است.';
};
[['photoBrightness','brightnessValue'],['photoContrast','contrastValue'],['photoColor','colorValue'],['photoSharpness','sharpnessValue']].forEach(([input,out])=>{
 $('#'+input).oninput=()=>$('#'+out).textContent=Number($('#'+input).value).toFixed(2);
});
$('#editRealPhotoBtn').onclick=editRealPhoto;

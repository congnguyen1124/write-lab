'use strict';
let strings={};
const tr=key=>strings[key]??key;
const localRegion=()=>settings.language==='en'?'en-GB':'vi-VN';
const systemDark=matchMedia('(prefers-color-scheme: dark)');
function applyTheme(){
  const dark=settings.theme==='dark'||(settings.theme==='system'&&systemDark.matches);
  document.documentElement.dataset.theme=dark?'dark':'light';
}
systemDark.addEventListener('change',()=>{if(settings)applyTheme();});
function applyLocale(dictionary){
  strings=dictionary;
  document.documentElement.lang=settings.language;
  applyTheme();
}
function displayControls(){
  const option=(value,selected,name)=>`<option value="${value}" ${selected===value?'selected':''}>${name}</option>`;
  return `<div class="display-controls" title="${tr('languageHelp')}">
    <label>${tr('theme')}<select id="theme">${['light','dark','system'].map(k=>option(k,settings.theme,tr(k))).join('')}</select></label>
    <label>${tr('language')}<select id="language">${option('vi',settings.language,'Tiếng Việt')}${option('en',settings.language,'English')}</select></label>
  </div>`;
}
async function changeAppearance(){
  const theme=$('#theme'),language=$('#language');
  theme.disabled=language.disabled=true;
  try{
    const response=await rpc('appearance',{language:language.value,theme:theme.value});
    const changed=settings.language!==response.language;
    settings.theme=response.theme;settings.language=response.language;
    applyLocale(response.strings);
    if(!changed)return;
    // Only translate interface labels. Never process the learner's text or the teacher's feedback.
    const scroll=main.scrollTop;
    if(page==='history')await history();
    else if(page==='review'){header();renderReview();}
    else if(page==='intake'||page==='external')externalForm(page==='intake');
    else renderWrite();
    main.scrollTop=scroll;
    if(!language.isConnected)return;
    // Keep unsaved provider form fields, including session-only keys, in this view.
    const values=$$('#modal input,#modal select').map(el=>[el.id,el.value,el.checked]);
    const choices=routerChoices;
    settingsForm();
    for(const [id,value,checked] of values){
      const field=document.getElementById(id);
      if(!field)continue;
      field.value=value;
      if(field.type==='checkbox')field.checked=checked;
      if(id==='router-location')field.onchange();
      if(id==='router-base')field.oninput();
    }
    if(draftProvider==='9router'){routerChoices=choices;routerCount();}
  }finally{theme.disabled=language.disabled=false;}
}
document.addEventListener('change',e=>{
  if(e.target.matches('#language,#theme'))changeAppearance().catch(fail);
});

// The WebKit view only gets public account labels, capability flags and model choices.
const usingPlan=()=>settings.provider==='chatgpt';
const usingRouter=()=>settings.provider==='9router';
const billingLabel=()=>usingPlan()?tr('plan'):usingRouter()?'9Router':tr('apiBilling');
const activeProfile=()=>settings.profiles.find(p=>p.id===settings.profile);
const selectedName=()=>usingPlan()?activeProfile()?.models.find(m=>m.id===settings.model)?.name||'ChatGPT':settings.model;
const usageLink=()=>`<button class="link usage-link" data-action="usagePage">${tr('usage')}</button>`;
let draftProvider, draftProfile, draftTarget;
function connectionButton(){
  const title=settings.ready?(usingPlan()?selectedName():usingRouter()?'9Router':'API Key'):tr('connect');
  return `<button class="connection-badge" data-action="settings" title="${esc(settings.ready?billingLabel()+' · '+selectedName():tr('chooseProvider'))}">
    <span class="status-dot ${settings.ready?'connected':''}"></span><span>${esc(title)}</span>${icon('down',14)}</button>`;
}
function showSettings(then=''){
  afterSettings=then;
  draftProvider=settings.provider;
  draftProfile=settings.profile||settings.profiles[0]?.id||'';
  draftTarget=settings.target;
  settingsForm();
}
function apiPanel(){
  const source={keychain:tr('keychain'),environment:tr('envKey'),session:tr('tempKey'),'':tr('noKey')}[settings.keySource];
  return `<div class="account-panel">
    <label>OpenAI API key<input id="key" type="password" autocomplete="off" autocorrect="off" spellcheck="false" placeholder="${settings.keySource?tr('keepKey'):tr('pasteKey')}"></label>
    <div class="source-row"><small>${icon('key',14)}${source}</small>${['keychain','session'].includes(settings.keySource)?`<button class="link danger" data-action="clearKey">${tr('deleteKey')}</button>`:`<button class="link" data-action="keyPage">${tr('getKey')}</button>`}</div>
    <label class="checkbox"><input type="checkbox" id="persist" ${settings.keySource==='environment'?'disabled':'checked'}>${tr('rememberKey')}</label>
    <p class="help">${settings.keySource==='environment'?`${tr('sessionKey')} `:''}${tr('apiCost')}</p>
  </div>`;
}
function planPanel(account){
  const ready=account?.connected&&account.plan;
  const menu=settings.profiles.length?`<div class="account-select"><label>${tr('account')}
    <select id="account">${settings.profiles.map(p=>`<option value="${p.id}" ${p.id===draftProfile?'selected':''}>${esc(p.email)}${settings.profiles.filter(x=>x.email===p.email).length>1?' · '+p.id.slice(0,5):''}</option>`).join('')}</select></label>
    <button class="link" data-action="addAccount">${icon('plus',15)}${tr('addAccount')}</button></div>`:'';
  return `<div class="account-panel">${menu}
    ${ready?`<div class="plan-status"><span class="status-dot connected"></span>${account.id===settings.profile&&usingPlan()?tr('activePlan'):tr('connectedPlan')}<div class="grow"></div>${usageLink()}</div>
      <div class="account-actions"><button class="link" data-action="refreshModels">${icon('history',15)}${tr('refresh')}</button>
      <button class="link" data-action="login">${tr('signInAgain')}</button><button class="link danger" data-action="askLogout">${tr('signOut')}</button></div>`:
      `<div class="plan-intro"><h3>${account?.connected?tr('enablePlan'):tr('usePlan')}</h3>
      <p class="help">${tr('planHelp')}</p>
      <button class="openai-login" data-oai-siwc-button data-action="login">Continue with ChatGPT</button>
      ${account?.connected?`<button class="link danger" data-action="askLogout">${tr('signOut')}</button>`:''}</div>`}
    <p class="help">${tr('planCost')}</p>
  </div>`;
}
function providerTabs(){
  return `<div class="segments providers" aria-label="${tr('provider')}">
    ${[['chatgpt',tr('plan')],['9router','9Router'],['api','API Key']].map(([value,label])=>
      `<button data-action="provider:${value}" class="${draftProvider===value?'selected':''}" aria-pressed="${value===draftProvider}">${label}</button>`).join('')}</div>`;
}
function settingsForm(warning=''){
  if(draftProvider==='9router')return routerForm();
  const plan=draftProvider==='chatgpt', account=settings.profiles.find(p=>p.id===draftProfile);
  const models=plan?(account?.models||[]):settings.models.map(id=>({id,name:id}));
  const selected=plan?account?.selected:settings.apiModel;
  const canUse=!plan||!!(account?.connected&&account.plan&&models.length);
  const options=models.map(m=>`<option value="${esc(m.id)}" ${selected===m.id?'selected':''}>${esc(m.name)}</option>`).join('');
  dialog(tr('settings'),`${displayControls()}${providerTabs()}
    ${warning?`<p class="callout connection-error" role="alert">${esc(warning)}</p>`:''}
    ${plan?planPanel(account):apiPanel()}
    <div class="form-grid">
    <label>${tr('model')}<select id="model" ${!canUse?'disabled':''}>${options||`<option value="">${account?.connected?tr('noModel'):tr('connectModels')}</option>`}</select></label>
    <label>${tr('bandTarget')}<select id="target">${targetOptions()}</select></label></div>
    <div class="profile-links">
    <button class="link" data-action="template:teacher">${icon('book',16)}${tr('teacherLink')}${icon('arrow',15)}</button>
    <button class="link" data-action="template:settings">${icon('file',16)}${tr('examLink')}${icon('arrow',15)}</button></div>
    <p class="help">${tr('privacy')}</p>`,
    buttons('saveSettings',afterSettings?tr('saveContinue'):tr('saveSettings')),'connection-dialog');
  $('#target').value=String(draftTarget);
  $('#target').onchange=e=>draftTarget=Number(e.target.value);
  if($('#account'))$('#account').onchange=async e=>{
    draftProfile=e.target.value;
    const profile=settings.profiles.find(p=>p.id===draftProfile);
    if(profile?.connected&&profile.plan)await accountAction('refreshModels');else settingsForm();
  };
  if(!canUse&&(afterSettings||!usingPlan()||draftProfile!==settings.profile))$('[data-action="saveSettings"]').disabled=true;
}
function updateSettings(value){
  settings=value;
  header();
  if($('.goal'))$('.goal').outerHTML=goal();
}
async function accountAction(action){
  if(hintRequest){toast(tr('waitHint'),true);return;}
  const login=action==='login'||action==='addAccount', logout=action==='logout';
  const loginDeadline=Date.now()+300000;
  busy=true;
  dialog(login?tr('signInChat'):logout?tr('signingOut'):tr('updatingModels'),
    `<div class="loading"><span class="spinner"></span>${login?tr('waitBrowser'):logout?tr('disconnecting'):tr('loadingAccount')}</div>
    ${login?`<p class="help">${tr('loginHelp')} <strong id="login-clock">05:00</strong>.</p>`:''}`,
    login?`<button class="secondary" data-action="cancel">${tr('cancelLogin')}</button>`:'','compact');
  const countdown=login&&setInterval(()=>{
    const clock=$('#login-clock');
    if(!clock)return;
    const left=Math.max(0,Math.ceil((loginDeadline-Date.now())/1000));
    clock.textContent=duration(left).slice(3);
  },400);
  try{
    const reply=await rpc(login?'login':action,{id:action==='addAccount'?'':draftProfile});
    busy=false;
    updateSettings(reply.settings);
    if(login)draftProfile=settings.profile;
    draftProvider='chatgpt';
    if(reply.welcome){
      dialog(tr('chatConnected'),`<div class="welcome-plan">${icon('check',24)}<strong>${tr('activePlan')}</strong></div>
        <p>${tr('loadedModels')} ${activeProfile().models.length} ${tr('planInfo')}</p>
        ${usageLink()}`,`<button class="primary" data-action="welcomeDone">${tr('selectModel')}</button>`,'compact');
    }else{
      settingsForm(reply.warning);
      if(!reply.warning)toast(logout?tr('signedOut'):login?tr('signedIn'):tr('modelsUpdated'));
    }
  }catch(e){
    busy=false;
    updateSettings(await rpc('getSettings'));
    settingsForm(e.message);
  }finally{if(countdown)clearInterval(countdown);busy=false;}
}
async function savePreferences(full){
  const plan=draftProvider==='chatgpt';
  const prefs={target:Number($('#target').value),targetOnly:!full};
  if(full){
    Object.assign(prefs,{provider:draftProvider,model:$('#model').value});
    if(draftProvider==='9router'){
      Object.assign(prefs,routerData());
      if(!prefs.model)throw new Error(tr('needModel'));
    }else if(plan){
      prefs.profile=draftProfile;
      if(!prefs.model){
        if(afterSettings)throw new Error(tr('needLogin'));
        prefs.targetOnly=true;
      }
    }else{
      Object.assign(prefs,{key:$('#key').value.trim(),persist:$('#persist').checked});
      if(afterSettings&&!prefs.key&&!settings.keySource)throw new Error(tr('needKey'));
    }
  }
  updateSettings(await rpc('settings',prefs));
  if(full&&afterSettings){
    if(afterSettings==='grade')gradeDialog(gradeSubmitted,sourceGrade);
    else if(afterSettings==='hints'){closeDialog();await askHint();}
    else newDialog();
  }else{closeDialog();toast(tr('preferencesSaved'));}
}
function planFailure(error){
  if(!usingPlan())return false;
  if(error.message.includes('giới hạn sử dụng ChatGPT')){
    dialog(tr('planLimit'),`<p>${esc(error.message)}</p><p class="help">${tr('limitHelp')}</p>`,
      buttons('usagePage',tr('usage')),'compact');
    return true;
  }
  if(error.message.includes('đăng nhập lại')||error.message.includes('Chưa được phép dùng gói')){
    showSettings();settingsForm(error.message);return true;
  }
  return false;
}

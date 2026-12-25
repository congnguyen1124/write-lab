// The WebKit view only gets public account labels, capability flags and model choices.
const usingPlan=()=>settings.provider==='chatgpt';
const usingRouter=()=>settings.provider==='9router';
const billingLabel=()=>usingPlan()?'Gói ChatGPT':usingRouter()?'9Router':'API Key · tính phí riêng';
const activeProfile=()=>settings.profiles.find(p=>p.id===settings.profile);
const selectedName=()=>usingPlan()?activeProfile()?.models.find(m=>m.id===settings.model)?.name||'ChatGPT':settings.model;
const usageLink=()=>'<button class="link usage-link" data-action="usagePage">Quản lý hạn mức ↗</button>';
let draftProvider, draftProfile, draftTarget;
function connectionButton(){
  const title=settings.ready?(usingPlan()?selectedName():usingRouter()?'9Router':'API Key'):'Kết nối GPT';
  return `<button class="connection-badge" data-action="settings" title="${esc(settings.ready?billingLabel()+' · '+selectedName():'Chọn ChatGPT, 9Router hoặc API Key')}">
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
  const source={keychain:'Key lưu trong macOS Keychain',environment:'Dùng biến OPENAI_API_KEY',session:'Key tạm thời','':'Chưa có API key'}[settings.keySource];
  return `<div class="account-panel">
    <label>OpenAI API key<input id="key" type="password" autocomplete="off" autocorrect="off" spellcheck="false" placeholder="${settings.keySource?'Để trống để giữ key hiện tại':'Dán API key của bạn'}"></label>
    <div class="source-row"><small>${icon('key',14)}${source}</small>${['keychain','session'].includes(settings.keySource)?'<button class="link danger" data-action="clearKey">Xóa key</button>':'<button class="link" data-action="keyPage">Lấy API key ↗</button>'}</div>
    <label class="checkbox"><input type="checkbox" id="persist" ${settings.keySource==='environment'?'disabled':'checked'}>Lưu key trong macOS Keychain</label>
    <p class="help">${settings.keySource==='environment'?'Key nhập tại đây chỉ áp dụng cho phiên này. ':''}Các yêu cầu bằng API Key tính phí riêng theo mức dùng API của bạn.</p>
  </div>`;
}
function planPanel(account){
  const ready=account?.connected&&account.plan;
  const menu=settings.profiles.length?`<div class="account-select"><label>Tài khoản ChatGPT
    <select id="account">${settings.profiles.map(p=>`<option value="${p.id}" ${p.id===draftProfile?'selected':''}>${esc(p.email)}${settings.profiles.filter(x=>x.email===p.email).length>1?' · '+p.id.slice(0,5):''}</option>`).join('')}</select></label>
    <button class="link" data-action="addAccount">${icon('plus',15)}Thêm tài khoản</button></div>`:'';
  return `<div class="account-panel">${menu}
    ${ready?`<div class="plan-status"><span class="status-dot connected"></span>${account.id===settings.profile&&usingPlan()?'Đang dùng gói ChatGPT':'Đã kết nối gói ChatGPT'}<div class="grow"></div>${usageLink()}</div>
      <div class="account-actions"><button class="link" data-action="refreshModels">${icon('history',15)}Làm mới model</button>
      <button class="link" data-action="login">Đăng nhập lại</button><button class="link danger" data-action="askLogout">Đăng xuất</button></div>`:
      `<div class="plan-intro"><h3>${account?.connected?'Cho phép dùng gói ChatGPT':'Dùng gói ChatGPT của bạn'}</h3>
      <p class="help">Đăng nhập trên trình duyệt và bật “Use your ChatGPT plan” để tạo đề, hỏi thêm và chấm bài với hạn mức ChatGPT.</p>
      <button class="openai-login" data-oai-siwc-button data-action="login">Continue with ChatGPT</button>
      ${account?.connected?'<button class="link danger" data-action="askLogout">Đăng xuất</button>':''}</div>`}
    <p class="help">Có thể dùng hạn mức hoặc tín dụng của gói. WriteLab không tự chuyển sang API Key khi hết hạn mức.</p>
  </div>`;
}
function providerTabs(){
  return `<div class="segments providers" aria-label="Nguồn sử dụng GPT">
    ${[['chatgpt','Gói ChatGPT'],['9router','9Router'],['api','API Key']].map(([value,label])=>
      `<button data-action="provider:${value}" class="${draftProvider===value?'selected':''}" aria-pressed="${value===draftProvider}">${label}</button>`).join('')}</div>`;
}
function settingsForm(warning=''){
  if(draftProvider==='9router')return routerForm();
  const plan=draftProvider==='chatgpt', account=settings.profiles.find(p=>p.id===draftProfile);
  const models=plan?(account?.models||[]):settings.models.map(id=>({id,name:id}));
  const selected=plan?account?.selected:settings.apiModel;
  const canUse=!plan||!!(account?.connected&&account.plan&&models.length);
  const options=models.map(m=>`<option value="${esc(m.id)}" ${selected===m.id?'selected':''}>${esc(m.name)}</option>`).join('');
  dialog('Cài đặt',`${providerTabs()}
    ${warning?`<p class="callout connection-error" role="alert">${esc(warning)}</p>`:''}
    ${plan?planPanel(account):apiPanel()}
    <div class="form-grid">
    <label>Model GPT<select id="model" ${!canUse?'disabled':''}>${options||`<option value="">${account?.connected?'Chưa có model':'Kết nối để lấy model'}</option>`}</select></label>
    <label>Band mục tiêu<select id="target">${targetOptions()}</select></label></div>
    <div class="profile-links">
    <button class="link" data-action="template:teacher">${icon('book',16)}Phong cách giáo viên (.md)${icon('arrow',15)}</button>
    <button class="link" data-action="template:settings">${icon('file',16)}Chỉnh hướng dẫn tạo đề (.md)${icon('arrow',15)}</button></div>
    <p class="help">Đề và bài cần chấm được gửi đến OpenAI khi bạn yêu cầu. Lịch sử được lưu trên Mac.</p>`,
    buttons('saveSettings',afterSettings?'Lưu và tiếp tục':'Lưu cài đặt'),'connection-dialog');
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
  if(hintRequest){toast('Hãy đợi gợi ý hiện tại hoàn tất.',true);return;}
  const login=action==='login'||action==='addAccount', logout=action==='logout';
  const loginDeadline=Date.now()+300000;
  busy=true;
  dialog(login?'Đăng nhập ChatGPT':logout?'Đang đăng xuất':'Cập nhật model GPT',
    `<div class="loading"><span class="spinner"></span>${login?'Đang chờ xác nhận trên trình duyệt…':logout?'Đang ngắt kết nối…':'Đang lấy model của tài khoản…'}</div>
    ${login?'<p class="help">Chọn tài khoản, cấp quyền dùng gói ChatGPT rồi quay lại WriteLab. Thời gian chờ còn <strong id="login-clock">05:00</strong>.</p>':''}`,
    login?'<button class="secondary" data-action="cancel">Hủy đăng nhập</button>':'','compact');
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
      dialog('Đã kết nối với ChatGPT',`<div class="welcome-plan">${icon('check',24)}<strong>Đang dùng gói ChatGPT</strong></div>
        <p>WriteLab đã tải ${activeProfile().models.length} model GPT. Lượt tạo đề, hỏi thêm và chấm bài sẽ dùng hạn mức hoặc tín dụng của gói ChatGPT.</p>
        ${usageLink()}`,'<button class="primary" data-action="welcomeDone">Chọn model</button>','compact');
    }else{
      settingsForm(reply.warning);
      if(!reply.warning)toast(logout?'Đã đăng xuất trên máy này.':login?'Đã kết nối ChatGPT.':'Đã cập nhật danh sách model.');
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
      if(!prefs.model)throw new Error('Hãy chọn hoặc nhập mã model GPT.');
    }else if(plan){
      prefs.profile=draftProfile;
      if(!prefs.model){
        if(afterSettings)throw new Error('Vui lòng kết nối ChatGPT trước.');
        prefs.targetOnly=true;
      }
    }else{
      Object.assign(prefs,{key:$('#key').value.trim(),persist:$('#persist').checked});
      if(afterSettings&&!prefs.key&&!settings.keySource)throw new Error('Vui lòng nhập OpenAI API key.');
    }
  }
  updateSettings(await rpc('settings',prefs));
  if(full&&afterSettings){
    if(afterSettings==='grade')gradeDialog(gradeSubmitted);
    else if(afterSettings==='hints'){closeDialog();await askHint();}
    else newDialog();
  }else{closeDialog();toast('Đã lưu cài đặt.');}
}
function planFailure(error){
  if(!usingPlan())return false;
  if(error.message.includes('giới hạn sử dụng ChatGPT')){
    dialog('Giới hạn sử dụng ChatGPT',`<p>${esc(error.message)}</p><p class="help">Yêu cầu đã dừng. WriteLab không chuyển sang API Key.</p>`,
      buttons('usagePage','Quản lý hạn mức ↗'),'compact');
    return true;
  }
  if(error.message.includes('đăng nhập lại')||error.message.includes('Chưa được phép dùng gói')){
    showSettings();settingsForm(error.message);return true;
  }
  return false;
}

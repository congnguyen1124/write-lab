// Router credentials are entered only here. Stored secrets never return to WebKit.
let routerChoices=[], routerFocus=-1;
function routerForm(){
  const r=settings.router;
  const local=r.local&&r.installed;
  routerChoices=[...r.models];
  dialog('Cài đặt',`${providerTabs()}
    <div class="router-box">
      <div class="router-line"><label class="router-location">Máy chủ
        <select id="router-location">
          <option value="local" ${local?'selected':''} ${r.installed?'':'disabled'}>Trên Mac · WriteLab${r.installed?'':' (chưa cài)'}</option>
          <option value="custom" ${local?'':'selected'}>9Router có sẵn</option>
        </select></label>
        <div class="router-actions" id="router-controls">
          <button class="secondary" data-action="routerStart">Mở Dashboard ↗</button>
          <button class="link danger" id="router-stop" data-action="routerStop" ${r.running?'':'hidden'}>Dừng</button>
        </div>
      </div>
      <label id="router-host-label">Địa chỉ API
        <input id="router-base" value="${esc(r.base)}" spellcheck="false" autocorrect="off" autocomplete="off" placeholder="https://router.example.com/v1">
      </label>
      <small id="router-local-tip">Chạy tại 127.0.0.1:20128. Kết nối nguồn GPT trong Dashboard → Providers.</small>
      <label>API key của 9Router <span class="subtle">· Nếu máy chủ yêu cầu</span>
        <input id="router-key" type="password" autocomplete="off" autocorrect="off" spellcheck="false"></label>
      <div class="router-key-options">
        <label class="checkbox"><input type="checkbox" id="router-persist" checked>Lưu vào macOS Keychain</label>
        <button id="router-forget" class="link danger" data-action="routerForget">Gỡ key đã lưu</button>
      </div>
    </div>
    <div class="router-model-row">
      <label class="router-combo">Model GPT <span class="subtle" id="router-count"></span>
        <div class="router-input"><input id="model" value="${esc(r.model)}" placeholder="Tìm hoặc nhập mã model GPT" spellcheck="false" autocorrect="off" autocomplete="off"
           role="combobox" aria-label="Model GPT" aria-controls="router-results" aria-expanded="false">
           <button class="icon-btn" data-action="routerList" aria-label="Xem danh sách model">${icon('down',16)}</button></div>
      </label>
      <label>Band mục tiêu<select id="target">${targetOptions()}</select></label>
    </div>
    <div id="router-results" role="listbox" aria-label="Danh sách model 9Router" hidden></div>
    <div class="router-actions">
      <button class="primary" data-action="routerModels">${icon('history',16)}Tải model</button>
      <button class="secondary" data-action="routerProbe" title="Gửi một yêu cầu kiểm tra ngắn, có thể tính phí">Thử model</button>
      <button class="link" id="router-cancel" data-action="cancel" hidden>Dừng chờ</button>
    </div>
    <div id="router-message" role="status"></div>
    <p class="help">Tải danh sách không xác nhận quyền sử dụng. Thử model gửi một câu kiểm tra, có thể tính phí. Khi chấm, bài viết đi qua 9Router và nhà cung cấp bạn chọn.</p>
    <div class="profile-links">
      <button class="link" data-action="template:teacher">${icon('book',16)}Phong cách giáo viên (.md)${icon('arrow',15)}</button>
      <button class="link" data-action="template:settings">${icon('file',16)}Chỉnh hướng dẫn tạo đề (.md)${icon('arrow',15)}</button>
    </div>`,buttons('saveSettings',afterSettings?'Lưu và tiếp tục':'Lưu cài đặt'),'connection-dialog router-dialog');
  $('#target').value=String(draftTarget);
  $('#target').onchange=e=>draftTarget=Number(e.target.value);
  const location=$('#router-location'),base=$('#router-base'),key=$('#router-key'),model=$('#model');
  function address(changed){
    const managed=location.value==='local';
    $('#router-controls').hidden=!managed;
    $('#router-local-tip').hidden=!managed;
    $('#router-host-label').hidden=managed;
    if(managed)base.value='http://127.0.0.1:20128/v1';
    const same=managed===r.local&&base.value.trim()===r.base;
    key.placeholder=same&&r.hasKey?'Để trống để giữ key đã lưu':'Nhập key riêng của 9Router';
    $('#router-forget').hidden=!same||!r.keyMode;
    if(changed){
      key.value='';
      model.value=same?r.model:'';
      routerChoices=same?[...r.models]:[];
      routerMessage('');routerCloseList();
    }
    routerCount();
  }
  location.onchange=()=>{base.value=r.base;address(true);};
  base.oninput=()=>address(true);
  key.oninput=()=>{routerMessage('');routerChoices=[];routerCount();routerCloseList();};
  address(false);
  model.oninput=()=>{routerMessage('');routerList(model.value);};
  model.onclick=()=>routerList('');
  model.onkeydown=e=>{
    if(e.key==='Escape'&&!$('#router-results').hidden){e.preventDefault();routerCloseList();return;}
    if(e.key==='Enter'&&routerFocus>=0){
      e.preventDefault();$$('#router-results button')[routerFocus]?.click();return;
    }
    if(!['ArrowDown','ArrowUp'].includes(e.key))return;
    e.preventDefault();
    if($('#router-results').hidden)routerList('');
    const rows=$$('#router-results button');
    if(!rows.length)return;
    routerFocus=Math.min(rows.length-1,Math.max(0,routerFocus+(e.key==='ArrowDown'?1:-1)));
    rows.forEach((row,i)=>row.classList.toggle('highlighted',routerFocus===i));
    rows[routerFocus].scrollIntoView({block:'nearest'});
  };
  modal.onmousedown=e=>{if(!e.target.closest('#router-results,.router-combo'))routerCloseList();};
}
function routerCloseList(){
  if(!$('#router-results'))return;
  $('#router-results').hidden=true;
  $('#model').setAttribute('aria-expanded','false');
  routerFocus=-1;
}
function routerCount(){
  $('#router-count').textContent=routerChoices.length?'· '+routerChoices.length+' lựa chọn':'';
}
function routerList(query){
  const results=$('#router-results');
  if(!routerChoices.length){routerCloseList();return;}
  const needle=query.toLowerCase().trim();
  routerFocus=-1;
  results.innerHTML=routerChoices.map((m,i)=>m.toLowerCase().includes(needle)?
    `<button role="option" aria-selected="${m===$('#model').value}" data-action="routerPick:${i}">${esc(m)}</button>`:'').join('')
    ||'<small>Không có trong danh sách. Bạn có thể nhập mã GPT đầy đủ.</small>';
  results.hidden=false;
  $('#model').setAttribute('aria-expanded','true');
  results.scrollIntoView({block:'nearest'});
}
function routerData(){
  return {base:$('#router-base').value.trim(),local:$('#router-location').value==='local',model:$('#model').value.trim(),
    key:$('#router-key').value.trim(),persist:$('#router-persist').checked,models:routerChoices};
}
function routerMessage(message,kind=''){
  const node=$('#router-message');
  if(!node)return;
  node.className=kind;
  node.textContent=message;
  if(message)node.scrollIntoView({block:'nearest'});
}
async function routerAction(act,a){
  if(act==='routerList'){if($('#router-results').hidden)routerList('');else routerCloseList();return;}
  if(act==='routerPick'){
    $('#model').value=routerChoices[Number(a)];
    routerMessage('');routerCloseList();return;
  }
  if(act==='routerForget'){
    dialog('Gỡ key của 9Router?', '<p>Key được gỡ khỏi WriteLab trên máy này. Kết nối của nhà cung cấp trong Dashboard vẫn được giữ.</p>',buttons('routerClear','Gỡ key','backSettings'),'compact');
    return;
  }
  if(act==='routerClear'){
    updateSettings(await rpc('clearRouterKey'));routerForm();return;
  }
  if(hintRequest){toast('Hãy đợi yêu cầu đang chạy hoàn tất.',true);return;}
  const data=routerData();
  routerCloseList();
  busy=true;
  const controls=$$('#modal button:not(:disabled),#modal input:not(:disabled),#modal select:not(:disabled)');
  controls.forEach(n=>n.disabled=true);
  const cancel=$('#router-cancel');
  cancel.hidden=!['routerModels','routerProbe'].includes(act);
  cancel.disabled=false;
  routerMessage({routerStart:'Đang mở 9Router trên Mac…',routerStop:'Đang dừng 9Router…',
                 routerModels:'Đang tải model GPT…',routerProbe:'Đang gửi yêu cầu thử. Không gửi bài viết…'}[act]);
  try{
    const result=await rpc(act,act==='routerStart'||act==='routerStop'?{}:data);
    if(act==='routerModels'){
      routerChoices=result;routerCount();
      routerMessage('Đã tải '+result.length+' model GPT. Chọn đúng nguồn bạn đã kết nối trong Providers.','success');
      routerList('');
    }else if(act==='routerProbe'){
      routerMessage('Đã nhận JSON hợp lệ từ '+data.model+'. Bấm Lưu cài đặt để sử dụng.','success');
    }else if(act==='routerStart'){
      if(!await rpc('routerDashboard'))throw new Error('Không mở được trình duyệt. Truy cập http://127.0.0.1:20128/dashboard.');
      routerMessage('Dashboard đã mở. Chọn Providers để kết nối GPT, sau đó bấm Tải model.','success');
    }else routerMessage('Đã dừng 9Router trên Mac. Router sẽ bật lại khi bạn gửi yêu cầu qua kết nối này.');
  }catch(e){routerMessage(e.message,'warning');}
  finally{
    busy=false;
    controls.forEach(n=>n.disabled=false);cancel.hidden=true;
    settings=await rpc('getSettings');
    if($('#router-stop'))$('#router-stop').hidden=!settings.router.running;
  }
}

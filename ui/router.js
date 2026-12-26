// Router credentials are entered only here. Stored secrets never return to WebKit.
let routerChoices=[], routerFocus=-1;
function routerForm(){
  const r=settings.router;
  const local=r.local&&r.installed;
  routerChoices=[...r.models];
  dialog(tr('settings'),`${displayControls()}${providerTabs()}
    <div class="router-box">
      <div class="router-line"><label class="router-location">${tr('server')}
        <select id="router-location">
          <option value="local" ${local?'selected':''} ${r.installed?'':'disabled'}>${tr('localServer')}${r.installed?'':` ${tr('notInstalled')}`}</option>
          <option value="custom" ${local?'':'selected'}>${tr('existingRouter')}</option>
        </select></label>
        <div class="router-actions" id="router-controls">
          <button class="secondary" data-action="routerStart">${tr('dashboard')}</button>
          <button class="link danger" id="router-stop" data-action="routerStop" ${r.running?'':'hidden'}>${tr('stopServer')}</button>
        </div>
      </div>
      <label id="router-host-label">${tr('endpoint')}
        <input id="router-base" value="${esc(r.base)}" spellcheck="false" autocorrect="off" autocomplete="off" placeholder="https://router.example.com/v1">
      </label>
      <small id="router-local-tip">${tr('localHelp')}</small>
      <label>${tr('routerKey')} <span class="subtle">${tr('ifRequired')}</span>
        <input id="router-key" type="password" autocomplete="off" autocorrect="off" spellcheck="false"></label>
      <div class="router-key-options">
        <label class="checkbox"><input type="checkbox" id="router-persist" checked>${tr('storeKey')}</label>
        <button id="router-forget" class="link danger" data-action="routerForget">${tr('forget')}</button>
      </div>
    </div>
    <div class="router-model-row">
      <label class="router-combo">${tr('model')} <span class="subtle" id="router-count"></span>
        <div class="router-input"><input id="model" value="${esc(r.model)}" placeholder="${tr('searchModels')}" spellcheck="false" autocorrect="off" autocomplete="off"
           role="combobox" aria-label="${tr('model')}" aria-controls="router-results" aria-expanded="false">
           <button class="icon-btn" data-action="routerList" aria-label="${tr('showModels')}">${icon('down',16)}</button></div>
      </label>
      <label>${tr('bandTarget')}<select id="target">${targetOptions()}</select></label>
    </div>
    <div id="router-results" role="listbox" aria-label="${tr('routerList')}" hidden></div>
    <div class="router-actions">
      <button class="primary" data-action="routerModels">${icon('history',16)}${tr('loadModels')}</button>
      <button class="secondary" data-action="routerProbe" title="${tr('probeHelp')}">${tr('testModel')}</button>
      <button class="link" id="router-cancel" data-action="cancel" hidden>${tr('stop')}</button>
    </div>
    <div id="router-message" role="status"></div>
    <p class="help">${tr('routerHelp')}</p>
    <div class="profile-links">
      <button class="link" data-action="template:teacher">${icon('book',16)}${tr('teacherLink')}${icon('arrow',15)}</button>
      <button class="link" data-action="template:settings">${icon('file',16)}${tr('examLink')}${icon('arrow',15)}</button>
    </div>`,buttons('saveSettings',afterSettings?tr('saveContinue'):tr('saveSettings')),'connection-dialog router-dialog');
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
    key.placeholder=same&&r.hasKey?tr('retainKey'):tr('enterRouterKey');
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
  $('#router-count').textContent=routerChoices.length?'· '+routerChoices.length+` ${tr('choices')}`:'';
}
function routerList(query){
  const results=$('#router-results');
  if(!routerChoices.length){routerCloseList();return;}
  const needle=query.toLowerCase().trim();
  routerFocus=-1;
  results.innerHTML=routerChoices.map((m,i)=>m.toLowerCase().includes(needle)?
    `<button role="option" aria-selected="${m===$('#model').value}" data-action="routerPick:${i}">${esc(m)}</button>`:'').join('')
    ||`<small>${tr('unlisted')}</small>`;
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
    dialog(tr('removeRouterKey'), `<p>${tr('routerRemoveHelp')}</p>`,buttons('routerClear',tr('removeKey'),'backSettings'),'compact');
    return;
  }
  if(act==='routerClear'){
    updateSettings(await rpc('clearRouterKey'));routerForm();return;
  }
  if(hintRequest){toast(tr('waitActive'),true);return;}
  const data=routerData();
  routerCloseList();
  busy=true;
  const controls=$$('#modal button:not(:disabled),#modal input:not(:disabled),#modal select:not(:disabled)');
  controls.forEach(n=>n.disabled=true);
  const cancel=$('#router-cancel');
  cancel.hidden=!['routerModels','routerProbe'].includes(act);
  cancel.disabled=false;
  routerMessage({routerStart:tr('startingServer'),routerStop:tr('stoppingServer'),
                 routerModels:tr('loadingModels'),routerProbe:tr('probing')}[act]);
  try{
    const result=await rpc(act,act==='routerStart'||act==='routerStop'?{}:data);
    if(act==='routerModels'){
      routerChoices=result;routerCount();
      routerMessage(`${tr('loaded')} `+result.length+` ${tr('providerHint')}`,'success');
      routerList('');
    }else if(act==='routerProbe'){
      routerMessage(`${tr('validResponse')} `+data.model+tr('saveToUse'),'success');
    }else if(act==='routerStart'){
      if(!await rpc('routerDashboard'))throw new Error(tr('browserError'));
      routerMessage(tr('dashboardOpened'),'success');
    }else routerMessage(tr('serverStopped'));
  }catch(e){routerMessage(e.message,'warning');}
  finally{
    busy=false;
    controls.forEach(n=>n.disabled=false);cancel.hidden=true;
    settings=await rpc('getSettings');
    if($('#router-stop'))$('#router-stop').hidden=!settings.router.running;
  }
}

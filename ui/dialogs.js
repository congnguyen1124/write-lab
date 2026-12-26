const newRequest=()=>({topic:'',kind:'random',mode:'both',essay_kind:'random'});
let templateData, draftRequest=newRequest(), afterSettings='', templateKind='exam';
function dialog(title,body,actions='',size=''){
  pageFind.close(false);hideDetail();
  if($('#toast'))document.body.append($('#toast'));
  modal.onmousedown=null;
  modal.className=size;
  modal.innerHTML=`<div class="dialog-title"><h2 id="dialog-title">${esc(title)}</h2>${busy?'':button('close','close',tr('close'))}</div>
    <div class="dialog-body">${body}</div>${actions?`<div class="dialog-actions">${actions}</div>`:''}`;
  if(!modal.open)modal.showModal();
  trackWriting();
  modal.querySelector('[autofocus]')?.focus();
}
function closeDialog(){
  pageFind.close(false);
  const t=$('#toast');
  if(t)document.body.append(t);
  modal.close();
  modal.innerHTML='';trackWriting();
}
modal.addEventListener('cancel',e=>{e.preventDefault();if(!busy)closeDialog();});
function buttons(action,label,back='close',glyph=''){
  return `<button class="secondary" data-action="${back}">${back==='close'?tr('cancel'):tr('back')}</button><button class="primary" data-action="${action}">${glyph?icon(glyph,17):''}${esc(label)}</button>`;
}
function targetOptions(){
  return Array.from({length:17},(_,i)=>9-i*.5).map(b=>`<option value="${b}" ${b===settings.target?'selected':''}>${asBand(b)}</option>`).join('');
}
function newDialog(){
  if(!essayFormats){
    dialog(tr('newTest'),`<p class="help first">${tr('serverUpgrade')}</p>`, '', 'compact');
    return;
  }
  const options=(formats,selected)=>[['random',tr('random')],...Object.entries(formats)].map(([k,label])=>
    `<option value="${k}" ${selected===k?'selected':''}>${esc(label)}</option>`).join('');
  dialog(tr('newTest'),`<div class="segments test-mode" role="group" aria-label="${tr('practiceMode')}">
      <button type="button" data-mode="both">${icon('book',17)} Task 1 + Task 2</button>
      <button type="button" data-mode="task2">${icon('pen',17)} ${tr('soloMode')}</button>
    </div>
    <p class="help first" id="mode-help" aria-live="polite"></p>
    <label>${tr('topic')} <span class="subtle">${tr('optional')}</span>
    <textarea id="topic" autofocus rows="3" maxlength="800" placeholder="${tr('topicHint')}">${esc(draftRequest.topic)}</textarea></label>
    <div class="format-fields">
      <label id="task1-format">${tr('chartType')}<select id="kind">${options(kinds,draftRequest.kind)}</select></label>
      <label>${tr('essayType')}<select id="essay-kind">${options(essayFormats,draftRequest.essay_kind)}</select></label>
    </div>
    <p class="help" id="kind-help" aria-live="polite" hidden></p>
    <p class="help essay-example" id="essay-help" lang="en" aria-live="polite" hidden></p>
    <button class="link" data-action="template:new">${icon('file',16)}${tr('examLink')}${icon('arrow',15)}</button>
    <p class="help">${settings.ready?esc(selectedName())+' · '+billingLabel()+` ${tr('singleRequest')}`:tr('newConnect')}</p>`,
    buttons('generate',settings.ready?tr('create'):tr('connect'),'close','spark'),'new-exam');
  const kind=$('#kind'),help=$('#kind-help'),modes=$$('.test-mode button');
  function changeMode(mode){
    const solo=mode==='task2';
    for(const b of modes){
      const active=b.dataset.mode===mode;
      b.classList.toggle('selected',active);
      b.setAttribute('aria-pressed',String(active));
    }
    $('#mode-help').textContent=tr(solo?'soloHelp':'newHelp');
    $('#task1-format').hidden=solo;
    kind.disabled=solo;
    kind.onchange();
    const action=$('[data-action="generate"]');
    if(settings.ready)action.innerHTML=icon('spark',17)+tr(solo?'createSolo':'create');
  }
  kind.onchange=()=>{
    help.hidden=kind.disabled||!['process','map'].includes(kind.value);
    help.textContent=help.hidden?'':tr(kind.value+'Help');
  };
  const essay=$('#essay-kind'),example=$('#essay-help');
  essay.onchange=()=>{
    example.hidden=essay.value==='random';
    example.textContent=example.hidden?'':tr('stem_'+essay.value);
  };
  essay.onchange();
  for(const b of modes)b.onclick=()=>changeMode(b.dataset.mode);
  changeMode(draftRequest.mode);
}
let sourceGrade=null;
function gradeDialog(submitted=false,gradeId=null){
  sourceGrade=gradeId;
  const earlier=gradeId!=null?item.grades[task].find(g=>g.id===gradeId):null;
  if(gradeId!=null&&!earlier)throw new Error(tr('missingEssay'));
  gradeSubmitted=submitted;
  const n=total(earlier?earlier.answers:(submitted?item.timer.snapshot:item.answers)[task]), min=taskMin(task);
  if(!n){toast(tr('writeFirst'),true);$('.fields textarea,#external-essay')?.focus();return;}
  if(!settings.ready){showSettings('grade');return;}
  dialog((earlier?`${tr('regradeTask')} `:`${tr('gradeTask')} `)+task+(earlier?' · '+dateLabel(earlier.created):submitted?` ${tr('submittedTag')}`:item.timer?.submitted?` ${tr('currentTag')}`:''),`<p>${earlier?`${tr('keepVersions')} `:''}${tr('essayLength')} <b>${n} ${tr('words')}</b>${tr('rubricIntro')} ${task==='1'?'TA':'TR'}${tr('rubricDetails')} <b>${asBand(settings.target)}</b>.</p>
    ${n<min?`<p class="callout">${tr('shortBy')} ${min-n} ${tr('shortNotice')}</p>`:''}
    <p class="help">${tr('sendTask')} ${task} ${tr('to')} ${esc(selectedName())} · ${billingLabel()}${tr('gradeNote')}</p>`,
    buttons('doGrade',earlier?tr('regrade'):tr('gradeEssay'),'close','spark'),'compact');
}
function zoom(){
  dialog(kinds[activeExam().chart.kind],chartHTML(activeExam().chart,bigTable,true),'','wide');
}
function captureNew(){
  if($('#topic'))draftRequest={topic:$('#topic').value,kind:$('#kind').value,
    mode:$('.test-mode .selected').dataset.mode,essay_kind:$('#essay-kind').value};
}
let backTo='';
async function editTemplate(from){
  backTo=from;
  templateKind=from==='teacher'?'teacher':'exam';
  captureNew();
  templateData=await rpc('template',{kind:templateKind});
  const teacher=templateKind==='teacher';
  dialog(teacher?tr('teacher'):tr('examRules'),`<p class="help first">${teacher?tr('teacherHelp'):tr('promptHelp')}</p>
    <textarea id="template" maxlength="12000" spellcheck="false" aria-label="${tr('markdown')}">${esc(templateData.text)}</textarea>
    <p class="file-path">${esc(templateData.path)}</p>
    <button class="link" data-action="restoreTemplate">${icon('history',15)}${tr('restore')}</button>`,
    buttons('saveTemplate',tr('savePrompt'),'backTemplate'),'large');
}
function pasteDialog(){
  dialog(tr('importText'),`<p class="help first">${tr('pasteHelp')} ${sections[task].join(', ')}${tr('overwrite')} ${task}.</p><textarea id="paste" lang="en" writingsuggestions="false" spellcheck="false" autocomplete="off" autocorrect="off" autocapitalize="off" rows="10" autofocus placeholder="${tr('pasteHere')}"></textarea>`,
    buttons('doPaste',tr('split')),'large');
}
async function aiAction(action){
  if(hintRequest){toast(tr('hintBusy'),true);return;}
  await flush();
  busy=true;
  const grading=action==='grade',solo=draftRequest.mode==='task2';
  dialog(grading?`${tr('grading')} `+task:tr('generating'),`<div class="loading"><span class="spinner"></span>${esc(settings.model)} ${tr('working')}</div><p class="help">${grading?tr('localSaved'):tr(solo?'readySolo':'readyHelp')} ${tr('cancelUsage')}</p>`,
    `<button class="secondary" data-action="cancel">${tr('stop')}</button>`,'compact');
  try{
    const result=await rpc(action,grading?{id:item.id,task,revision:item.revision,submitted:gradeSubmitted,grade_id:sourceGrade}:draftRequest);
    closeDialog();
    useItem(result,grading?task:result.current);
    if(grading)review();
    else{draftRequest=newRequest();renderWrite();toast(tr(solo?'createdSolo':'created'));}
  }catch(e){
    busy=false;
    if(planFailure(e))return;
    if(grading)gradeDialog(gradeSubmitted,sourceGrade);else newDialog();
    fail(e);
  }finally{busy=false;}
}
async function dialogAction(act,a){
  if(act.startsWith("router"))return routerAction(act,a);
  switch(act){
    case 'close':closeDialog();break;
    case 'settings':showSettings();break;
    case 'keyPage':await rpc('keyPage');break;
    case 'goal':
      dialog(tr('bandTarget'),`<label>${tr('rewriteTarget')}<select id="target">${targetOptions()}</select></label><p class="help">${tr('targetHelp')}</p>`,buttons('saveGoal',tr('saveTarget')),'compact');break;
    case 'saveGoal':case 'saveSettings':await savePreferences(act==='saveSettings');break;
    case 'provider':draftProvider=a;settingsForm();break;
    case 'login':case 'addAccount':case 'refreshModels':case 'logout':await accountAction(act);break;
    case 'usagePage':await rpc('usagePage');break;
    case 'welcomeDone':settingsForm();break;
    case 'askLogout':
      dialog(tr('logoutTitle'), `<p>${tr('logoutHelp')}</p>`,
        buttons('logout',tr('signOut'),'welcomeDone'),'compact');break;
    case 'clearKey':
      dialog(tr('removeKeyTitle'),`<p>${tr('removeKey')} ${settings.keySource==='session'?tr('fromSession'):tr('fromKeychain')}${tr('keepEssays')}</p>`,buttons('confirmClear',tr('deleteKey'),'backSettings'),'compact');break;
    case 'backSettings':settingsForm();break;
    case 'confirmClear':updateSettings(await rpc('clearKey'));settingsForm();break;
    case 'new':newDialog();break;
    case 'generate':
      captureNew();
      if(!settings.ready)showSettings('new');else await aiAction('generate');
      break;
    case 'grade':gradeDialog();break;
    case 'doGrade':await aiAction('grade');break;
    case 'cancel':await rpc('cancel');break;
    case 'template':await editTemplate(a);break;
    case 'restoreTemplate':$('#template').value=templateData.default;break;
    case 'saveTemplate':await rpc('writeTemplate',{kind:templateKind,text:$('#template').value});
    // Return to the form that opened the editor.
    case 'backTemplate':if(backTo==='new')newDialog();else settingsForm();break;
    case 'paste':pasteDialog();break;
    case 'doPaste':{
      const text=$('#paste').value.trim();
      let paras=text.split(/\n\s*\n/);
      if(paras.length===1)paras=text.split(/\n/);
      if(paras.length!==4||!paras.every(s=>s.trim()))throw new Error(tr('fourParagraphs'));
      item.answers[task]=paras.map(p=>p.trim());
      touch(true);await startExam();closeDialog();renderWrite();await flush();break;
    }
    case 'keep':
      if(demo||!tried.size)return;
      dialog(tr('useCorrection'),`<p>${tr('replaceDraft')} ${task} ${tr('applyChanges')} ${tried.size} ${tr('replaceHelp')}</p>`,
        buttons('confirmKeep',tr('useRevision')),'compact');break;
    case 'confirmKeep':
      if(demo||!tried.size)return;
      item.answers[task]=revisedAnswers();touch(true);await flush();
      closeDialog();renderWrite();toast(tr('revisionSaved'));break;
  }
}

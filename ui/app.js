'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const topbar=$('#top'), main=$('#main'), modal=$('#modal');
const pending=new Map();
let nextId=0;
function rpc(action,data={}) {
  if(browserRPC)return browserRPC(action,data);
  return new Promise((resolve,reject)=>{
    const id=++nextId;
    pending.set(id,{resolve,reject});
    window.webkit.messageHandlers.writing.postMessage(JSON.stringify([id,action,data]));
  });
}
window.receive=(id,result,error)=>{
  const call=pending.get(id);
  if (!call) return;
  pending.delete(id);
  if(error) call.reject(new Error(error)); else call.resolve(result);
};
let toastTimer;
function toast(message,isError=false){
  const t=$('#toast');
  t.className='visible'+(isError?' error':'');
  t.textContent=message;
  if(modal.open)modal.append(t);else document.body.append(t);
  clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>{t.className='';},isError?6500:2800);
}
const fail=err=>toast(err.message||tr('tryAgain'),true);
let settings, item, sections, instructions, essayFormats, demo=null;
let task='1', page='write', focusMode=false, asTable=false, bigTable=false;
let dirty=0, saved=0, saving=null, saveTimer, editedAt=null;
let busy=false;
const taskMin=t=>t==='1'?150:250;
const asBand=v=>Number(v).toFixed(1);
const wc=s=>(s.match(/[\p{L}\p{N}]+(?:['’.-][\p{L}\p{N}]+)*/gu)||[]).length;
const total=paragraphs=>paragraphs.reduce((n,p)=>n+wc(p),0);
const activeItem=()=>demo||item;
const activeExam=()=>activeItem().exam;
const dateLabel=n=>new Date(n).toLocaleString(localRegion(),{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'});
function header(){
  pageFind.close(false);hideDetail();
  const external=page==='intake'||page==='external'||(page==='review'&&!demo&&item.source==='external');
  topbar.innerHTML=`<div class="brand"><img src="logo.svg" width="34" height="34" alt="">WriteLab</div>
    <div class="separator"></div>
    <nav><button data-action="practice" class="${!external&&page!=='history'?'active':''}">${icon('write')}${tr('practice')}</button>
    <button data-action="intake" class="${external?'active':''}">${icon('spark')}${tr('gradeEssay')}</button>
    <button data-action="history" class="${page==='history'?'active':''}">${icon('history')}${tr('history')}</button></nav>
    <div class="grow"></div>
    ${button('find','search',tr('findPage')+' (⌘F)')}
    ${connectionButton()}
    <button class="muted-btn" title="${tr('settings')}" aria-label="${tr('settings')}" data-action="settings">${icon('gear',19)}${tr('settings')}</button>
    <button class="primary" data-action="new">${icon('plus')}${tr('newTest')}</button>`;
}
function taskTabs(){
  if(soloEssay())return `<span class="solo-task">${icon('pen',17)} Task 2 ${item.grades['2'].length?icon('check',14):''}</span>`;
  return `<div class="segments task-tabs" aria-label="${tr('chooseTask')}">${['1','2'].map(t=>`<button class="${t===task?'selected':''}" aria-pressed="${t===task}" data-action="task:${t}">${icon(t==='1'?'chart':'text',17)}Task ${t}${item.grades[t].length?icon('check',14):''}</button>`).join('')}</div>`;
}
function goal(){
  return `<button class="goal" data-action="goal" title="${tr('changeTarget')}">${icon('goal',19)}${tr('target')} <b>${asBand(settings.target)}</b> ${icon('down',14)}</button>`;
}
function saveState(label,warning=false){
  const node=$('#save-state');
  if(node){
    node.classList.toggle('warning',warning);
    node.innerHTML=icon(warning?'info':'cloud',17)+esc(label);
    if(warning)node.innerHTML+=`<button class="link" data-action="reloadDraft">${tr('reloadDraft')}</button>`;
  }
}
function touch(typing=false){
  if(typing)editedAt=Date.now();
  dirty++;
  saveState(tr('saving'));
  clearTimeout(saveTimer);
  saveTimer=setTimeout(()=>flush().catch(fail),item.timer&&!item.timer.submitted&&timeLeft()<=2?0:550);
}
async function flush(){
  if(intakeChanged||intakeSaving)await flushIntake();
  trackWriting();
  clearTimeout(saveTimer);saveTimer=null;
  if(starting)await starting;
  while(saving)await saving;
  if(saved===dirty)return;
  const gen=dirty;
  const record=item;
  saving=rpc('save',{test_id:item.id,revision:item.revision,answers:item.answers,
    elapsed:item.elapsed,current:task,edited_at:editedAt}).then(rev=>{
      record.revision=rev;
      saved=gen;
      saveState(tr('saved'));
    }).catch(e=>{saveState(tr('unsaved'),true);throw e;}).finally(()=>{saving=null;});
  await saving;
  if(saved!==dirty)await flush();
}
function promptHTML(){
  const e=item.exam, one=task==='1';
  return `<div class="card-head"><h2>${icon('book',21)}${tr('essayPrompt')}</h2><div class="question-meta">${icon('clock',15)}${one?'20':'40'} ${tr('minutes')}<span class="dot"></span>${tr('minimum')} ${taskMin(task)} ${tr('words')}</div></div>
    <div class="prompt-body">
    <div class="question">${esc(e['task'+task])}</div>
    <p class="instruction">${esc(instructions[task])}</p>
    ${one?`<div id="chart-slot">${chartHTML(e.chart,asTable)}</div>`:`<div class="essay-note">${icon('info')}<div><strong>${esc(e.essay_type)}</strong><p>${tr('essayTip')}</p></div></div>`}
    </div>`;
}
function editorHTML(){
  const grades=item.grades[task];
  return `<div class="card-head"><h2>${icon('pen',20)}${tr('yourEssay')}</h2><div class="editor-tools">
    <span id="word-count"></span><span class="divider"></span>
    ${button('paste','file',tr('importText'),'icon-btn',17)}
    ${button('focus',focusMode?'shrink':'expand',focusMode?tr('showPrompt'):tr('focus'),'icon-btn',17)}</div></div>
    <div class="fields">${sections[task].map((s,i)=>`<div class="field ${s.startsWith('Body')?'body-field':''}">
      <label for="paragraph-${i}">${s}<span id="count-${i}"></span></label>
      <textarea id="paragraph-${i}" lang="en" autocomplete="off" writingsuggestions="false" spellcheck="false" autocorrect="off" autocapitalize="off" data-index="${i}" placeholder="${tr('paragraphPlaceholder')}"></textarea></div>`).join('')}</div>
    <div class="editor-bottom"><span id="save-state"></span><div class="grow"></div>
      ${grades.length?`<button class="link" data-action="review">${tr('resultLink')} ${asBand(grades[0].result.band)}</button>`:''}
      <button class="secondary" data-action="save">${icon('save',17)}${tr('saveEssay')}</button>
      <button class="primary grade" data-action="grade">${icon('spark',18)}${tr('gradeEssay')}</button></div>`;
}
function count(){
  const n=total(item.answers[task]), minimum=taskMin(task);
  $('#word-count').innerHTML=`<b class="${n>=minimum?'success':''}">${n}</b> / ${minimum} ${tr('words')}`;
  for(let i=0;i<4;i++){
    const n=wc(item.answers[task][i]);
    $('#count-'+i).textContent=n?n+` ${tr('words')}`:'';
  }
}
function sizeArea(area){
  const scroll=area.closest('.fields');
  const top=scroll.scrollTop;
  area.style.height='0px';
  area.style.height=Math.max(area.scrollHeight+2,area.parentElement.clientHeight-area.offsetTop-1)+'px';
  scroll.scrollTop=top;
}
function fitAreas(){
  const fields=$('.fields');
  if(!fields)return;
  const cs=getComputedStyle(fields);
  const available=fields.clientHeight-4*fields.querySelector('label').offsetHeight
    -3*parseFloat(cs.rowGap)-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom)-4;
  fields.style.setProperty('--short',Math.max(46,Math.floor(available*.195))+'px');
  fields.style.setProperty('--long',Math.max(67,Math.floor(available*.305))+'px');
  $$('.fields textarea').forEach(sizeArea);
}
window.addEventListener('resize',fitAreas);
function renderWrite(){
  if(item.source==='external')return externalForm(false);
  demo=null;
  page='write';
  header();
  main.className='workspace'+(focusMode?' focus-mode':'');
  const kind=task==='1'?kinds[item.exam.chart.kind]:item.exam.essay_type;
  main.innerHTML=`<div class="toolbar">${taskTabs()}<span class="type-label">${esc(kind)}${item.source==='sample'?`<span class="sample-source">${tr('sample')}</span>`:''}</span>
    <div class="grow"></div>${hintToggle()}${goal()}<div class="divider"></div>
    ${timerHTML()}</div>
    <div class="columns"><section class="card prompt">${hintOpen?hintsHTML():promptHTML()}</section><section class="card editor">${editorHTML()}</section></div>`;
  $$('.fields textarea').forEach((area,i)=>{
    area.value=item.answers[task][i];
    area.addEventListener('input',()=>{
      item.answers[task][i]=area.value;
      if(!item.timer && area.value)startExam().catch(fail);
      count(); sizeArea(area); touch(true);
      if(document.activeElement===area && area.selectionEnd===area.value.length){
        const parent=area.closest('.fields');
        const below=area.getBoundingClientRect().bottom-parent.getBoundingClientRect().bottom;
        if(below>0)parent.scrollTop+=below+10;
      }
    });
  });
  count();paintTimer();fitAreas();trackWriting();
  if(hintOpen)refreshHints();
  saveState(saved===dirty?tr('saved'):tr('saving'));
}
function useItem(value,t=value.current){
  item=value;task=t;
  item.current=t;
  dirty=saved=0;
  focusMode=asTable=hintOpen=false;editedAt=null;demo=null;
}
async function dispatch(action){
  const [act,a,b]=action.split(':');
  if(busy&&act!=='cancel')return;
  switch(act){
    case 'find':pageFind.open();break;
    case 'reloadDraft':
      dialog(tr('reloadDraft'),`<p>${tr('reloadNotice')}</p>`,
        `<button class="link" data-action="copyDraft">${icon('copy',16)}${tr('copyAll')}</button><div class="grow"></div>`+
        buttons('confirmReload',tr('reloadDraft')),'compact');break;
    case 'copyDraft':{
      const text=page==='intake'?[intake.question,intake.essay]:Object.values(item.answers).flat();
      await rpc('copy',{text:text.filter(Boolean).join('\n\n')});toast(tr('copied'));break;
    }
    case 'confirmReload':{
      if(saving||intakeSaving)return;
      if(page==='intake'){
        const fresh=await rpc('intake');
        intakeChanged=false;intake=fresh;closeDialog();externalForm(true);
      }else{
        const latest=await rpc('load',{id:item.id});
        closeDialog();useItem(latest,task);renderWrite();
      }
      break;
    }
    case 'practice':
      await flush();
      if(item.source==='external')useItem(await rpc('load'));
      renderWrite();break;
    case 'intake':await newIntake();break;
    case 'externalGrade':await saveExternal(true);break;
    case 'write': if(page==='review'&&demo)task=item.current; renderWrite();break;
    case 'history': await history();break;
    case 'historyTask':case 'versions':case 'viewVersion':case 'retryVersion':case 'gradeVersion':case 'startRewrite':
      await historyAction(act,a,b);break;
    case 'rewrite':rewriteDialog({id:item.id,external:item.source==='external',grade_id:gradeNow().id,count:total(gradeNow().answers)},task);break;
    case 'regrade':gradeDialog(false,gradeNow().id);break;
    case 'task':
      if(!examTasks().includes(a))break;
      if(task!==a){hintOpen=false;task=item.current=a;touch();renderWrite();} break;
    case 'timer':await examAction();break;
    case 'cancelHint':if(hintRequest)await rpc('cancel');closeDialog();break;
    case 'submit':await finaliseExam('submit');break;
    case 'submitted':submittedDialog(a);break;
    case 'retake':
      await flush();
      useItem(await rpc('retake',{id:item.id}));
      closeDialog();renderWrite();toast(tr('retakeOpened'));break;
    case 'gradeSubmitted':
      if(task!==a){task=item.current=a;hintOpen=false;renderWrite();}
      gradeDialog(true);break;
    case 'hintToggle':case 'hintOriginal':case 'askHint':case 'hintTab':case 'copyHint':
      await hintAction(act,a);break;
    case 'save':
      if(page==='intake'||page==='external'){await saveExternal(false);break;}
      if(page==='write'){touch();await flush();toast(tr('savedHistory'));}break;
    case 'focus':focusMode=!focusMode;hintOpen=false;renderWrite();break;
    case 'switchPlot':
      asTable=!asTable;$('#chart-slot').innerHTML=chartHTML(activeExam().chart,asTable);break;
    case 'zoom':bigTable=asTable;zoom();break;
    case 'switchBig':bigTable=!bigTable;zoom();break;
    case 'open': case 'result':
      if(modal.open)closeDialog();
      useItem(await rpc('load',{id:Number(a)}),b);
      if(act==='result')review();else renderWrite();break;
    case 'review':
      await flush();review();break;
    case 'demo':
      demo=await rpc('demo');review();break;
    default: if(!reviewAction(act,a,b))await dialogAction(act,a,b);
  }
}
document.addEventListener('mousedown',e=>{if(e.target.closest('[data-action="find"]'))e.preventDefault();});
document.addEventListener('click',e=>{
  const target=e.target.closest('[data-action]');
  if(target?.matches('article,mark')&&!getSelection().isCollapsed)return;
  if(target&&!target.disabled)dispatch(target.dataset.action).catch(fail);
});
window.shortcut=action=>{
  if(action==='find')return pageFind.open();
  if(action==='findNext'||action==='findPrevious')return pageFind.next(action==='findNext'?1:-1);
  if(!modal.open&&item)dispatch(action).catch(fail);
};
window.beforeQuit=async()=>{
  try{
    if(hintRequest){
      dialog(tr('waitingHints'), `<p>${tr('waitQuit')}</p>`,
        `<button class="secondary" data-action="close">${tr('wait')}</button><button class="primary" data-action="cancelHint">${tr('stop')}</button>`,'compact');
      rpc('quitAnswer',{ok:false});return;
    }
    if(busy){toast(tr('busyQuit'),true);rpc('quitAnswer',{ok:false});return;}
    if(item){await flush();}
    rpc('quitAnswer',{ok:true});
  }catch(e){fail(e);rpc('quitAnswer',{ok:false});}
};
window.addEventListener('DOMContentLoaded',async()=>{
  try{
    const config=await rpc('init');
    ({settings,sections,instructions,essayFormats}=config);applyLocale(config.strings);
    useItem(config.item);renderWrite();
  }catch(e){main.innerHTML=`<div class="empty">${esc(e.message)}</div>`;}
});

// Refresh a clean view when switching between the app and a browser tab. Never
// replace text typed while a read was in flight, or change the other window's active test.
let syncSequence=0;
async function syncWorkspace(){
  const ready=()=>item&&!busy&&!modal.open&&!saving&&!starting&&!syncing&&!hintRequest&&
    !intakeChanged&&!intakeSaving&&dirty===saved&&!$('#page-find')&&!$('#detail-popup');
  if(!ready())return;
  const seq=++syncSequence,record=item,view=page,generation=dirty,form=intake;
  const fresh=await rpc('sync',{id:item.id,intake:view==='intake'});
  if(seq!==syncSequence||!ready()||record!==item||page!==view||generation!==dirty||intake!==form)return;
  const different=(a,b)=>JSON.stringify(a)!==JSON.stringify(b);
  const changed=fresh.item.revision!==item.revision||['timer','grades','hints'].some(k=>different(item[k],fresh.item[k]));
  const preferences=different(fresh.settings,settings);
  const newIntake=view==='intake'&&intake?.revision!==fresh.intake.revision;
  if(view==='history'&&!preferences){
    if(changed)item=fresh.item;
    await showList();return;
  }
  if(!changed&&!preferences&&!newIntake)return;
  const grade=view==='review'?gradeNow().id:null;
  if(changed)item=fresh.item;
  if(preferences){settings=fresh.settings;applyLocale(fresh.strings);}
  if(newIntake)intake=fresh.intake;
  const scroll=main.scrollTop;
  if(view==='history')await history();
  else if(view==='review'){
    if(!demo)attempt=Math.max(0,item.grades[task].findIndex(g=>g.id===grade));
    header();renderReview();
  }else if(view==='intake'||view==='external')externalForm(view==='intake');
  else renderWrite();
  main.scrollTop=scroll;
}
window.addEventListener('focus',()=>syncWorkspace().catch(fail));

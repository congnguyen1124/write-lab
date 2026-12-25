'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const topbar=$('#top'), main=$('#main'), modal=$('#modal');
const pending=new Map();
let nextId=0;
function rpc(action,data={}) {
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
const fail=err=>toast(err.message||'Vui lòng thử lại.',true);
let settings, item, sections, instructions, demo=null;
let task='1', page='write', focusMode=false, asTable=false, bigTable=false;
let historyFilter='all', historySeq=0, historyTimer;
let dirty=0, saved=0, saving=null, saveTimer, editedAt=null;
let busy=false;
const taskMin=t=>t==='1'?150:250;
const asBand=v=>Number(v).toFixed(1);
const wc=s=>(s.match(/[\p{L}\p{N}]+(?:['’.-][\p{L}\p{N}]+)*/gu)||[]).length;
const total=paragraphs=>paragraphs.reduce((n,p)=>n+wc(p),0);
const activeItem=()=>demo||item;
const activeExam=()=>activeItem().exam;
const dateLabel=n=>new Date(n).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'});
function header(){
  topbar.innerHTML=`<div class="brand"><img src="logo.svg" width="34" height="34" alt="">WriteLab</div>
    <div class="separator"></div>
    <nav><button data-action="write" class="${page!=='history'?'active':''}">${icon('write')}Luyện viết</button>
    <button data-action="history" class="${page==='history'?'active':''}">${icon('history')}Lịch sử</button></nav>
    <div class="grow"></div>
    ${connectionButton()}
    <button class="muted-btn" data-action="settings">${icon('gear',19)}Cài đặt</button>
    <button class="primary" data-action="new">${icon('plus')}Tạo đề mới</button>`;
}
function taskTabs(){
  return `<div class="segments task-tabs" aria-label="Chọn bài">${['1','2'].map(t=>`<button class="${t===task?'selected':''}" aria-pressed="${t===task}" data-action="task:${t}">${icon(t==='1'?'chart':'text',17)}Task ${t}${item.grades[t].length?icon('check',14):''}</button>`).join('')}</div>`;
}
function goal(){
  return `<button class="goal" data-action="goal" title="Đổi band mục tiêu">${icon('goal',19)}Mục tiêu <b>${asBand(settings.target)}</b> ${icon('down',14)}</button>`;
}
function saveState(label,warning=false){
  const node=$('#save-state');
  if(node){
    node.classList.toggle('warning',warning);
    node.innerHTML=icon(warning?'info':'cloud',17)+esc(label);
  }
}
function touch(typing=false){
  if(typing)editedAt=Date.now();
  dirty++;
  saveState('Đang lưu…');
  clearTimeout(saveTimer);
  saveTimer=setTimeout(()=>flush().catch(fail),item.timer&&!item.timer.submitted&&timeLeft()<=2?0:550);
}
async function flush(){
  clearTimeout(saveTimer);
  if(starting)await starting;
  while(saving)await saving;
  if(saved===dirty)return;
  const gen=dirty;
  const record=item;
  saving=rpc('save',{test_id:item.id,revision:item.revision,answers:item.answers,
    elapsed:item.elapsed,current:task,edited_at:editedAt}).then(rev=>{
      record.revision=rev;
      saved=gen;
      saveState('Đã lưu trên máy');
    }).catch(e=>{saveState('Chưa lưu',true);throw e;}).finally(()=>{saving=null;});
  await saving;
  if(saved!==dirty)await flush();
}
function promptHTML(){
  const e=item.exam, one=task==='1';
  return `<div class="card-head"><h2>${icon('book',21)}Đề bài</h2><div class="question-meta">${icon('clock',15)}${one?'20':'40'} phút<span class="dot"></span>Tối thiểu ${taskMin(task)} từ</div></div>
    <div class="prompt-body">
    <div class="question">${esc(e['task'+task])}</div>
    <p class="instruction">${esc(instructions[task])}</p>
    ${one?`<div id="chart-slot">${chartHTML(e.chart,asTable)}</div>`:`<div class="essay-note">${icon('info')}<div><strong>${esc(e.essay_type)}</strong><p>Viết thành bài văn hoàn chỉnh. Các tiêu đề từng đoạn chỉ dùng để soạn bài và sẽ không được tính vào số từ.</p></div></div>`}
    </div>`;
}
function editorHTML(){
  const grades=item.grades[task];
  return `<div class="card-head"><h2>${icon('pen',20)}Bài viết của bạn</h2><div class="editor-tools">
    <span id="word-count"></span><span class="divider"></span>
    ${button('paste','file','Nhập cả bài viết','icon-btn',17)}
    ${button('focus',focusMode?'shrink':'expand',focusMode?'Hiện lại đề bài':'Chế độ tập trung','icon-btn',17)}</div></div>
    <div class="fields">${sections[task].map((s,i)=>`<div class="field ${s.startsWith('Body')?'body-field':''}">
      <label for="paragraph-${i}">${s}<span id="count-${i}"></span></label>
      <textarea id="paragraph-${i}" lang="en" autocomplete="off" writingsuggestions="false" spellcheck="false" autocorrect="off" autocapitalize="off" data-index="${i}" placeholder="Nhập phần viết của bạn ở đây…"></textarea></div>`).join('')}</div>
    <div class="editor-bottom"><span id="save-state"></span><div class="grow"></div>
      ${grades.length?`<button class="link" data-action="review">Kết quả · ${asBand(grades[0].result.band)}</button>`:''}
      <button class="secondary" data-action="save">${icon('save',17)}Lưu bài</button>
      <button class="primary grade" data-action="grade">${icon('spark',18)}Chấm bài</button></div>`;
}
function count(){
  const n=total(item.answers[task]), minimum=taskMin(task);
  $('#word-count').innerHTML=`<b class="${n>=minimum?'success':''}">${n}</b> / ${minimum} từ`;
  for(let i=0;i<4;i++){
    const n=wc(item.answers[task][i]);
    $('#count-'+i).textContent=n?n+' từ':'';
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
  demo=null;
  page='write';
  header();
  main.className='workspace'+(focusMode?' focus-mode':'');
  const kind=task==='1'?kinds[item.exam.chart.kind]:item.exam.essay_type;
  main.innerHTML=`<div class="toolbar">${taskTabs()}<span class="type-label">${esc(kind)}${item.source==='sample'?'<span class="sample-source">Đề mẫu</span>':''}</span>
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
  count();paintTimer();fitAreas();
  if(hintOpen)refreshHints();
  saveState(saved===dirty?'Đã lưu trên máy':'Đang lưu…');
}
function useItem(value,t=value.current){
  item=value;task=t;
  item.current=t;
  dirty=saved=0;
  focusMode=asTable=hintOpen=false;editedAt=null;demo=null;
}
async function history(){
  await flush();
  demo=null;page='history';header();
  main.className='scroll-page';
  main.innerHTML=`<div class="history-page">
    <div class="history-title"><h1>Lịch sử bài viết</h1><button data-action="demo" class="secondary">${icon('book',17)}Xem bài chấm mẫu</button></div>
    <div class="history-tools"><div class="search">${icon('search')}<input type="search" id="search" placeholder="Tìm theo chủ đề, đề bài hoặc nội dung đã viết…" aria-label="Tìm bài viết"></div>
    <select aria-label="Trạng thái" id="filter"><option value="all">Tất cả bài viết</option><option value="draft">Chưa chấm</option><option value="graded">Đã chấm</option><option value="both">Đã chấm cả hai</option></select></div>
    <div id="history-list"></div></div>`;
  $('#filter').value=historyFilter;
  $('#search').oninput=()=>{clearTimeout(historyTimer);historyTimer=setTimeout(()=>showList().catch(fail),150);};
  $('#filter').onchange=e=>{historyFilter=e.target.value;showList().catch(fail);};
  await showList();
}
async function showList(){
  if(page!=='history')return;
  const n=++historySeq;
  let rows=await rpc('history',{query:$('#search').value});
  if(n!==historySeq||page!=='history')return;
  rows=rows.filter(x=>{
    const length=Object.keys(x.grades).length;
    return {all:true,draft:!length,graded:length>0,both:length===2}[historyFilter];
  });
  $('#history-list').innerHTML=rows.map(x=>`<article class="history-item card">
    <div class="hist-main"><div class="hist-icon">${icon(x.kind==='table'?'table':x.kind==='line'?'chart':'bars',22)}</div>
    <div><h3>${esc(x.title)}${x.source==='sample'?'<span class="badge">Đề mẫu</span>':''}</h3><small>${dateLabel(x.updated)} · ${esc(kinds[x.kind])} · ${esc(x.essay_type)}${timerLabel(x)}</small></div>
    <div class="grow"></div>${x.overall!==null?`<strong class="success">Writing ≈ ${asBand(x.overall)}</strong>`:''}</div>
    <div class="hist-tasks">${['1','2'].map(t=>`<div><b>Task ${t}</b><span>${x.counts[t]} từ</span>${x.grades[t]?`<button class="link" data-action="result:${x.id}:${t}">${asBand(x.grades[t].band)} · Xem kết quả</button>`:''}
      <button class="light" data-action="open:${x.id}:${t}">${x.grades[t]?.changed?'Bản mới':x.counts[t]?'Viết tiếp':'Mở bài'}${icon('arrow',15)}</button></div>`).join('')}</div>
  </article>`).join('')||'<div class="empty">Không có bài phù hợp. Hãy thử từ khóa hoặc bộ lọc khác.</div>';
}

async function dispatch(action){
  const [act,a,b]=action.split(':');
  if(busy&&act!=='cancel')return;
  switch(act){
    case 'write': if(page==='review'&&demo)task=item.current; renderWrite();break;
    case 'history': await history();break;
    case 'task':
      if(task!==a){hintOpen=false;task=item.current=a;touch();renderWrite();} break;
    case 'timer':await examAction();break;
    case 'cancelHint':if(hintRequest)await rpc('cancel');closeDialog();break;
    case 'submit':await finaliseExam('submit');break;
    case 'submitted':submittedDialog(a);break;
    case 'retake':
      await flush();
      useItem(await rpc('retake',{id:item.id}));
      closeDialog();renderWrite();toast('Đã mở lượt thi mới. Lượt cũ vẫn nằm trong Lịch sử.');break;
    case 'gradeSubmitted':
      if(task!==a){task=item.current=a;hintOpen=false;renderWrite();}
      gradeDialog(true);break;
    case 'hintToggle':case 'hintOriginal':case 'askHint':case 'hintTab':case 'copyHint':
      await hintAction(act,a);break;
    case 'save':
      if(page==='write'){touch();await flush();toast('Đã lưu bài trong Lịch sử.');}break;
    case 'focus':focusMode=!focusMode;hintOpen=false;renderWrite();break;
    case 'switchPlot':
      asTable=!asTable;$('#chart-slot').innerHTML=chartHTML(item.exam.chart,asTable);break;
    case 'zoom':bigTable=asTable;zoom();break;
    case 'switchBig':bigTable=!bigTable;zoom();break;
    case 'open': case 'result':
      useItem(await rpc('load',{id:Number(a)}),b);
      if(act==='result')review();else renderWrite();break;
    case 'review':
      await flush();review();break;
    case 'demo':
      demo=await rpc('demo');review();break;
    default: if(!reviewAction(act,a,b))await dialogAction(act,a,b);
  }
}
document.addEventListener('click',e=>{
  const target=e.target.closest('[data-action]');
  if(target&&!target.disabled)dispatch(target.dataset.action).catch(fail);
});
window.shortcut=action=>{
  if(!modal.open&&item)dispatch(action).catch(fail);
};
window.beforeQuit=async()=>{
  try{
    if(hintRequest){
      dialog('Đang chờ gợi ý', '<p>Hãy đợi gợi ý hoặc dừng chờ trước khi thoát. Yêu cầu đã gửi vẫn có thể được tính vào mức sử dụng.</p>',
        '<button class="secondary" data-action="close">Tiếp tục đợi</button><button class="primary" data-action="cancelHint">Dừng chờ</button>','compact');
      rpc('quitAnswer',{ok:false});return;
    }
    if(busy){toast('Hãy đợi tác vụ hiện tại hoàn tất hoặc bấm Hủy trước khi thoát.',true);rpc('quitAnswer',{ok:false});return;}
    if(item){await flush();}
    rpc('quitAnswer',{ok:true});
  }catch(e){fail(e);rpc('quitAnswer',{ok:false});}
};
window.addEventListener('DOMContentLoaded',async()=>{
  try{
    const config=await rpc('init');
    ({settings,sections,instructions}=config);
    useItem(config.item);renderWrite();
  }catch(e){main.innerHTML=`<div class="empty">${esc(e.message)}</div>`;}
});

// Both hint panels arrive with the exam. Only an explicit follow-up may contact GPT.
let hintOwner='', showOriginal=false, hintDraft='';
function visibleHint(){
  const latest=item.hints[task];
  return showOriginal&&latest?.original?latest.original:latest;
}
let hintOpen=false, hintTab='ideas', hintRequest=null;
const hintLabels={get ideas(){return tr('ideas');},paraphrases:'Paraphrase'};
const isHintLoading=()=>hintRequest?.id===item.id&&hintRequest?.task===task;
const hintToggle=()=>`<button class="hint-toggle ${hintOpen?'showing':''}" data-action="hintToggle" aria-pressed="${hintOpen}" title="${tr('hintTitle')}">${icon(hintOpen?'book':'bulb',18)}${hintOpen?tr('hideHints'):tr('hints')}</button>`;
function hintContent(entry){
  const data=entry.result;
  if(hintTab==='ideas')return `<div class="hint-focus">${icon('goal',18)}<span>${esc(data.focus)}</span></div>
    ${data.ideas.map((x,i)=>`<article class="idea"><span>${i+1}</span><div><h3>${esc(x.label)}</h3><p>${esc(x.detail)}</p></div></article>`).join('')}`;
  return data.paraphrases.map((x,i)=>`<article class="phrase">
    <div><h3>${tr('option')} ${i+1}</h3>${button('copyHint:'+i,'copy',tr('copySentence'),'icon-btn',16)}</div>
    <blockquote lang="en">${esc(x.sentence)}</blockquote><p>${esc(x.note)}</p></article>`).join('');
}
function hintsHTML(){
  const entry=visibleHint(), pending=isHintLoading();
  const chart=task==='1'?item.exam.chart:null;
  const hintKey=!chart?'hintTwo':chart.kind==='process'?'hintProcess':chart.kind==='map'?'hintMap':'hintOne';
  const sample=entry?.model==='offline';
  const meta=entry?(sample?tr('offlineHints'):esc(entry.model)+' · Band '+asBand(entry.target)):'Task '+task;
  return `<div class="card-head"><h2>${icon('bulb',21)}${tr('taskHints')} ${task}</h2>${button('hintToggle','close',tr('backQuestion'))}</div>
    <div class="hint-pane">
    <details class="hint-question"><summary>${tr('reread')}</summary><p>${esc(item.exam['task'+task])}</p>
    ${!chart?'':isDiagram(chart)?`<div id="chart-slot">${chartHTML(chart,asTable)}</div>`:plotTable(chart)}</details>
    ${entry?`<div class="hint-tabs">${Object.entries(hintLabels).map(([key,label])=>`<button class="${hintTab===key?'active':''}" data-action="hintTab:${key}">${label}</button>`).join('')}</div>
      ${entry.question?`<p class="learner-question">${esc(entry.question)}</p>`:''}
      <div class="hint-content">${hintContent(entry)}</div>`:pending?'':`<div class="hint-empty">${icon('bulb',24)}<h3>${tr('legacyHints')}</h3><p>${tr('getHintsHelp')}</p></div>`}
    ${pending&&!entry?`<div class="loading"><span class="spinner"></span>${tr('preparingHints')}</div>`:''}
    </div>
    <div class="hint-bottom">${pending?`<div class="hint-meta"><span>${esc(settings.model)} ${tr('working')}</span><button class="link" data-action="cancel">${tr('stop')}</button></div>`:`
      <div class="hint-send"><textarea rows="1" id="hint-question" maxlength="500" aria-label="${tr('hintRequest')}" placeholder="${tr(hintKey)}"></textarea>
      <button class="primary" data-action="askHint" title="${tr('sendHint')}">${icon('arrow',18)}${entry?tr('send'):tr('generateHints')}</button></div>
      <div class="hint-meta"><small>${meta}</small>${item.hints[task]?.original?
        `<button class="link" data-action="hintOriginal">${showOriginal?tr('showAnswer'):tr('originalHints')}</button>`:
        `<small>${tr('followUp')} `+(settings.ready?billingLabel():tr('requiresGPT'))+'</small>'}</div>`}
    </div>`;
}
function refreshHints(){
  if(page!=='write')return;
  $('.hint-toggle').outerHTML=hintToggle();
  $('.prompt').innerHTML=hintOpen?hintsHTML():promptHTML();
  const input=$('#hint-question');
  if(!input)return;
  input.value=hintDraft;
  input.oninput=()=>{hintDraft=input.value;};
  input.onkeydown=e=>{
    if(e.key==='Enter'&&!e.isComposing&&!e.shiftKey){e.preventDefault();askHint().catch(fail);}
  };
}
function toggleHints(){
  if(focusMode){focusMode=false;main.classList.remove('focus-mode');fitAreas();
    $('[data-action="focus"]').outerHTML=button('focus','expand',tr('focus'),'icon-btn',17);}
  const owner=item.id+':'+task;
  if(hintOwner!==owner){
    hintOwner=owner;hintTab='ideas';showOriginal=false;hintDraft='';
  }
  hintOpen=!hintOpen;
  refreshHints();
}
async function askHint(){
  const question=$('#hint-question')?.value.trim()??'';
  if(item.hints[task]&&!question){
    $('#hint-question')?.focus();
    toast(tr('enterFollowup'));
    return;
  }
  if(!settings.ready){showSettings('hints');return;}
  if(hintRequest||busy){toast(tr('waitRequest'),true);return;}
  const id=item.id, t=task;
  hintRequest={id,task:t};
  let error=null;
  refreshHints();
  try{
    const entry=await rpc('hints',{id,task:t,question});
    if(item.id===id)item.hints[t]=entry;
    if(hintOwner===id+':'+t){hintTab='ideas';showOriginal=false;hintDraft='';}
  }catch(e){error=e;}
  finally{
    const here=isHintLoading()&&page==='write'&&hintOpen;
    hintRequest=null;
    if(here){
      refreshHints();
      if(error&&$('#hint-question'))$('#hint-question').value=question;
    }
    if(error){if(!planFailure(error))fail(error);}
    else if(!here)toast(`${tr('hintSaved')} `+t+'.');
  }
}
async function hintAction(act,a){
  if(act==='hintToggle')return toggleHints();
  if(act==='askHint')return askHint();
  if(act==='hintTab'){hintTab=a;refreshHints();return;}
  if(act==='hintOriginal'){showOriginal=!showOriginal;refreshHints();return;}
  const result=visibleHint().result;
  const text=result.paraphrases[a].sentence;
  await rpc('copy',{text});toast(tr('copied'));
}

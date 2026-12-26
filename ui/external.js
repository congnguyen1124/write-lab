'use strict';
// A submitted essay belongs to its own Task 2 record. A new unsaved form is
// kept separately, so importing work cannot overwrite an open timed test.
let intake=null, intakeTimer, intakeChanged=false, intakeSaving=null;
function splitEssay(value){
  const parts=value.trim().split(/\n[ \t]*\n+/);
  const lines=parts.length===1?value.trim().split(/\n/):parts;
  const paragraphs=lines.map(p=>p.trim()).filter(Boolean);
  if(paragraphs.length===3)return [paragraphs[0],paragraphs[1],'',paragraphs[2]];
  if(paragraphs.length<=4)return [...paragraphs,...Array(4-paragraphs.length).fill('')];
  return [paragraphs[0],paragraphs[1],paragraphs.slice(2,-1).join('\n\n'),paragraphs.at(-1)];
}
async function flushIntake(){
  clearTimeout(intakeTimer);
  while(intakeSaving)await intakeSaving;
  if(!intakeChanged)return;
  intakeChanged=false;
  intakeSaving=rpc('intake',intake).then(result=>{
    intake.revision=result.revision;
    if(page==='intake'&&!intakeChanged)saveState(tr('saved'));
  }).catch(err=>{intakeChanged=true;saveState(tr('unsaved'),true);throw err;}).finally(()=>intakeSaving=null);
  await intakeSaving;
  if(intakeChanged)await flushIntake();
}
async function newIntake(){
  await flush();
  intake=await rpc('intake');
  externalForm(true);
}
function externalForm(fresh){
  demo=null;
  page=fresh?'intake':'external';trackWriting();header();
  const grade=fresh?null:item.grades['2'][0];
  main.className='workspace external-workspace';
  main.innerHTML=`<div class="toolbar"><h1>${tr('gradeEssay')} · Task 2</h1>
    <div class="grow"></div>${goal()}${fresh?'':`<button class="secondary" data-action="intake">${icon('plus',16)}${tr('newEssay')}</button>`}</div>
    <div class="columns">
      <section class="card"><div class="card-head"><h2>${icon('book',20)}${tr('essayPrompt')}</h2></div>
        <div class="external-body"><textarea id="external-question" lang="en" spellcheck="false" autocorrect="off" writingsuggestions="false" maxlength="8000" aria-label="${tr('essayPrompt')}" placeholder="${tr('pastePrompt')}" ${fresh?'':'readonly'}></textarea>
        <div class="essay-note">${icon('info',18)}<div>${tr('independentNote')}</div></div></div>
      </section>
      <section class="card editor"><div class="card-head"><h2>${icon('pen',20)}${tr('yourEssay')}</h2><span id="word-count"></span></div>
        <div class="external-body"><textarea id="external-essay" lang="en" spellcheck="false" autocomplete="off" autocorrect="off" autocapitalize="off" writingsuggestions="false" maxlength="30000" aria-label="${tr('yourEssay')}" placeholder="${tr('pasteEssay')}"></textarea></div>
        <div class="editor-bottom"><span id="save-state"></span><div class="grow"></div>
          ${grade?`<button class="link" data-action="review">${tr('results')} · ${asBand(grade.result.band)}</button>`:''}
          <button class="secondary" data-action="save">${icon('save',17)}${tr('saveEssay')}</button>
          <button class="primary grade" data-action="externalGrade">${icon('spark',18)}${tr('gradeEssay')}</button>
        </div>
      </section>
    </div>`;
  const prompt=$('#external-question'), essay=$('#external-essay');
  prompt.value=fresh?intake.question:item.exam.task2;
  essay.value=fresh?intake.essay:item.answers['2'].filter(Boolean).join('\n\n');
  function updateCount(){
    const n=wc(essay.value);
    $('#word-count').innerHTML=`<b class="${n>=250?'success':''}">${n}</b> / 250 ${tr('words')}`;
  }
  updateCount();
  saveState(fresh&&!intake.question&&!intake.essay?tr('localDraft'):tr('saved'));
  prompt.oninput=essay.oninput=()=>{
    updateCount();
    if(!fresh){
      item.answers['2']=splitEssay(essay.value);
      touch(true);return;
    }
    intake={question:prompt.value,essay:essay.value,revision:intake.revision};intakeChanged=true;
    saveState(tr('saving'));
    clearTimeout(intakeTimer);
    intakeTimer=setTimeout(()=>flushIntake().catch(fail),500);
  };
}
async function saveExternal(grade){
  if(busy)return;
  if(page==='intake'){
    if(!intake.question.trim()){$('#external-question').focus();return toast(tr('needPrompt'),true);}
    if(!wc(intake.essay)){$('#external-essay').focus();return toast(tr('needEssay'),true);}
    busy=true;
    try{
      await flush();
      const record=await rpc('importEssay',{question:intake.question,answers:splitEssay(intake.essay),revision:intake.revision});
      intake=null;useItem(record,'2');externalForm(false);
    }finally{busy=false;}
  }else await flush();
  if(grade)gradeDialog();else toast(tr('savedHistory'));
}

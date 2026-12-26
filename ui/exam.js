// The backend persists one deadline. Only the pre-start display needs the duration.
const soloEssay=()=>item?.source!=='external'&&!!item?.exam&&!item.exam.task1;
const examTasks=()=>soloEssay()?['2']:['1','2'];
let starting=null, syncing=null, gradeSubmitted=false;
function timeLeft(timer=item?.timer){
  const seconds=soloEssay()?2400:3600;
  if(!timer)return seconds;
  return Math.min(seconds,Math.max(0,Math.ceil((timer.deadline-(timer.submitted||Date.now()))/1000)));
}
function duration(seconds){
  return [Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60].map(v=>String(v).padStart(2,'0')).join(':');
}
function timerHTML(){
  return `<div class="timer-box">${icon('timer',19)}<time id="timer" role="timer"></time><button id="exam-btn" data-action="timer"></button></div>`;
}
function paintTimer(){
  const node=$('#timer');
  if(!node||!item)return;
  const timer=item.timer, left=timeLeft(timer);
  const label=!timer?tr('start'):timer.submitted?tr('viewSubmission'):tr('submit');
  node.textContent=timer?.submitted&&left?tr('submitted'):duration(left);
  node.classList.toggle('over',left<=300);
  const btn=$('#exam-btn');
  if(btn.dataset.label!==label){
    btn.dataset.label=label;
    btn.innerHTML=icon(!timer?'play':timer.submitted?'book':'check',14)+label;
    btn.title=!timer?tr(soloEssay()?'startSolo':'startTimer'):timer.submitted?tr('openSnapshot'):tr(soloEssay()?'finishSolo':'finishEarly');
  }
  if($('#submit-time'))$('#submit-time').textContent=duration(left);
}
async function startExam(){
  if(item.timer)return;
  if(starting)return starting;
  const record=item;
  starting=rpc('timer',{id:record.id,mode:'start'}).then(state=>{
    record.timer=state;trackWriting();
    paintTimer();
  }).finally(()=>starting=null);
  return starting;
}
async function finaliseExam(mode='status'){
  if(syncing)return syncing;
  const record=item;
  syncing=(async()=>{
    await flush();
    const timer=await rpc('timer',{id:record.id,mode});
    if(!timer)return;
    record.timer=timer;
    if(item!==record)return;
    paintTimer();
    if(timer.submitted){
      if($('#submit-time'))closeDialog();
      toast(timer.submitted===timer.deadline?tr(soloEssay()?'expiredSolo':'expired'):tr(soloEssay()?'soloSaved':'bothSaved'));
    }
  })().finally(()=>syncing=null);
  return syncing;
}
function tick(){
  if(!item)return;
  paintTimer();
  if(writingRecord!==item||writingTask!==task||!writingSince||Date.now()-writingSince>=15000){
    trackWriting();
    if(dirty!==saved&&!saving&&!syncing&&!saveTimer)flush().catch(fail);
  }
  if(item.timer&&!item.timer.submitted&&!timeLeft()&&!syncing)finaliseExam().catch(fail);
}
setInterval(tick,400);
window.addEventListener('focus',tick);
function examAction(){
  if(!item.timer)return startExam();
  if(item.timer.submitted)return submittedDialog(task);
  if(!timeLeft())return finaliseExam();
  dialog(tr('submitEarly'),`<p>${tr('remaining')} <b id="submit-time">${duration(timeLeft())}</b> ${tr(soloEssay()?'soloNotice':'finishNotice')}</p>
    <div class="time-counts">${examTasks().map(t=>`<span>Task ${t} · <b>${total(item.answers[t])} / ${taskMin(t)} ${tr('words')}</b></span>`).join('')}</div>
    <p class="help">${tr('afterSubmit')}</p>`,
    buttons('submit',tr(soloEssay()?'submitSolo':'submitBoth'),'close','check'),'compact');
}
function submittedDialog(t){
  const timer=item.timer;
  const answers=timer.snapshot[t];
  dialog(tr('savedSubmission'),`<div class="submitted-heading"><div class="segments">${examTasks().map(k=>`<button data-action="submitted:${k}" class="${k===t?'selected':''}">Task ${k}</button>`).join('')}</div>
    <small>${timer.submitted===timer.deadline?tr('timeUp'):tr('early')} · ${dateLabel(timer.submitted)}</small></div>
    <div class="submitted-text">${answers.map((p,i)=>`<h4>${sections[t][i]}</h4><p>${esc(p)||tr('emptyAnswer')}</p>`).join('')}</div>`,
    `<small class="grow">${total(answers)} ${tr('words')}</small>
    <button class="link" data-action="retake" title="${tr(soloEssay()?'retakeSolo':'retakeHelp')}">${icon('history',15)}${tr('retake')}</button>
    <button class="secondary" data-action="close">${tr('keepWriting')}</button>
    <button class="primary" data-action="gradeSubmitted:${t}" ${total(answers)?'':'disabled'}>${icon('spark',17)}${tr('gradeTask')} ${t}</button>`,'large');
}
// Track time in the visible editor separately from the shared, uninterrupted exam clock.
let writingSince=0, writingTask='', writingRecord=null;
function trackWriting(){
  const now=Date.now();
  const eligible=page==='write'&&item?.timer&&!item.timer.submitted&&!modal.open&&
    !document.hidden&&document.hasFocus()&&now<item.timer.deadline;
  if(writingRecord===item&&writingSince){
    const delta=Math.floor((Math.min(now,item.timer.deadline)-writingSince)/1000);
    if(delta>0){
      item.elapsed[writingTask]+=delta;
      writingSince+=delta*1000;
      dirty++;
    }
  }
  if(!eligible)writingSince=0;
  else if(!writingSince||item!==writingRecord||task!==writingTask)writingSince=now;
  writingTask=task;writingRecord=item;
}
window.addEventListener('blur',()=>{trackWriting();if(item&&dirty!==saved)flush().catch(fail);});
window.addEventListener('focus',trackWriting);
document.addEventListener('visibilitychange',trackWriting);

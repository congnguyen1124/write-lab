// One wall-clock deadline for both tasks, persisted in SQLite. No pause on navigation.
const EXAM_SECONDS=3600;
let starting=null, syncing=null, gradeSubmitted=false;
function timeLeft(timer=item?.timer){
  if(!timer)return EXAM_SECONDS;
  return Math.min(EXAM_SECONDS,Math.max(0,Math.ceil((timer.deadline-(timer.submitted||Date.now()))/1000)));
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
  const label=!timer?'Bắt đầu':timer.submitted?'Xem bài':'Nộp bài';
  node.textContent=timer?.submitted&&left?'Đã nộp':duration(left);
  node.classList.toggle('over',left<=300);
  const btn=$('#exam-btn');
  if(btn.dataset.label!==label){
    btn.dataset.label=label;
    btn.innerHTML=icon(!timer?'play':timer.submitted?'book':'check',14)+label;
    btn.title=!timer?'Bắt đầu 60 phút liên tục cho cả hai Task':timer.submitted?'Xem bản bài khi nộp':'Kết thúc sớm và lưu cả hai Task';
  }
  if($('#submit-time'))$('#submit-time').textContent=duration(left);
}
async function startExam(){
  if(item.timer)return;
  if(starting)return starting;
  const record=item;
  starting=rpc('timer',{id:record.id,mode:'start'}).then(state=>{
    record.timer=state;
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
      toast(timer.submitted===timer.deadline?'Hết 60 phút. Bài thi đã được lưu riêng. Bạn có thể tiếp tục luyện viết.':'Đã lưu bài thi của cả hai Task.');
    }
  })().finally(()=>syncing=null);
  return syncing;
}
function tick(){
  if(!item)return;
  paintTimer();
  if(item.timer&&!item.timer.submitted&&!timeLeft()&&!syncing)finaliseExam().catch(fail);
}
setInterval(tick,400);
window.addEventListener('focus',tick);
function examAction(){
  if(!item.timer)return startExam();
  if(item.timer.submitted)return submittedDialog(task);
  if(!timeLeft())return finaliseExam();
  dialog('Nộp bài sớm?',`<p>Còn <b id="submit-time">${duration(timeLeft())}</b> cho hai Task. Nộp bây giờ sẽ kết thúc lần thi này và giữ riêng cả hai bài viết.</p>
    <div class="time-counts">${['1','2'].map(t=>`<span>Task ${t} · <b>${total(item.answers[t])} / ${taskMin(t)} từ</b></span>`).join('')}</div>
    <p class="help">Bạn vẫn có thể chỉnh bản nháp sau khi nộp. Ứng dụng chỉ gọi GPT khi bạn chọn chấm bài.</p>`,
    buttons('submit','Nộp cả hai Task','close','check'),'compact');
}
function submittedDialog(t){
  const timer=item.timer;
  const answers=timer.snapshot[t];
  dialog('Bài thi đã lưu',`<div class="submitted-heading"><div class="segments">${['1','2'].map(k=>`<button data-action="submitted:${k}" class="${k===t?'selected':''}">Task ${k}</button>`).join('')}</div>
    <small>${timer.submitted===timer.deadline?'Hết giờ':'Nộp sớm'} · ${dateLabel(timer.submitted)}</small></div>
    <div class="submitted-text">${answers.map((p,i)=>`<h4>${sections[t][i]}</h4><p>${esc(p)||'Chưa viết'}</p>`).join('')}</div>`,
    `<small class="grow">${total(answers)} từ</small>
    <button class="link" data-action="retake" title="Tạo lượt thi mới 60 phút với cùng đề. Giữ lại lượt này trong Lịch sử.">${icon('history',15)}Làm lại đề</button>
    <button class="secondary" data-action="close">Luyện tiếp</button>
    <button class="primary" data-action="gradeSubmitted:${t}" ${total(answers)?'':'disabled'}>${icon('spark',17)}Chấm Task ${t}</button>`,'large');
}
function timerLabel(x){
  if(!x.deadline)return '';
  if(x.submitted&&x.submitted<x.deadline)return ' · Đã nộp';
  if(x.deadline<=Date.now())return ' · Hết giờ';
  return ' · Đang thi';
}

let attempt=0, reviewTab='fix', criterion='all', chosen=-1, tried=new Set();
const crits=['TA','CC','LX','GR'];
const taskOfReview=()=>demo?'2':task;
const gradeNow=()=>activeItem().grades[taskOfReview()][attempt];
const code=c=>c==='TA'&&taskOfReview()==='2'?'TR':c;
const fullname=c=>({TA:taskOfReview()==='2'?'Task Response':'Task Achievement',CC:'Coherence & Cohesion',LX:'Lexical Resource',GR:'Grammatical Range & Accuracy'})[c];

function review(){
  page='review';attempt=0;
  resetReview();
  header();
  main.className='scroll-page';
  renderReview();
}
function resetReview(){
  reviewTab='notes';noteGroup='issues';criterion='all';chosen=-1;tried.clear();
}
function renderReview(){
  const t=taskOfReview(), record=activeItem(), g=gradeNow(), result=g.result, list=record.grades[t];
  const scores=crits.map(c=>`<button class="score ${c}" data-action="crit:${c}" title="${fullname(c)}"><span>${code(c)}</span><b>${asBand(result.scores[c].band)}</b><small>${fullname(c)}</small></button>`).join('');
  main.innerHTML=`<div class="review-page">
    <div class="review-heading"><button class="link" data-action="${demo?'history':'write'}">${icon('back')}${demo?'Lịch sử':'Trở lại bài viết'}</button><span class="divider"></span>
    <h2>${demo?'Bài chấm mẫu':'Kết quả'} · Task ${t}</h2><div class="grow"></div>
    ${demo?'<span class="badge">Ví dụ minh họa · Không gọi API</span>':`<select id="attempt" aria-label="Lần chấm">${list.map((a,i)=>`<option value="${i}" ${i===attempt?'selected':''}>Lần ${list.length-i} · ${dateLabel(a.created)}</option>`).join('')}</select>`}
    </div>
    <div class="score-strip card"><div class="overall"><span>Band ước tính</span><strong>${asBand(result.band)}</strong><small>Mục tiêu ${asBand(g.target)}</small></div>${scores}</div>
    <div class="review-note"><span>${demo?'Bản minh họa được soạn sẵn':esc(g.model)} · ${total(g.answers)} từ · Điểm luyện tập để tham khảo</span>
    ${!demo&&record.overall!==null?`<b>Writing ≈ ${asBand(record.overall)} · Hai lần chấm mới nhất</b>`:''}</div>
    <div class="review-tabs">${Object.entries({original:'Bài viết của bạn',fix:'Sửa từng lỗi',notes:'Ghi chú',tips:'Gợi ý nâng band',rewrite:'Bài viết band '+asBand(g.target)}).map(([id,name])=>`<button data-action="rtab:${id}" class="${reviewTab===id?'active':''}">${name}</button>`).join('')}</div>
    <div id="review-content"></div></div>`;
  if($('#attempt'))$('#attempt').onchange=e=>{attempt=Number(e.target.value);resetReview();renderReview();};
  reviewContent();
}
function promptDetails(){
  const t=taskOfReview(), exam=activeExam();
  return `<details class="review-prompt"><summary>${esc(exam['task'+t])}</summary><p>${esc(instructions[t])}</p>${t==='1'?chartHTML({...exam.chart,kind:"table"},true):''}</details>`;
}
function offsets(i,issues){
  const issue=issues[i];
  return [issue.offset,issue.offset+issue.original.length];
}
function conflict(i,j,issues){
  if(issues[i].index!==issues[j].index)return false;
  const [a,b]=offsets(i,issues),[c,d]=offsets(j,issues);
  return a<d&&c<b;
}
function markedParagraph(text,index,raw=false){
  const issues=gradeNow().result.issues;
  const anchors=[];
  for(const [i,issue] of issues.entries()){
    if(issue.index!==index||issue.offset===null)continue;
    if(!tried.has(i)&&(raw||(criterion!=='all'&&issue.criterion!==criterion)))continue;
    anchors.push(i);
  }
  const priority=i=>tried.has(i)?2:i===chosen?1:0;
  const selected=[];
  for(const i of anchors.sort((a,b)=>priority(b)-priority(a))){
    if(!selected.some(j=>conflict(i,j,issues)))selected.push(i);
  }
  let out='',pos=0;
  const quote=raw?x=>x:esc;
  for(const i of selected.sort((a,b)=>issues[a].offset-issues[b].offset)){
    const issue=issues[i], applied=tried.has(i);
    out+=quote(text.slice(pos,issue.offset));
    const content=applied?issue.replacement:issue.original;
    out+=raw?content:`<mark tabindex="0" role="button" data-action="issue:${i}" id="anchor-${i}" class="${issue.criterion} ${chosen===i?'current':''} ${applied?'applied':''}">${esc(content)}</mark>`;
    pos=issue.offset+issue.original.length;
  }
  return out+quote(text.slice(pos));
}
function revisedAnswers(){return gradeNow().answers.map((p,i)=>markedParagraph(p,i,true));}
function reviewContent(){
  const g=gradeNow(), r=g.result, wrap=$('#review-content'), issues=r.issues;
  if(reviewTab==='notes'){wrap.innerHTML=notesHTML(g);return;}
  if(reviewTab==='tips'){
    wrap.innerHTML=`<section class="card tips"><h2>Nhận xét chung</h2><p>${esc(r.summary)}</p>${crits.map(c=>`<article class="${c}"><h3><span class="tag">${code(c)} · ${asBand(r.scores[c].band)}</span> ${fullname(c)}</h3><p>${esc(r.scores[c].comment)}</p><div class="advice">${icon('bulb')}${esc(r.scores[c].advice)}</div></article>`).join('')}</section>`;
    return;
  }
  if(reviewTab!=='fix'){
    const rewritten=reviewTab==='rewrite';
    const content=rewritten?r.rewrite:g.answers;
    const quoted=rewritten?(r.expressions||[]).filter(e=>content.some(p=>p.toLowerCase().includes(e.phrase.toLowerCase()))):[];
    wrap.innerHTML=`<section class="card reader"><div class="reader-title"><h2>${rewritten?'Bản viết lại hướng tới band '+asBand(g.target):'Bản gốc khi chấm'} · ${total(content)} từ</h2>
      <button class="secondary" data-action="copy">${icon('copy',16)}Sao chép</button></div>
      ${promptDetails()}${content.map((p,i)=>`<h4>${sections[taskOfReview()][i]}</h4><p>${esc(p)||'—'}</p>`).join('')}
      ${quoted.length?`<aside class="takeaways"><h3>${icon('bulb',18)}Cụm từ nên học từ bài này</h3>
      ${quoted.map(e=>`<div><b lang="en">${esc(e.phrase)}</b><span>${esc(e.meaning)}</span></div>`).join('')}</aside>`:''}</section>`;
    return;
  }
  const counts=c=>issues.filter(i=>c==='all'||i.criterion===c).length;
  const filters=['all',...crits].map(c=>`<button class="${criterion===c?'on':''} ${c}" data-action="crit:${c}">${c==='all'?'Tất cả':code(c)} <span class="tag">${counts(c)} lỗi</span></button>`).join('');
  const cards=issues.map((issue,i)=>{
    if(criterion!=='all'&&issue.criterion!==criterion)return '';
    return `<article class="issue card ${issue.criterion} ${chosen===i?'chosen':''}" id="issue-${i}">
      <button class="issue-where" data-action="locate:${i}"><span class="tag">${code(issue.criterion)}</span> ${esc(issue.section)} · Lỗi ${i+1} ${issue.offset!==null?icon('search',15):''}</button>
      ${issue.original?`<div class="before">${esc(issue.original)}</div>`:'<div class="muted">Cần bổ sung ý</div>'}
      <div class="after">${icon('arrow',16)}<span>${esc(issue.replacement)}</span></div>
      <p>${esc(issue.explanation)}</p>
      ${issue.offset!==null?`<button class="link" data-action="try:${i}">${icon(tried.has(i)?'history':'check',15)}${tried.has(i)?'Hoàn tác thay đổi':'Thử thay trong bài'}</button>`:issue.original?'<small>Chưa xác định được vị trí chính xác.</small>':''}
    </article>`;
  }).join('');
  wrap.innerHTML=`<div class="filters">${filters}</div>
    <div class="corrections"><div class="card marked-reader">
      ${promptDetails()}
      ${tried.size?`<div class="trial">Đang thử ${tried.size} thay đổi ${demo?'':`<button class="link" data-action="keep">Dùng làm bản nháp ${icon('arrow',15)}</button>`}</div>`:''}
      <div class="essay">${g.answers.map((p,i)=>`<p>${markedParagraph(p,i)}</p>`).join('')}</div>
      </div><aside id="issue-list"><div class="summary card"><b>${criterion==='all'?'Nhận xét chung':fullname(criterion)}</b>
      <p>${esc(criterion==='all'?r.summary:r.scores[criterion].comment)}</p></div>
      ${cards||'<div class="card empty">Không có lỗi nào được đánh dấu trong mục này.</div>'}</aside></div>`;
}
function reviewAction(act,a){
  if(page!=='review')return false;
  const i=Number(a);
  switch(act){
    case 'rtab':reviewTab=a;renderReview();break;
    case 'noteGroup':noteGroup=a;reviewContent();break;
    case 'copyNotes':
      rpc('copy',{text:notesText()}).then(()=>toast('Đã sao chép cả ba phần ghi chú.')).catch(fail);break;
    case 'findIssue':{
      criterion='all';chosen=i;reviewTab='fix';renderReview();
      $('#issue-'+i)?.scrollIntoView({block:'nearest'});
      $('#anchor-'+i)?.scrollIntoView({block:'nearest'});break;
    }
    case 'crit':
      criterion=a;chosen=-1;reviewTab='fix';renderReview();break;
    case 'try':{
      const issues=gradeNow().result.issues;
      if(tried.has(i))tried.delete(i);
      else{
        if([...tried].some(j=>conflict(i,j,issues))){
          toast('Cụm này trùng với một thay đổi khác. Hãy hoàn tác thay đổi đó trước.',true);return true;
        }
        tried.add(i);
      }
      chosen=i;
      const y=$('#issue-list').scrollTop;
      reviewContent();
      $('#issue-list').scrollTop=y;
      $('#anchor-'+i)?.scrollIntoView({block:'nearest'});
      break;
    }
    case 'issue':case 'locate':{
      chosen=i;
      const essayY=$('.marked-reader').scrollTop;
      const listY=$('#issue-list').scrollTop;
      reviewContent();
      $('.marked-reader').scrollTop=essayY;
      $('#issue-list').scrollTop=listY;
      const dest=$(act==='locate'?'#anchor-'+i:'#issue-'+i);
      if(dest)dest.scrollIntoView({block:'nearest',behavior:'smooth'});
      else if(act==='locate') toast('Nhận xét này không có cụm từ riêng để đánh dấu.');
      break;
    }
    case 'copy':
      rpc('copy',{text:(reviewTab==='rewrite'?gradeNow().result.rewrite:gradeNow().answers).join('\n\n')}).then(()=>toast('Đã sao chép bài viết.')).catch(fail);break;
    default:return false;
  }
  return true;
}
document.addEventListener('keydown',e=>{
  if(e.target.matches('mark')&&(e.key==='Enter'||e.key===' ')){e.preventDefault();e.target.click();}
});

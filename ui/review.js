let attempt=0, reviewTab='fix', criterion='all', chosen=-1, tried=new Set();
const crits=['TA','CC','LX','GR'];
const taskOfReview=()=>demo?'2':task;
const gradeNow=()=>activeItem().grades[taskOfReview()][attempt];
const code=c=>c==='TA'&&taskOfReview()==='2'?'TR':c;
const fullname=c=>({TA:taskOfReview()==='2'?'Task Response':'Task Achievement',CC:'Coherence & Cohesion',LX:'Lexical Resource',GR:'Grammatical Range & Accuracy'})[c];

let showQuestion=true;
function review(gradeId=null){
  page='review';main.scrollTop=0;trackWriting();showQuestion=true;asTable=false;
  attempt=gradeId==null?0:activeItem().grades[taskOfReview()].findIndex(g=>g.id===gradeId);
  if(attempt<0)throw new Error(tr('missingGrade'));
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
  hideDetail();
  main.innerHTML=`<div class="review-page">
    <div class="review-heading"><button class="link" data-action="${demo?'history':'write'}">${icon('back')}${demo?tr('history'):tr('backEssay')}</button><span class="divider"></span>
    <h2>${demo?tr('demo'):tr('results')} · Task ${t}</h2><div class="grow"></div>
    ${demo?`<span class="badge">${tr('demoBadge')}</span>`:`<select id="attempt" aria-label="${tr('gradeAttempt')}">${list.map((a,i)=>`<option value="${i}" ${i===attempt?'selected':''}>${tr('attempt')} ${list.length-i} · ${dateLabel(a.created)}</option>`).join('')}</select>
    <button class="secondary" data-action="rewrite">${icon('pen',16)}${tr('rewrite')}</button>
    <button class="light" data-action="regrade">${icon('spark',16)}${tr('regrade')}</button>`}
    </div>
    <div class="score-strip card"><div class="overall"><span>${tr('estimatedBand')}</span><strong>${asBand(result.band)}</strong><small>${tr('target')} ${asBand(g.target)}</small></div>${scores}</div>
    <div class="review-note"><span>${demo?tr('prewritten'):esc(g.model)} · ${total(g.answers)} ${tr('estimateNote')}</span>
    ${!demo&&record.overall!==null?`<b>Writing ≈ ${asBand(record.overall)} ${tr('latestGrades')}</b>`:''}</div>
    <div class="review-tabs">${Object.entries({original:tr('yourEssay'),fix:tr('fix'),notes:tr('notes'),tips:tr('tips'),rewrite:`${tr('bandEssay')} `+asBand(g.target)}).map(([id,name])=>`<button data-action="rtab:${id}" class="${reviewTab===id?'active':''}">${name}</button>`).join('')}
      <div class="grow"></div><button class="question-toggle" data-action="showQuestion" aria-expanded="${showQuestion}">${icon('book',16)}${showQuestion?tr('hideQuestion'):tr('showQuestion')}</button>
    </div>
    <div class="review-layout task-${t} ${showQuestion?'':'collapsed'}">
      ${promptDetails()}<div id="review-content"></div>
    </div></div>`;
  if($('#attempt'))$('#attempt').onchange=e=>{attempt=Number(e.target.value);resetReview();renderReview();};
  reviewContent();
}
function promptDetails(){
  const t=taskOfReview(), exam=activeExam();
  return `<aside class="card review-prompt" ${showQuestion?'':'hidden'}>
    <h3>${icon('book',18)}${tr('questionTask')} ${t}</h3>
    <div class="question" lang="en">${esc(exam['task'+t])}</div>
    ${activeItem().source==='external'?'':`<p class="instruction" lang="en">${esc(instructions[t])}</p>`}
    ${t==='1'?`<div id="chart-slot">${chartHTML(exam.chart,asTable)}</div>`:''}</aside>`;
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
  hideDetail();
  const g=gradeNow(), r=g.result, wrap=$('#review-content'), issues=r.issues;
  if(reviewTab==='notes'){wrap.innerHTML=notesHTML(g);return;}
  if(reviewTab==='tips'){
    wrap.innerHTML=`<section class="card tips"><h2>${tr('summary')}</h2><p>${esc(r.summary)}</p>${crits.map(c=>`<article class="${c}"><h3><span class="tag">${code(c)} · ${asBand(r.scores[c].band)}</span> ${fullname(c)}</h3><p>${esc(r.scores[c].comment)}</p><div class="advice">${icon('bulb')}${esc(r.scores[c].advice)}</div></article>`).join('')}</section>`;
    return;
  }
  if(reviewTab!=='fix'){
    const rewritten=reviewTab==='rewrite';
    const content=rewritten?r.rewrite:g.answers;
    const expressions=rewritten?notebook(r).expressions:[];
    const used=new Set();
    const plain=!rewritten&&activeItem().source==='external';
    const paragraphs=content.map((p,i)=>{
      if(plain&&!p)return '';
      const heading=plain?'':`<h4>${sections[taskOfReview()][i]}</h4>`;
      return `${heading}<p lang="en">${highlightPhrases(p,expressions,used)||'—'}</p>`;
    }).join('');
    const quoted=expressions.filter((_,i)=>used.has(i));
    wrap.innerHTML=`<section class="card reader"><div class="reader-title"><h2>${rewritten?`${tr('modelEssay')} `+asBand(g.target):tr('gradedOriginal')} · ${total(content)} ${tr('words')}</h2>
      <button class="secondary" data-action="copy">${icon('copy',16)}${tr('copy')}</button></div>
      ${quoted.length?`<div class="learn-key">${icon('bulb',16)}${tr('clickTerms')} ${quoted.length} ${tr('termsHint')}</div>`:''}
      ${paragraphs}
      ${quoted.length?`<aside class="takeaways"><h3>${icon('bulb',18)}${tr('takeaways')}</h3>
      ${quoted.map(e=>`<div><b lang="en">${esc(e.phrase)}</b><span>${esc(e.meaning)}</span></div>`).join('')}</aside>`:''}</section>`;
    return;
  }
  const counts=c=>issues.filter(i=>c==='all'||i.criterion===c).length;
  const filters=['all',...crits].map(c=>`<button class="${criterion===c?'on':''} ${c}" data-action="crit:${c}">${c==='all'?tr('all'):code(c)} <span class="tag">${counts(c)===1?tr('oneIssue'):counts(c)+' '+tr('errors')}</span></button>`).join('');
  const cards=issues.map((issue,i)=>{
    if(criterion!=='all'&&issue.criterion!==criterion)return '';
    return `<article class="issue card ${issue.criterion} ${chosen===i?'chosen':''}" id="issue-${i}" data-action="locate:${i}">
      <button class="issue-where" data-action="locate:${i}"><span class="tag">${code(issue.criterion)}</span> ${esc(issue.section)} ${tr('issueNumber')} ${i+1} ${issue.offset!==null?icon('search',15):''}</button>
      ${issue.original?`<div class="before">${esc(issue.original)}</div>`:`<div class="muted">${tr('missingIdea')}</div>`}
      <div class="after">${icon('arrow',16)}<span>${esc(issue.replacement)}</span></div>
      <p>${esc(issue.explanation)}</p>
      ${issue.offset!==null?`<button class="link" data-action="try:${i}">${icon(tried.has(i)?'history':'check',15)}${tried.has(i)?tr('undoChange'):tr('tryChange')}</button>`:issue.original?`<small>${tr('noAnchor')}</small>`:''}
    </article>`;
  }).join('');
  wrap.innerHTML=`<div class="filters">${filters}</div>
    <div class="corrections"><div class="card marked-reader">
      ${tried.size?`<div class="trial">${tr('previewing')} ${tried.size} ${tr('changes')} ${demo?'':`<button class="link" data-action="keep">${tr('useDraft')} ${icon('arrow',15)}</button>`}</div>`:''}
      <div class="essay">${g.answers.map((p,i)=>`<p>${markedParagraph(p,i)}</p>`).join('')}</div>
      </div><aside id="issue-list"><div class="summary card"><b>${criterion==='all'?tr('summary'):fullname(criterion)}</b>
      <p>${esc(criterion==='all'?r.summary:r.scores[criterion].comment)}</p></div>
      ${cards||`<div class="card empty">${tr('noIssues')}</div>`}</aside></div>`;
}
function reviewAction(act,a){
  if(page!=='review')return false;
  const i=Number(a);
  switch(act){
    case 'showQuestion':showQuestion=!showQuestion;renderReview();break;
    case 'expression':{
      const entry=notebook(gradeNow().result).expressions[i];
      const anchor=lastClickedMark||$('mark[data-action="expression:'+i+'"]');
      showDetail(anchor,`<h3 lang="en">${esc(entry.phrase)}</h3><p>${esc(entry.meaning)}</p>
        ${entry.example?`<p class="detail-example" lang="en">${esc(entry.example)}</p>`:''}`);break;
    }
    case 'rtab':reviewTab=a;renderReview();break;
    case 'noteGroup':noteGroup=a;reviewContent();break;
    case 'copyNotes':
      rpc('copy',{text:notesText()}).then(()=>toast(tr('notesCopied'))).catch(fail);break;
    case 'findIssue':{
      criterion='all';chosen=i;reviewTab='fix';renderReview();
      $('#issue-'+i)?.scrollIntoView({block:'nearest'});
      $('#anchor-'+i)?.scrollIntoView({block:'nearest'});showIssue(i);break;
    }
    case 'crit':
      criterion=a;chosen=-1;reviewTab='fix';renderReview();break;
    case 'try':{
      const issues=gradeNow().result.issues;
      if(tried.has(i))tried.delete(i);
      else{
        if([...tried].some(j=>conflict(i,j,issues))){
          toast(tr('overlap'),true);return true;
        }
        tried.add(i);
      }
      chosen=i;
      const y=$('#issue-list').scrollTop, essayY=$('.marked-reader').scrollTop;
      reviewContent();
      $('#issue-list').scrollTop=y;$('.marked-reader').scrollTop=essayY;
      $('#anchor-'+i)?.scrollIntoView({block:'nearest'});
      break;
    }
    case 'issue':case 'locate':{
      chosen=i;
      if(act==='locate'&&!$('#anchor-'+i)){
        const listY=$('#issue-list').scrollTop;
        reviewContent();
        $('#issue-list').scrollTop=listY;
      }
      $$('.issue.chosen,mark.current').forEach(el=>el.classList.remove('chosen','current'));
      const anchor=$('#anchor-'+i), card=$('#issue-'+i);
      card?.classList.add('chosen');anchor?.classList.add('current');
      if(act==='locate')anchor?.scrollIntoView({block:'center'});
      else if(card&&$('#issue-list').scrollHeight>$('#issue-list').clientHeight){
        $('#issue-list').scrollTop=card.getBoundingClientRect().top-$('#issue-list').getBoundingClientRect().top+$('#issue-list').scrollTop;
      }
      showIssue(i);
      break;
    }
    case 'copy':
      rpc('copy',{text:(reviewTab==='rewrite'?gradeNow().result.rewrite:gradeNow().answers).filter(Boolean).join('\n\n')}).then(()=>toast(tr('essayCopied'))).catch(fail);break;
    default:return false;
  }
  return true;
}
document.addEventListener('keydown',e=>{
  if(e.target.matches('mark')&&(e.key==='Enter'||e.key===' ')){e.preventDefault();e.target.click();}
});

// Match complete expressions, longest first. Preserve the original spacing and case.
function highlightPhrases(text,entries,used){
  const candidates=[];
  entries.forEach((entry,i)=>{
    const phrase=entry.phrase.trim();
    if(!phrase)return;
    const pattern=phrase.replace(/[.*+?^${}()|[\]\\]/g,'\\$&').replace(/\s+/g,'\\s+').replace(/['’]/g,"['’]");
    for(const match of text.matchAll(new RegExp(pattern,'giu'))){
      const start=match.index,end=start+match[0].length;
      if(/[\p{L}\p{N}]/u.test(text[start-1]||'')||/[\p{L}\p{N}]/u.test(text[end]||''))continue;
      candidates.push({i,start,end});
    }
  });
  let html='',pos=0;
  for(const {i,start,end} of candidates.sort((a,b)=>a.start-b.start||b.end-a.end)){
    if(start<pos)continue;
    used.add(i);
    html+=esc(text.slice(pos,start))+`<mark class="learn" tabindex="0" role="button" data-action="expression:${i}">${esc(text.slice(start,end))}</mark>`;
    pos=end;
  }
  return html+esc(text.slice(pos));
}

let detailAnchor=null,lastClickedMark=null;
function hideDetail(){
  detailAnchor?.removeAttribute('aria-expanded');
  detailAnchor=null;
  $('#detail-popup')?.remove();
}
function positionDetail(){
  const el=$('#detail-popup');
  if(!el)return;
  if(!detailAnchor?.isConnected)return hideDetail();
  const r=detailAnchor.getBoundingClientRect();
  const clip=detailAnchor.closest('.marked-reader,#issue-list')?.getBoundingClientRect();
  const top=Math.max(topbar.offsetHeight,clip?.top||0), bottom=Math.min(innerHeight,clip?.bottom||innerHeight);
  if(r.bottom<top||r.top>bottom)return hideDetail();
  const x=Math.min(innerWidth-el.offsetWidth-14,Math.max(14,r.left+(r.width-el.offsetWidth)/2));
  const below=innerHeight-r.bottom-22, above=r.top-topbar.offsetHeight-22;
  const down=below>=el.scrollHeight||below>=above;
  el.style.maxHeight=Math.max(148,down?below:above)+'px';
  const y=down?r.bottom+9:r.top-9-el.offsetHeight;
  el.style.left=x+'px';
  el.style.top=Math.max(10,Math.min(innerHeight-10-el.offsetHeight,y))+'px';
}
function showDetail(anchor,body){
  hideDetail();
  if(!anchor)return;
  detailAnchor=anchor;
  const popup=document.createElement('aside');
  popup.id='detail-popup';
  popup.setAttribute('role','dialog');
  popup.setAttribute('aria-label',tr('details'));
  popup.innerHTML=button('hideDetail','close',tr('closeDetail'))+body;
  popup.querySelector('button').onclick=()=>{anchor.focus({preventScroll:true});hideDetail();};
  anchor.setAttribute('aria-expanded','true');
  document.body.append(popup);
  positionDetail();
}
function showIssue(i){
  const issue=gradeNow().result.issues[i];
  const anchor=$('#anchor-'+i)||$('#issue-'+i+' .issue-where');
  showDetail(anchor,`<h3 class="${issue.criterion}"><span class="tag">${code(issue.criterion)}</span>${esc(issue.label||fullname(issue.criterion))}</h3>
    <p>${esc(issue.explanation)}</p>
    <p class="detail-fix"><span>${issue.original?tr('replace'):tr('insert')}</span> <strong lang="en">${esc(issue.replacement)}</strong></p>
    ${issue.offset==null?'':`<button class="link" data-action="try:${i}">${icon(tried.has(i)?'history':'check',15)}${tried.has(i)?tr('undoChange'):tr('tryChange')}</button>`}`);
}
document.addEventListener('click',e=>{
  lastClickedMark=e.target.closest('mark');
  if(!e.target.closest('#detail-popup,#page-find,[data-action="find"]'))hideDetail();
},true);
document.addEventListener('scroll',positionDetail,true);
window.addEventListener('resize',positionDetail);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&detailAnchor&&!modal.open&&!$('#page-find')){
    e.preventDefault();detailAnchor.focus({preventScroll:true});hideDetail();
  }
});

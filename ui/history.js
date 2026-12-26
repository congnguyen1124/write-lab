'use strict';
let historyTask='1', historyFilter='all', historySeq=0, historyTimer, historyQuery='', historyRows=[];
function historyTabs(){
  return ['1','2'].map(t=>`<button class="${historyTask===t?'selected':''}" aria-pressed="${historyTask===t}" data-action="historyTask:${t}">${icon(t==='1'?'chart':'text',17)}Task ${t}</button>`).join('');
}
async function history(){
  await flush();
  if(page!=='history')historyTask=(page==='intake'||demo)?'2':task;
  demo=null;page='history';trackWriting();header();
  main.className='scroll-page';
  main.innerHTML=`<div class="history-page">
    <div class="history-title"><h1>${tr('historyTitle')}</h1><button data-action="demo" class="secondary">${icon('book',17)}${tr('sampleReview')}</button></div>
    <div class="history-tools"><div class="segments" id="history-tabs" aria-label="${tr('historyTasks')}">${historyTabs()}</div>
    <div class="search">${icon('search')}<input type="search" id="search" placeholder="${tr('searchHistory')}" aria-label="${tr('findEssay')}"></div>
    <select aria-label="${tr('status')}" id="filter"><option value="all">${tr('allEssays')}</option><option value="draft">${tr('draft')}</option><option value="submitted">${tr('awaitingGrade')}</option><option value="grade">${tr('graded')}</option></select></div>
    <div id="history-list"></div></div>`;
  $('#filter').value=historyFilter;
  $('#search').value=historyQuery;
  $('#search').oninput=()=>{clearTimeout(historyTimer);historyTimer=setTimeout(()=>showList().catch(fail),150);};
  $('#filter').onchange=e=>{historyFilter=e.target.value;showList().catch(fail);};
  await showList();
}
function questionPreview(row){
  const c=row.chart;
  const visual=c?(isDiagram(c)?diagramPreview(c):c.kind==='table'?plotTable(c):plotGraphic(c,false,true)):
    `<div class="paper-preview">${icon('pen',29)}<i></i><i></i><i></i></div>`;
  return `<div class="thumbnail" aria-hidden="true"><span>${esc(row.kind)}</span>${visual}</div>`;
}
async function showList(){
  if(page!=='history')return;
  const n=++historySeq;
  historyQuery=$('#search').value;
  const rows=await rpc('history',{query:historyQuery,task:historyTask,filter:historyFilter});
  if(n!==historySeq||page!=='history')return;
  historyRows=rows;
  $('#history-list').innerHTML=rows.map((row,i)=>{
    const grades=row.versions.filter(v=>v.kind==='grade');
    return `<article class="history-item card" data-action="versions:${i}">
      ${questionPreview(row)}
      <div class="history-summary">
        <h3 lang="en"><button data-action="versions:${i}" title="${esc(row.title)}">${esc(row.title)}</button></h3>
        <p lang="en">${esc(row.question)}</p>
        <footer><small>${dateLabel(row.updated)} · ${versionCount(row)}${row.running?` ${tr('runningState')}`:''}</small>
          ${grades.length?`<b>Band ${asBand(grades[0].band)}</b>`:`<small>${row.count} ${tr('words')}</small>`}
          <div class="grow"></div><button class="link" data-action="versions:${i}">${tr('viewAttempts')} ${icon('arrow',16)}</button>
        </footer>
      </div></article>`;
  }).join('')||`<div class="empty">${tr('noMatch')}</div>`;
}
const versionCount=row=>row.versions.length===1?tr('oneVersion'):row.versions.length+' '+tr('versions');
function versionsDialog(i){
  const row=historyRows[i];
  dialog(row.title,`<div class="version-question" lang="en">${esc(row.question)}</div>
    <div class="version-table"><table>
    <thead><tr><th>${tr('version')}</th><th>Task</th><th>${tr('type')}</th><th>${tr('savedAt')}</th><th>${tr('writingTime')}</th><th>Band</th><th>${tr('actions')}</th></tr></thead>
    <tbody>${row.versions.map((v,j)=>{
      const ref=i+':'+j;
      const name={draft:tr('draft'),submitted:tr('submission'),grade:tr('gradedEssay')}[v.kind];
      return `<tr><td>${name}<small>${v.count} ${tr('words')}</small></td><td>Task ${historyTask}</td><td lang="en">${esc(row.kind)}</td>
        <td>${new Date(v.at).toLocaleDateString(localRegion())}<small>${new Date(v.at).toLocaleTimeString(localRegion(),{hour12:false})}</small></td>
        <td>${v.elapsed==null?'—':duration(v.elapsed)}</td><td><b>${v.band==null?'—':asBand(v.band)}</b></td>
        <td><div class="version-actions"><button class="link" data-action="viewVersion:${ref}">${v.kind==='draft'?tr('openDraft'):tr('review')}</button>
        <button class="link" data-action="retryVersion:${ref}">${tr('rewrite')}</button>
        ${v.count?`<button class="link" data-action="gradeVersion:${ref}">${v.grade_id?tr('regrade'):tr('gradeEssay')}</button>`:''}</div></td></tr>`;
    }).join('')}</tbody></table></div>`,
    `<small class="grow">${versionCount(row)} · Task ${historyTask}</small>
    <button class="primary" data-action="open:${row.id}:${historyTask}">${icon('pen',16)}${row.count?tr('resume'):tr('open')}</button>`,'version-dialog');
}
let rewriteSource;
function rewriteDialog(version,t){
  rewriteSource={id:version.id,task:t,grade_id:version.grade_id,submitted:version.kind==='submitted'};
  dialog(`${tr('rewriteTask')} `+t,`<p>${tr('newAttempt')}</p>
    ${version.external?'':`<p class="help">${tr('rewriteTimer')}</p>`}`,
    `<button class="secondary" data-action="startRewrite:blank">${tr('startBlank')}</button>
    ${version.count?`<button class="primary" data-action="startRewrite:copy">${icon('copy',16)}${tr('editCopy')}</button>`:''}`,'compact');
}
async function historyAction(act,a,b){
  if(act==='historyTask'){
    historyTask=a;$('#history-tabs').innerHTML=historyTabs();
    $('#history-list').replaceChildren();
    await showList();return;
  }
  if(act==='versions')return versionsDialog(a);
  if(act==='startRewrite'){
    await flush();
    useItem(await rpc('rewrite',{...rewriteSource,copy:a==='copy'}));
    closeDialog();renderWrite();$('.fields textarea,#external-essay')?.focus();return;
  }
  const version=historyRows[a].versions[b];
  if(act==='retryVersion')return rewriteDialog({...version,external:historyRows[a].external},historyTask);
  const value=await rpc('load',{id:version.id});
  useItem(value,historyTask);
  closeDialog();
  if(act==='gradeVersion')return gradeDialog(version.kind==='submitted',version.grade_id);
  if(version.grade_id)return review(version.grade_id);
  if(version.kind==='submitted')return submittedDialog(historyTask);
  renderWrite();
}

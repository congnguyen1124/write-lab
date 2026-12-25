// The grade itself is immutable. Only per-attempt review ticks are stored separately.
const noteLabels={issues:'Lỗi cần sửa', expressions:'Từ vựng & collocations', grammar:'Ngữ pháp'};
const kindsOfWord={word:'Từ',phrase:'Cụm từ',collocation:'Collocation'};
let noteGroup='issues';

function notebook(result){
  const issues=result.issues;
  // For older grades, reuse the saved corrections and rewrite without an API request.
  const expressions=(result.expressions||[]).map(entry=>{
    if(entry.example)return entry;
    const excerpt=result.rewrite.flatMap(p=>p.split(/(?<=[.?!])\s+/))
      .find(s=>s.toLowerCase().includes(entry.phrase.toLowerCase()));
    return {...entry,example:excerpt||''};
  });
  if(!expressions.length){
    for(const x of issues.filter(issue=>issue.criterion==='LX')){
      expressions.push({phrase:x.replacement,meaning:x.explanation,example:'',legacy:true});
    }
  }
  let grammar=result.grammar||[];
  if(!grammar.length){
    grammar=issues.filter(x=>x.criterion==='GR').map(x=>({
      topic:x.section,original:x.original,explanation:x.explanation,example:x.replacement,
    }));
    if(!grammar.length && result.scores.GR.advice)grammar.push({
      topic:'Lưu ý của giáo viên',pattern:'',explanation:result.scores.GR.advice,example:'',
    });
  }
  return {issues,expressions,grammar};
}
function noteProgress(groups,grade){
  const all=Object.entries(groups).flatMap(([key,rows])=>rows.map((_,i)=>key+'-'+i));
  const checked=new Set(grade.reviewed||[]);
  const done=all.filter(k=>checked.has(k)).length;
  return `<progress aria-label="Tiến độ ôn tập" max="${all.length||1}" value="${done}"></progress>Đã ôn ${done}/${all.length}`;
}
function noteCells(group,note,i){
  if(group==='issues'){
    return `<td><button class="note-location ${note.criterion}" data-action="findIssue:${i}" title="Xem lỗi trong bài viết">
      <span class="tag">${code(note.criterion)}</span>${esc(note.section)}${icon('arrow',14)}</button>${note.original?`<div class="note-original" lang="en">${esc(note.original)}</div>`:'<em>Thiếu ý</em>'}</td>
      <td class="note-correction" lang="en">${esc(note.replacement)}</td>
      <td>${esc(note.explanation)}</td>`;
  }
  if(group==='expressions'){
    const kind=kindsOfWord[note.kind]||(note.legacy?'Cách sửa':'Cụm từ');
    return `<td><strong lang="en">${esc(note.phrase)}</strong><span class="note-kind">${esc(kind)}</span></td>
      <td>${esc(note.meaning)}</td><td class="note-example" lang="en">${esc(note.example||'—')}</td>`;
  }
  return `<td><strong>${esc(note.topic)}</strong>${note.pattern?`<span class="note-pattern" lang="en">${esc(note.pattern)}</span>`:''}${note.original?`<del class="note-original" lang="en">${esc(note.original)}</del>`:''}</td>
    <td>${esc(note.explanation)}</td><td class="note-example" lang="en">${esc(note.example||'—')}</td>`;
}
function notesHTML(g){
  const groups=notebook(g.result);
  const headings={
    issues:['Bài gốc','Cách sửa','Vì sao cần sửa'],
    expressions:['Từ và cụm từ','Nghĩa và cách dùng','Ví dụ'],
    grammar:['Cấu trúc','Điểm cần chú ý','Ví dụ đúng']
  };
  const zero={
    issues:'Bài này không có lỗi được đánh dấu.',
    expressions:'Lần chấm này chưa có ghi chú từ vựng.',
    grammar:'Lần chấm này chưa có ghi chú ngữ pháp.'
  };
  const rows=groups[noteGroup];
  const checked=new Set(g.reviewed||[]);
  return `<section class="card notes-book">
    <div class="notes-head"><h2>${icon('book',21)}Ghi chú ôn tập</h2><div class="grow"></div>
      <span id="notes-progress">${noteProgress(groups,g)}</span>
      <button class="secondary" data-action="copyNotes">${icon('copy',16)}Sao chép tất cả</button>
    </div>
    <div class="notes-groups">${Object.keys(noteLabels).map(k=>`<button data-action="noteGroup:${k}" aria-pressed="${noteGroup===k}">${noteLabels[k]} <span>${groups[k].length}</span></button>`).join('')}</div>
    ${rows.length?`<table class="notes-table ${noteGroup}"><colgroup><col class="tick"><col class="term"><col class="use"><col></colgroup>
      <thead><tr><th scope="col" aria-label="Đã ôn">${icon('check',17)}</th>${headings[noteGroup].map(label=>`<th scope="col">${label}</th>`).join('')}</tr></thead>
      <tbody>${rows.map((note,i)=>{
        const key=noteGroup+'-'+i;
        return `<tr class="${checked.has(key)?'reviewed':''}"><td><input type="checkbox" class="note-check" data-note="${key}"
          aria-label="Đã ôn ${noteLabels[noteGroup]}, dòng ${i+1}" ${checked.has(key)?'checked':''}></td>${noteCells(noteGroup,note,i)}</tr>`;
      }).join('')}</tbody></table>`:`<div class="empty">${zero[noteGroup]}</div>`}
  </section>`;
}
function notesText(){
  const g=gradeNow(), data=notebook(g.result);
  const lines=[`${activeExam().title} · Task ${taskOfReview()} · Band ${asBand(g.result.band)}`];
  for(const [group,notes] of Object.entries(data)){
    lines.push('',noteLabels[group].toUpperCase());
    if(!notes.length)lines.push('Không có mục nào.');
    notes.forEach((n,i)=>{
      const tick=(g.reviewed||[]).includes(group+'-'+i)?'[x]':'[ ]';
      if(group==='issues')lines.push(`${tick} ${code(n.criterion)} · ${n.section} · ${n.original||'Thiếu ý'} → ${n.replacement}`,'    '+n.explanation);
      else if(group==='expressions')lines.push(`${tick} ${n.phrase} (${kindsOfWord[n.kind]||(n.legacy?'Cách sửa':'Cụm từ')}) — ${n.meaning}`);
      else lines.push(`${tick} ${n.topic}${n.pattern?' · '+n.pattern:''}`,'    '+n.explanation);
      if(n.example)lines.push('    '+n.example);
    });
  }
  return lines.join('\n');
}
document.addEventListener('change',async e=>{
  const box=e.target;
  if(!box.matches('.note-check'))return;
  const g=gradeNow(),note_id=box.dataset.note,checked=box.checked;
  box.disabled=true;
  try{
    if(!demo)await rpc('markNote',{grade_id:g.id,note_id,checked});
    const marks=new Set(g.reviewed||[]);
    if(checked)marks.add(note_id);else marks.delete(note_id);
    g.reviewed=[...marks];
    if(page==='review'&&gradeNow()===g&&reviewTab==='notes'){
      $('#notes-progress').innerHTML=noteProgress(notebook(g.result),g);
      const visible=$('.note-check[data-note="'+note_id+'"]');
      if(visible){
        visible.checked=checked;
        visible.closest('tr').classList.toggle('reviewed',checked);
      }
    }
  }catch(err){box.checked=!checked;fail(err);}
  finally{box.disabled=false;}
});

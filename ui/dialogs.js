let templateData, draftRequest={topic:'',kind:'random'}, afterSettings='', templateKind='exam';
function dialog(title,body,actions='',size=''){
  if($('#toast'))document.body.append($('#toast'));
  modal.onmousedown=null;
  modal.className=size;
  modal.innerHTML=`<div class="dialog-title"><h2 id="dialog-title">${esc(title)}</h2>${busy?'':button('close','close','Đóng')}</div>
    <div class="dialog-body">${body}</div>${actions?`<div class="dialog-actions">${actions}</div>`:''}`;
  if(!modal.open)modal.showModal();
  modal.querySelector('[autofocus]')?.focus();
}
function closeDialog(){
  const t=$('#toast');
  if(t)document.body.append(t);
  modal.close();
  modal.innerHTML='';
}
modal.addEventListener('cancel',e=>{e.preventDefault();if(!busy)closeDialog();});
function buttons(action,label,back='close',glyph=''){
  return `<button class="secondary" data-action="${back}">${back==='close'?'Hủy':'Quay lại'}</button><button class="primary" data-action="${action}">${glyph?icon(glyph,17):''}${esc(label)}</button>`;
}
function targetOptions(){
  return Array.from({length:17},(_,i)=>9-i*.5).map(b=>`<option value="${b}" ${b===settings.target?'selected':''}>${asBand(b)}</option>`).join('');
}
function newDialog(){
  const values=[['random','Ngẫu nhiên'],['line','Biểu đồ đường'],['bar','Biểu đồ cột'],['table','Bảng số liệu']];
  dialog('Tạo đề mới',`<p class="help first">GPT tạo cả hai Task và chuẩn bị sẵn gợi ý cho từng Task. Đồng hồ 60 phút dùng chung cho cả hai Task, chạy liên tục từ khi bạn bấm Bắt đầu hoặc nhập bài.</p>
    <label>Chủ đề hoặc yêu cầu riêng <span class="subtle">· Không bắt buộc</span>
    <textarea id="topic" autofocus rows="3" maxlength="800" placeholder="Ví dụ: Social – tác động của mạng xã hội đến tình bạn. Task 2 dạng thảo luận hai quan điểm.">${esc(draftRequest.topic)}</textarea></label>
    <label>Dạng đề Task 1<select id="kind">${values.map(([k,label])=>`<option value="${k}" ${draftRequest.kind===k?'selected':''}>${label}</option>`).join('')}</select></label>
    <button class="link" data-action="template:new">${icon('file',16)}Chỉnh hướng dẫn tạo đề (.md)${icon('arrow',15)}</button>
    <p class="help">${settings.ready?esc(selectedName())+' · '+billingLabel()+' · Một lượt cho cả đề và gợi ý.':'Chọn ChatGPT, 9Router hoặc API Key để tạo đề.'}</p>`,
    buttons('generate',settings.ready?'Tạo đề':'Kết nối GPT','close','spark'));
}
function gradeDialog(submitted=false){
  gradeSubmitted=submitted;
  const n=total((submitted?item.timer.snapshot:item.answers)[task]), min=taskMin(task);
  if(!n){toast('Hãy viết hoặc nhập bài trước khi chấm.',true);$('.fields textarea').focus();return;}
  if(!settings.ready){showSettings('grade');return;}
  dialog('Chấm Task '+task+(submitted?' · Bài đã nộp':item.timer?.submitted?' · Bản hiện tại':''),`<p>Bài có <b>${n} từ</b>. GPT sẽ chấm theo ${task==='1'?'TA':'TR'}, CC, LX và GR, lập bảng ghi chú lỗi, từ vựng và ngữ pháp rồi viết lại bài hướng tới band <b>${asBand(settings.target)}</b>.</p>
    ${n<min?`<p class="callout">Bài còn thiếu ${min-n} từ so với yêu cầu. Bạn vẫn có thể chấm bản hiện tại.</p>`:''}
    <p class="help">Gửi riêng Task ${task} tới ${esc(selectedName())} · ${billingLabel()}. Điểm chỉ dùng để luyện tập. Lần chấm này sẽ được lưu lại.</p>`,
    buttons('doGrade','Chấm bài','close','spark'),'compact');
}
function zoom(){
  dialog(kinds[activeExam().chart.kind],chartHTML(activeExam().chart,bigTable,true),'','wide');
}
function captureNew(){
  if($('#topic'))draftRequest={topic:$('#topic').value,kind:$('#kind').value};
}
let backTo='';
async function editTemplate(from){
  backTo=from;
  templateKind=from==='teacher'?'teacher':'exam';
  captureNew();
  templateData=await rpc('template',{kind:templateKind});
  const teacher=templateKind==='teacher';
  dialog(teacher?'Phong cách giáo viên':'Hướng dẫn tạo đề',`<p class="help first">${teacher?'Hồ sơ này được dùng cho cả gợi ý và chấm bài. Chỉnh giọng văn, cách nối ý và những cụm từ bạn muốn luyện.':'Nội dung này được gửi kèm mỗi lần tạo đề. Bạn có thể chỉnh trực tiếp bằng trình soạn thảo Markdown.'}</p>
    <textarea id="template" maxlength="12000" spellcheck="false" aria-label="Nội dung Markdown">${esc(templateData.text)}</textarea>
    <p class="file-path">${esc(templateData.path)}</p>
    <button class="link" data-action="restoreTemplate">${icon('history',15)}Khôi phục nội dung mặc định</button>`,
    buttons('saveTemplate','Lưu hướng dẫn','backTemplate'),'large');
}
function pasteDialog(){
  dialog('Nhập cả bài viết',`<p class="help first">Dán bài bằng tiếng Anh. Tách 4 đoạn bằng dòng trống. Thứ tự gồm ${sections[task].join(', ')}. Nội dung mới sẽ thay các ô của Task ${task}.</p><textarea id="paste" lang="en" writingsuggestions="false" spellcheck="false" autocomplete="off" autocorrect="off" autocapitalize="off" rows="10" autofocus placeholder="Dán nội dung vào đây…"></textarea>`,
    buttons('doPaste','Chia vào 4 ô'),'large');
}
async function aiAction(action){
  if(hintRequest){toast('Đang lấy gợi ý. Vui lòng chờ phản hồi hoặc dừng yêu cầu đó trước.',true);return;}
  await flush();
  busy=true;
  const grading=action==='grade';
  dialog(grading?'Đang chấm Task '+task:'Đang tạo đề và gợi ý',`<div class="loading"><span class="spinner"></span>${esc(settings.model)} đang xử lý…</div><p class="help">${grading?'Bài đã được lưu trên máy.':'Cả hai Task sẽ mở khi đã có đủ ý tưởng và cách diễn đạt lại đề.'} Khi dừng chờ, yêu cầu đã gửi vẫn có thể được tính vào mức sử dụng.</p>`,
    '<button class="secondary" data-action="cancel">Dừng chờ</button>','compact');
  try{
    const result=await rpc(action,grading?{id:item.id,task,submitted:gradeSubmitted}:draftRequest);
    closeDialog();
    useItem(result,grading?task:'1');
    if(grading)review();
    else{draftRequest={topic:'',kind:'random'};renderWrite();toast('Đã tạo đề và gợi ý cho cả hai Task.');}
  }catch(e){
    busy=false;
    if(planFailure(e))return;
    if(grading)gradeDialog(gradeSubmitted);else newDialog();
    fail(e);
  }finally{busy=false;}
}
async function dialogAction(act,a){
  if(act.startsWith("router"))return routerAction(act,a);
  switch(act){
    case 'close':closeDialog();break;
    case 'settings':showSettings();break;
    case 'keyPage':await rpc('keyPage');break;
    case 'goal':
      dialog('Band mục tiêu',`<label>Band cho bài viết lại<select id="target">${targetOptions()}</select></label><p class="help">Áp dụng từ lần chấm tiếp theo. Điểm bài gốc được đánh giá độc lập với mục tiêu.</p>`,buttons('saveGoal','Lưu mục tiêu'),'compact');break;
    case 'saveGoal':case 'saveSettings':await savePreferences(act==='saveSettings');break;
    case 'provider':draftProvider=a;settingsForm();break;
    case 'login':case 'addAccount':case 'refreshModels':case 'logout':await accountAction(act);break;
    case 'usagePage':await rpc('usagePage');break;
    case 'welcomeDone':settingsForm();break;
    case 'askLogout':
      dialog('Đăng xuất ChatGPT?', '<p>Ngắt phiên trên Mac này. Bài viết và điểm vẫn được giữ. WriteLab không tự chuyển sang API Key.</p>',
        buttons('logout','Đăng xuất','welcomeDone'),'compact');break;
    case 'clearKey':
      dialog('Xóa API key?',`<p>Gỡ key ${settings.keySource==='session'?'khỏi phiên này':'khỏi macOS Keychain'}. Bài viết và kết quả vẫn được giữ.</p>`,buttons('confirmClear','Xóa key','backSettings'),'compact');break;
    case 'backSettings':settingsForm();break;
    case 'confirmClear':updateSettings(await rpc('clearKey'));settingsForm();break;
    case 'new':newDialog();break;
    case 'generate':
      captureNew();
      if(!settings.ready)showSettings('new');else await aiAction('generate');
      break;
    case 'grade':gradeDialog();break;
    case 'doGrade':await aiAction('grade');break;
    case 'cancel':await rpc('cancel');break;
    case 'template':await editTemplate(a);break;
    case 'restoreTemplate':$('#template').value=templateData.default;break;
    case 'saveTemplate':await rpc('writeTemplate',{kind:templateKind,text:$('#template').value});
    // Return to the form that opened the editor.
    case 'backTemplate':if(backTo==='new')newDialog();else settingsForm();break;
    case 'paste':pasteDialog();break;
    case 'doPaste':{
      const text=$('#paste').value.trim();
      let paras=text.split(/\n\s*\n/);
      if(paras.length===1)paras=text.split(/\n/);
      if(paras.length!==4||!paras.every(s=>s.trim()))throw new Error('Cần đúng 4 đoạn. Hãy kiểm tra lại các dòng trống.');
      item.answers[task]=paras.map(p=>p.trim());
      touch(true);await startExam();closeDialog();renderWrite();await flush();break;
    }
    case 'keep':
      if(demo||!tried.size)return;
      dialog('Dùng bản đã sửa?',`<p>Thay nội dung đang viết của Task ${task} bằng bài gốc đã áp dụng ${tried.size} thay đổi. Phần chỉnh tay chưa chấm trong bản nháp sẽ bị thay thế. Các lần chấm trước vẫn được giữ.</p>`,
        buttons('confirmKeep','Dùng bản sửa'),'compact');break;
    case 'confirmKeep':
      if(demo||!tried.size)return;
      item.answers[task]=revisedAnswers();touch(true);await flush();
      closeDialog();renderWrite();toast('Đã lưu phiên bản mới vào bản nháp.');break;
  }
}

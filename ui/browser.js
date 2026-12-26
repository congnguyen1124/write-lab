'use strict';
// The installed app keeps using WKScriptMessageHandler. HTTP is opt-in via web.py.
const browserRPC=(()=>{
  if(location.protocol==='file:')return null;
  const client=crypto.randomUUID();
  const token=location.hash.slice(1)||sessionStorage.getItem('writelab-session');
  if(location.hash){
    sessionStorage.setItem('writelab-session',token);
    window.history.replaceState(null,'',location.pathname);
  }
  const expired='Mở lại đường dẫn WriteLab từ Terminal. Reopen the private link printed in Terminal.';
  window.addEventListener('keydown',event=>{
    if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==='s'){
      event.preventDefault();
      window.shortcut('save');
    }
  });
  function unsaved(){
    return !!item&&(dirty!==saved||saving||intakeChanged||intakeSaving||starting);
  }
  // Flush as soon as a tab is backgrounded. Keep the browser's exit warning
  // while a save is outstanding, including after a lost connection.
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden&&unsaved())flush().catch(fail);
  });
  window.addEventListener('beforeunload',event=>{
    if(unsaved()||busy||hintRequest){
      if(unsaved())flush().catch(fail);
      event.preventDefault();
      event.returnValue=true;
    }
  });
  return async(action,data)=>{
    if(!token)throw new Error(expired);
    if(action==='copy'){
      await navigator.clipboard.writeText(data.text);
      return true;
    }
    const body=JSON.stringify([client,action,data]);
    const persist=['save','intake','timer'].includes(action);
    let response;
    try{
      response=await fetch('/rpc',{method:'POST',body,credentials:'omit',redirect:'error',
        keepalive:persist&&document.hidden&&new Blob([body]).size<60000,
        headers:{'Content-Type':'application/json','Authorization':'Bearer '+token}});
    }catch{
      throw new Error(strings.webOffline||'WriteLab is offline. Start web.py in Terminal and reopen its link.');
    }
    if(response.status===403)throw new Error(expired);
    if(!response.ok)throw new Error('WriteLab · HTTP '+response.status);
    const message=await response.json();
    if(message.error)throw new Error(message.error);
    return message.result;
  };
})();

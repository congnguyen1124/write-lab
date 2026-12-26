'use strict';
// Native Find menu and the keyboard shortcut share the same local, page-only search.
const pageFind=(()=>{
  let panel,input,counter,root,returnFocus,hits=[],current=-1,mirrors=[],observer,refresh;
  const isField=el=>el?.matches('textarea,input[type="search"],input[type="text"],input:not([type])');
  // Normalise both sides for matching, then map UTF-16 offsets back to the
  // unmodified source. This also handles decomposed Vietnamese pasted on macOS.
  function fold(value,offsets){
    let text='';
    for(const part of value.matchAll(/\s+|\P{M}\p{M}*|\p{M}+/gu)){
      const raw=part[0];
      const chars=/^\s/u.test(raw)?' ':raw.toLowerCase().normalize('NFD')
        .replace(/\p{M}/gu,'').replace(/đ/g,'d').replace(/[‘’ʼ]/g,"'")
        .replace(/[“”]/g,'"').replace(/[‐‑‒–—]/g,'-');
      if(offsets)for(let i=0;i<chars.length;i++)offsets.push(part.index);
      text+=chars;
    }
    offsets?.push(value.length);
    return text;
  }
  function* matches(source,query){
    const offsets=[],text=fold(source,offsets);
    for(let pos=0;(pos=text.indexOf(query,pos))!==-1;pos+=query.length){
      const start=offsets[pos],end=offsets[pos+query.length];
      if(end>start)yield {start,end};
    }
  }
  function selection(){
    const active=document.activeElement;
    if(active?.closest('#page-find')||active?.matches('input[type=password]'))return '';
    if(isField(active)){
      const value=active.value.slice(active.selectionStart,active.selectionEnd).trim();
      if(value)return value;
    }
    return getSelection().toString().trim();
  }
  function clear(){
    CSS.highlights?.delete('find-hits');
    mirrors.forEach(m=>m.node.remove());mirrors=[];
    $$('.find-rect').forEach(el=>el.remove());
    hits=[];current=-1;
  }
  function close(restore=true){
    if(!panel)return;
    observer.disconnect();cancelAnimationFrame(refresh);
    clear();panel.remove();panel=null;
    if(restore&&returnFocus?.isConnected)returnFocus.focus({preventScroll:true});
  }
  function mirror(field,query){
    // Native text controls cannot contain DOM ranges. Overlay an exact, transparent
    // text layout so the caret, value, undo stack and selection stay untouched.
    const node=document.createElement('div'),style=getComputedStyle(field);
    node.className='find-mirror';
    for(const key of ['font','fontSize','fontFamily','fontWeight','lineHeight','letterSpacing','wordSpacing',
      'textAlign','textIndent','tabSize','padding','borderWidth','borderStyle','wordBreak','overflowWrap']){
      node.style[key]=style[key];
    }
    node.style.whiteSpace=field.tagName==='TEXTAREA'?'pre-wrap':'pre';
    node.style.boxSizing='border-box';
    node.style.borderColor='transparent';
    node.setAttribute('aria-hidden','true');
    let end=0;
    for(const m of matches(field.value,query)){
      const span=document.createElement('span');
      span.textContent=field.value.slice(m.start,m.end);
      node.append(field.value.slice(end,m.start),span);
      hits.push({range:span,el:field,field,offset:m.start});
      end=m.end;
    }
    if(!end)return;
    node.append(field.value.slice(end));
    panel.parentElement.append(node);
    mirrors.push({field,node});
  }
  function clipParent(el,rect){
    let top=rect.top,left=rect.left,right=rect.right,bottom=rect.bottom;
    for(let p=el.parentElement;p&&p!==document.body;p=p.parentElement){
      if(getComputedStyle(p).overflow==='visible')continue;
      const r=p.getBoundingClientRect();
      top=Math.max(r.top,top);left=Math.max(r.left,left);bottom=Math.min(r.bottom,bottom);right=Math.min(r.right,right);
    }
    return {top,left,right,bottom};
  }
  function layout(){
    if(!panel)return;
    for(const {node,field} of mirrors){
      const r=field.getBoundingClientRect(),clip=clipParent(field,r);
      const scrollbar=Math.max(0,field.offsetWidth-field.clientWidth-2*field.clientLeft);
      Object.assign(node.style,{left:r.left+'px',top:r.top+'px',width:(r.width-scrollbar)+'px',height:r.height+'px',
        clipPath:`inset(${clip.top-r.top}px ${r.right-clip.right}px ${r.bottom-clip.bottom}px ${clip.left-r.left}px)`});
      node.scrollTop=field.scrollTop;node.scrollLeft=field.scrollLeft;
    }
    // SVG text and existing correction marks need a reliable active outline.
    $$('.find-rect').forEach(el=>el.remove());
    hits.forEach(({range,el,field},i)=>{
      if(field||(i!==current&&CSS.highlights&&!(el instanceof SVGElement)))return;
      for(const rect of range.getClientRects()){
        const r=clipParent(el,rect);
        if(r.right<=r.left||r.bottom<=r.top)continue;
        const box=document.createElement('div');
        box.className='find-rect'+(i===current?' current':'');
        Object.assign(box.style,{top:r.top+'px',left:r.left+'px',width:r.right-r.left+'px',height:r.bottom-r.top+'px'});
        panel.parentElement.append(box);
      }
    });
  }
  function reveal(hit){
    layout();
    for(let p=hit.field||hit.el;p&&p!==document.body;p=p.parentElement){
      if(!/(auto|scroll|hidden)/.test(getComputedStyle(p).overflow))continue;
      const rect=hit.range.getClientRects()[0]||hit.range.getBoundingClientRect(), view=p.getBoundingClientRect();
      const inset=p.matches('.hint-pane')&&!hit.el.closest('.hint-tabs')?($('.hint-tabs')?.offsetHeight||0):0;
      if(rect.top<view.top+3+inset||rect.bottom>view.bottom-3)
        p.scrollTop+=rect.top-view.top-(view.height+inset-rect.height)/2;
      if(rect.left<view.left||rect.right>view.right)
        p.scrollLeft+=rect.left-view.left-(view.width-rect.width)/2;
      if(hit.field)layout();
    }
    layout();
  }
  function choose(index,jump=true){
    if(hits[current]?.field)hits[current].range.classList.remove('current');
    current=hits.length?(index+hits.length)%hits.length:-1;
    if(hits[current]?.field)hits[current].range.classList.add('current');
    counter.textContent=input.value.trim()?`${current+1}/${hits.length}`:'';
    panel.querySelectorAll('[data-step]').forEach(b=>b.disabled=!hits.length);
    panel.classList.toggle('no-hits',!!input.value.trim()&&!hits.length);
    panel.classList.toggle('below-header',!!hits[current]?.el.closest('#top'));
    if(current!==-1&&jump)reveal(hits[current]);else layout();
  }
  function search(jump=true,initial=null){
    if(!panel)return;
    let index=jump?0:current;
    clear();
    const query=fold(input.value.trim());
    if(!query)return choose(0);
    // Keep adjacent inline nodes in a single run, including corrections and collocations.
    let parts=[],text='';
    function finish(){
      let i=0;
      for(const {start,end} of matches(text,query)){
        while(parts[i].end<=start)i++;
        const a=parts[i];
        while(parts[i].end<end)i++;
        const b=parts[i], range=document.createRange();
        range.setStart(a.node,start-a.start);range.setEnd(b.node,end-b.start);
        hits.push({range,el:a.node.parentElement});
      }
      parts=[];text='';
    }
    function walk(el){
      if(!el)return;
      if(el.nodeType===Node.TEXT_NODE){
        if(el.length){parts.push({node:el,start:text.length,end:text.length+el.length});text+=el.data;}
        return;
      }
      if(el.nodeType!==Node.ELEMENT_NODE||el.matches('#page-find,.find-mirror,.find-rect,#toast,select,option,input[type=password],[hidden],.thumbnail,.tooltip,script,style,svg.icon'))return;
      const style=getComputedStyle(el);
      if(style.display==='none'||style.visibility==='hidden')return;
      const block=!['inline','contents'].includes(style.display)||el.tagName==='BR'||el.localName==='text';
      if(block)finish();
      if(isField(el)){
        mirror(el,query);
      }else if(el.tagName==='DETAILS'&&!el.open)walk(el.querySelector('summary'));
      else for(const child of [...el.childNodes])walk(child);
      if(block)finish();
    }
    walk(root);finish();
    if(CSS.highlights){
      const all=new Highlight();
      for(const hit of hits)if(!hit.field)all.add(hit.range);
      CSS.highlights.set('find-hits',all);
    }
    if(initial)index=hits.findIndex(hit=>hit.field?hit.field===initial.field&&hit.offset===initial.offset:
      initial.range&&hit.range.compareBoundaryPoints(Range.START_TO_END,initial.range)>0&&
        hit.range.compareBoundaryPoints(Range.END_TO_START,initial.range)<0);
    choose(Math.min(Math.max(index,0),hits.length-1),jump);
  }
  function schedule(){
    if(!panel)return;
    cancelAnimationFrame(refresh);
    refresh=requestAnimationFrame(()=>search(false));
  }
  function open(){
    const query=selection(),active=document.activeElement;
    const initial=query?(isField(active)&&active.selectionEnd>active.selectionStart?
      {field:active,offset:active.selectionStart+active.value.slice(active.selectionStart,active.selectionEnd).indexOf(query)}:
      {range:getSelection().getRangeAt(0).cloneRange()}):null;
    if(!panel){
      returnFocus=document.activeElement;
      root=modal.open?modal:document.body;
      panel=document.createElement('div');
      panel.id='page-find';panel.setAttribute('role','search');
      panel.innerHTML=`${icon('search',17)}<input type="text" autocomplete="off" autocorrect="off" spellcheck="false" placeholder="${tr('findPage')}" aria-label="${tr('findPage')}">
        <small aria-live="polite"></small><button class="icon-btn" data-step="-1" title="${tr('previous')} ⇧↵">${icon('down',17)}</button>
        <button class="icon-btn" data-step="1" title="${tr('next')} ↵">${icon('down',17)}</button>
        <button class="icon-btn" title="${tr('close')} (Esc)">${icon('close',17)}</button>`;
      (modal.open?modal:document.body).append(panel);
      input=panel.querySelector('input');counter=panel.querySelector('small');
      input.oninput=()=>search();
      panel.onmousedown=e=>{if(e.target.closest('button'))e.preventDefault();};
      panel.onclick=e=>{
        const b=e.target.closest('button');
        if(b)b.dataset.step?choose(current+Number(b.dataset.step)):close();
      };
      observer=new MutationObserver(records=>{
        if(!panel?.isConnected)return close(false);
        const ignore='#page-find,.find-mirror,.find-rect,#toast,#timer,#submit-time,#save-state,.tooltip';
        if(records.some(m=>{
          const target=m.target.nodeType===Node.TEXT_NODE?m.target.parentElement:m.target;
          if(target?.closest(ignore))return false;
          return m.type!=='childList'||[...m.addedNodes,...m.removedNodes].some(n=>!n.matches?.(ignore));
        }))schedule();
      });
      observer.observe(root,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['hidden']});
    }
    if(query)input.value=query;
    if(initial?.range)getSelection().removeAllRanges();
    input.focus({preventScroll:true});input.select();
    search(true,initial);
  }
  document.addEventListener('keydown',e=>{
    if(e.isComposing)return;
    if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='f'){e.preventDefault();open();return;}
    if(!panel)return;
    if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();close();}
    else if((e.key==='Enter'&&e.target===input)||((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='g')){
      e.preventDefault();choose(current+(e.shiftKey?-1:1));
    }
  },true);
  document.addEventListener('input',e=>{if(panel&&e.target!==input)schedule();});
  document.addEventListener('scroll',e=>{if(panel&&!e.target.matches?.('.find-mirror'))layout();},true);
  document.addEventListener('toggle',schedule,true);
  window.addEventListener('resize',layout);
  return {open,close,next:step=>panel?choose(current+step):open()};
})();

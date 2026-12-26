const colors=['#068c80','#526fd9','#ed9344','#ab59b1'];
const kinds={get line(){return tr('line');},get bar(){return tr('bar');},get table(){return tr('table');},
  get process(){return tr('process');},get map(){return tr('map');}};
const numberFormat=new Intl.NumberFormat('en-US',{maximumFractionDigits:2});
const fmt=v=>numberFormat.format(v);
const unitTitle=c=>`${esc(c.title)} (${esc(c.unit)})`;
function plotTable(c) {
  return `<div class="table-wrap"><table><thead><tr><th>${esc(c.unit)}</th>${c.series.map(s=>`<th>${esc(s.name)}</th>`).join('')}</tr></thead>
  <tbody>${c.labels.map((label,i)=>`<tr><th>${esc(label)}</th>${c.series.map(s=>`<td>${fmt(s.values[i])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function plotGraphic(c,big,preview=false) {
  const count=c.labels.length, bars=c.kind==='bar';
  const max=Math.max(...c.series.flatMap(s=>s.values));
  const base=Math.pow(10,Math.floor(Math.log10(max/5)));
  const step=[1,1.5,2,2.5,3,4,5,6,8,10].map(m=>m*base).find(n=>n>=max/6);
  const steps=Math.ceil(max/step-1e-9);
  const percent=c.unit==='%';
  const tick=v=>fmt(v)+(percent?'%':'');
  const last=steps*step;
  const labels=c.labels.map(t=>esc(t));
  const left=Math.max(21+Math.max(...Array.from({length:steps+1},(_,n)=>tick(n*step).length))*8, bars?0:Math.max(...c.labels.map(l=>l.length))*4+10);
  const labelWidth=Math.max(...c.labels.map(l=>l.length))*8+18;
  const right=bars?12:Math.max(27,labelWidth/2);
  const width=Math.max(540, left+right+labelWidth*(count-(bars?0:1)));
  const height=big?300:254;
  const w=width-left-right, h=height-46;
  const x=i=>left+(i+(bars?.5:0))*w/(count-(bars?0:1));
  const y=v=>15+h*(1-v/last);
  let svg='';
  for(let n=0;n<=steps;n++){
    let v=n*step;
    svg+=`<line x1="${left}" y1="${y(v)}" x2="${width-right}" y2="${y(v)}" stroke="${n?'#dce5ea':'#cbd7dc'}" stroke-dasharray="${n?'4 4':'none'}"/>
      <text x="${left-12}" y="${y(v)+4}" text-anchor="end">${tick(v)}</text>`;
  }
  svg+=labels.map((t,i)=>`<text x="${x(i)}" y="${height-6}" text-anchor="middle">${t}</text>`).join('');
  c.series.forEach((s,j)=>{
    if(bars){
      const bw=w/count*.72/c.series.length;
      svg+=s.values.map((v,i)=>`<rect x="${x(i)+bw*(j-c.series.length/2)+1}" y="${y(v)}" width="${bw-2}" height="${y(0)-y(v)}" rx="2.6" fill="${colors[j]}"/>`).join('');
    }else{
      svg+=`<polyline points="${s.values.map((v,i)=>x(i)+','+y(v)).join(' ')}" fill="none" stroke="${colors[j]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
      svg+=s.values.map((v,i)=>`<circle cx="${x(i)}" cy="${y(v)}" r="4.6" fill="${colors[j]}" stroke="white" stroke-width="1.6"/>`).join('');
    }
  });
  if(preview)return `<svg class="mini-graph" viewBox="0 0 ${width} ${height}">${svg}</svg>`;
  const dx=(x(1)-x(0))/2;
  svg+=labels.map((label,i)=>{
    const start=Math.max(0,x(i)-dx), end=Math.min(width,x(i)+dx);
    const detail=c.series.map(s=>s.name+' '+fmt(s.values[i])+' '+c.unit).join(', ');
    return `<rect tabindex="0" role="img" aria-label="${label}, ${esc(detail)}" class="hover-col" data-col="${i}" x="${start}" y="0" width="${end-start}" height="${height}" fill="transparent"/>`;
  }).join('');
  return `<div class="legend">${c.series.map((s,i)=>`<span><i style="--color:${colors[i]}"></i>${esc(s.name)}</span>`).join('')}</div>
    <div class="plot-scroll"><svg class="graph" style="min-width:${width>540?Math.round(width*.72):0}px" viewBox="0 0 ${width} ${height}" aria-label="${unitTitle(c)}">${svg}</svg></div>
    <div class="tooltip" hidden></div>`;
}
function chartHTML(c, asTable=false, big=false) {
  if(isDiagram(c))return diagramHTML(c,asTable,big);
  const tabular=c.kind==='table'||asTable;
  return `<div class="chart ${big?'big':''}">
    <div class="chart-top"><strong>${unitTitle(c)}</strong>${big?'':button('zoom','expand',tr('enlarge'), 'icon-btn',16)}</div>
    ${tabular?plotTable(c):plotGraphic(c,big)}
    ${c.kind==='table'?'':`<button class="link switch-plot" data-action="${big?'switchBig':'switchPlot'}">${icon(tabular?'chart':'table',15)} ${tabular?tr('showChart'):tr('showTable')}</button>`}
  </div>`;
}
function chartHover(e){
  const el=e.target.closest('.hover-col');
  if(!el)return;
  const tip=el.closest('.chart').querySelector('.tooltip');
  const c=activeExam().chart, i=Number(el.dataset.col);
  tip.innerHTML=`<strong>${esc(c.labels[i])}</strong>${c.series.map((s,j)=>`<span><i style="background:${colors[j]}"></i>${esc(s.name)} <b>${fmt(s.values[i])} ${esc(c.unit)}</b></span>`).join('')}`;
  tip.hidden=false;
  const bounds=el.closest('.chart').getBoundingClientRect();
  const pos=el.getBoundingClientRect(), cx=pos.left+pos.width/2-bounds.left;
  tip.style.left=(cx>bounds.width/2?Math.max(2,cx-tip.offsetWidth-7):Math.min(cx+7,bounds.width-tip.offsetWidth-4))+'px';
  tip.style.top=(pos.top-bounds.top+4)+'px';
}
for(const name of ['mouseover','focusin'])document.addEventListener(name,chartHover);
for(const name of ['mouseout','focusout'])document.addEventListener(name,e=>{
  if(e.target.closest('.hover-col')) e.target.closest('.chart').querySelector('.tooltip').hidden=true;
});

'use strict';
// Only fixed, local artwork is rendered. Model-provided labels are plain text.
const isDiagram=c=>c.kind==='process'||c.kind==='map';
const stageDrawings={
  collect:'<path d="M5 19h38l-6 20H11z" fill="#c7e8df"/><path d="m11 19 8-12m18 12L29 7M18 25l1 8m10-8-1 8"/>',
  transport:'<path d="M3 9h25v24H3z" fill="#b5ddd7"/><path d="M28 16h9l8 10v7H28zm4 2v8h12"/><circle cx="12" cy="35" r="5" fill="#fff"/><circle cx="36" cy="35" r="5" fill="#fff"/>',
  wash:'<path d="M7 29v10h34V29M6 26q5-5 9 0t9 0 9 0 9 0" fill="#bce4f6"/><path d="M12 7v10m-3-3 3 3 3-3m9-10v13m-3-3 3 3 3-3m9-7v10m-3-3 3 3 3-3"/>',
  heat:'<path d="M23 43C6 41 3 25 17 13q-1 8 4 8 6-8 2-18c18 10 25 34 0 40Z" fill="#ffce8e" stroke="#b05c22"/><path d="M24 42q-11-5 0-16 10 12 0 16Z" fill="#fff4ce" stroke="#b05c22"/>',
  cool:'<path d="M24 4v40M7 14l34 20M7 34l34-20M18 8l6 6 6-6M18 40l6-6 6 6M8 21l8-2-2-8m20 0-2 8 8 2M8 27l8 2-2 8m20 0-2-8 8-2" stroke="#3e86bf"/>',
  grind:'<path d="M6 5h36L31 19H17zM6 19h36v18H6z" fill="#cae7de"/><circle cx="16" cy="28" r="6"/><circle cx="32" cy="28" r="6"/><path d="M15 42h1m8 0h1m8 0h1"/>',
  mix:'<path d="M6 17h36l-5 24H11z" fill="#d8ede5"/><path d="M24 4v28M16 29l16 6M12 23q12-4 24 0M17 10q7-4 14 0l-3 3"/>',
  filter:'<path d="M5 7h38L28 25v9l-8 4V25z" fill="#b6dce6"/><path d="M11 14h26M17 20h14M23 43h2"/>',
  dry:'<path d="M6 33h36v7H6z" fill="#ffda99"/><path d="M12 26q5-4 0-9t0-10m12 19q5-4 0-9t0-10m12 19q5-4 0-9t0-10"/>',
  store:'<path d="M9 12v24c0 8 30 8 30 0V12" fill="#c0dfeb"/><ellipse cx="24" cy="12" rx="15" ry="7" fill="#eef9fc"/><path d="M9 25c0 8 30 8 30 0"/>',
  package:'<path d="M24 4 43 14v21L24 45 5 35V14Z" fill="#f5d6a4" stroke="#9e6639"/><path d="m5 14 19 10 19-10M24 24v21M15 9l19 10v8" stroke="#9e6639"/>',
  press:'<path d="M6 6h36v7H6zm14 7h8v10h-8zM10 23h28v6H10zM6 38h36v5H6z" fill="#b5ddd7"/><path d="M14 34h20" stroke="#d58943"/>',
  water:'<path d="M24 4C20 12 9 23 9 30a15 15 0 0 0 30 0C39 23 28 12 24 4Z" fill="#bde6fa" stroke="#3579ab"/><path d="M15 29q0 7 7 9" stroke="white"/>',
  sun:'<circle cx="24" cy="24" r="11" fill="#ffd16d" stroke="#c3892f"/><path d="M24 3v5m0 32v5M3 24h5m32 0h5M9 9l4 4m22 22 4 4m0-30-4 4M13 35l-4 4" stroke="#c3892f"/>',
  grow:'<path d="M23 32Q3 32 5 13q19 0 18 19ZM24 25Q23 6 43 5q1 19-19 20Z" fill="#b9df9e"/><path d="M24 40V25l10-10M24 32 13 22M9 41h30"/>',
  inspect:'<circle cx="21" cy="21" r="15" fill="#caece3"/><path d="m32 32 11 11M14 21l5 5 9-10"/>',
  factory:'<path d="M5 41V23l12-9v9l12-9v9l5-4 1-13h6l2 35z" fill="#c4e0eb"/><path d="M12 31h3m7 0h3m7 0h3"/>',
  recycle:'<path d="M11 23 20 8q4-6 8 0l6 10m1-8-1 8-8-2M37 24l6 10q3 6-6 6H24m6-6-6 6 6 5m-13-5H9q-7 0-4-7l6-10m2 8-2-8-8 2"/>',
  cloud:'<path d="M12 33a10 10 0 0 1-1-20 13 13 0 0 1 24 4 8 8 0 0 1 0 16z" fill="#cbe5f6"/><path d="m17 38-2 5m11-5-2 5m11-5-2 5" stroke="#3e86bf"/>',
  power:'<path d="M28 3 8 28h14l-2 17 20-26H26z" fill="#ffda7c" stroke="#b37d28"/>'
};
function stageIcon(name){
  return `<svg viewBox="0 0 48 48" aria-hidden="true" fill="none" stroke="#277769" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">${stageDrawings[name]}</svg>`;
}
function processHTML(c){
  const stages=c.stages.map((s,i)=>{
    const row=Math.floor(i/2),col=[1,2,2,1][i%4],end=i===c.stages.length-1;
    const direction=i%2?'down':col===1?'right':'left';
    return `<li style="grid-row:${row+1};grid-column:${col}">
      <div class="stage-art">${stageIcon(s.icon)}<span>${i+1}</span></div>
      <div><b>${esc(s.label)}</b><small>${esc(s.detail)}</small></div>
      ${end?'':`<i class="flow-arrow ${direction}" aria-hidden="true">${icon('arrow',22)}</i>`}</li>`;
  }).join('');
  return `<ol lang="en" class="process-flow${c.cyclic?' cycle':''}">${stages}</ol>`;
}

const mapSites=['north_west','north','north_east','south_west','south','south_east'];
const mapPositions=['North-west','North','North-east','South-west','South','South-east'];
const repeated=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('');
function tree(x,y,r=7){
  return `<g transform="translate(${x} ${y})"><circle cx="2" cy="3" r="${r}" fill="#7ea37b" opacity=".42"/><circle r="${r}" fill="#65a16f" stroke="#46835c"/><circle cx="-2" cy="-2" r="${r*.61}" fill="#96c483"/></g>`;
}
function roof(x,y,w,h,fill='#cf7955'){
  return `<g transform="translate(${x} ${y})"><rect x="3" y="4" width="${w}" height="${h}" fill="#233d4833"/>
    <rect width="${w}" height="${h}" fill="${fill}" stroke="#62574b" stroke-width="1.2"/>
    <path d="M0 0H${w}L${w-6} ${h/2}H6Z" fill="#ffffff42"/><path d="M0 ${h}l6 -${h/2}h${w-12}l6 ${h/2}" fill="#00000012" stroke="#263c4c55"/></g>`;
}
function siteArt(symbol){
  switch(symbol){
    case 'houses':return repeated(6,i=>roof(12+i%3*37,3+Math.floor(i/3)*24,25,15))+tree(7,25,5)+tree(118,16,5);
    case 'apartments':return repeated(3,i=>roof(12+36*i,3,25,39,'#8996b3'));
    case 'school':return roof(17,4,84,13,'#e0a65c')+roof(17,18,19,24,'#e0a65c')+roof(82,18,19,24,'#e0a65c')+tree(47,34)+tree(71,34);
    case 'shops':return repeated(4,i=>roof(9+27*i,7,24,28,'#cd7358')+`<path d="M${9+27*i} 34h24" stroke="white" stroke-width="7" stroke-dasharray="4 4"/>`);
    case 'factory':return roof(14,6,67,37,'#8b9aa1')+repeated(3,i=>`<circle cx="${95+i%2*16}" cy="${13+Math.floor(i/2)*17}" r="7" fill="#e8e5dc" stroke="#737f83" stroke-width="2"/>`);
    case 'park':return '<rect width="120" height="48" rx="6" fill="#bcdda5"/><path d="M8 0Q95 43 119 21M57 48Q53 15 84 0" stroke="#fcf4ce" stroke-width="4" fill="none"/>'+tree(17,28,11)+tree(32,36)+tree(97,12,9)+tree(87,36);
    case 'woods':return repeated(18,i=>tree(10+(i%6)*19+(i%3)*2,9+Math.floor(i/6)*15+(i%2)*3,7+i%3));
    case 'farmland':return '<rect x="4" y="2" width="112" height="44" rx="3" fill="#e9d999"/>'+repeated(10,i=>`<path d="M${8+i*11} 42l10-36" stroke="#beac63" stroke-width="3"/>`);
    case 'sports':return '<rect x="16" y="1" width="88" height="46" rx="4" fill="#86bd84"/><g fill="none" stroke="white" stroke-width="1.6"><rect x="19" y="4" width="82" height="40"/><circle cx="60" cy="24" r="9"/><path d="M60 4v40M19 14h13v20H19M101 14H88v20h13"/></g>';
    case 'parking':return '<rect x="9" y="3" width="102" height="42" rx="3" fill="#929fa5"/>'+repeated(8,i=>`<path d="M${17+i*12} 5v11m0 16v11" stroke="white" stroke-width="2"/>`)+'<text x="60" y="30" fill="white" font-size="17" font-weight="700" text-anchor="middle">P</text>';
    case 'station':return roof(20,3,80,21,'#678caa')+'<path d="M5 32h110M5 41h110" stroke="#68737a" stroke-width="2"/><path d="M5 36.5h110" stroke="#68737a" stroke-width="12" stroke-dasharray="2 6"/>';
    case 'pond':return '<path d="M15 19C21-5 69 11 77 5S124 13 99 34S9 48 15 19Z" fill="#8cc6d7" stroke="#4998b4" stroke-width="1.5"/>'+tree(11,37)+tree(105,8);
    case 'office':return roof(14,3,40,38,'#749bb4')+roof(63,3,40,38,'#749bb4');
    case 'public':return roof(18,8,84,29,'#af8b70')+roof(45,2,30,40,'#c9a074')+tree(8,23)+tree(112,23);
    case 'vacant':return '<rect x="6" y="3" width="108" height="42" rx="5" fill="#e9e3cf" stroke="#b1aa91" stroke-width="1.7" stroke-dasharray="5 4"/>';
  }
}
function mapSVG(c,plan){
  const edge=c.southern_edge;
  const branches=[plan.west_junction,plan.east_junction].map((dir,i)=>{
    const x=i?324:168;
    return dir==='none'?'':`M${x} ${dir==='south'?109:0}V${dir==='north'?109:218}`;
  }).join(' ');
  const lots=mapSites.map((key,i)=>{
    const site=plan[key],x=90+i%3*156,y=i<3?10:131;
    const size=Math.min(16,Math.max(10,230/site.name.length));
    return `<g transform="translate(${x} ${y})"><g transform="translate(-60 3)">${siteArt(site.symbol)}</g>
      <text y="73" font-size="${size}" font-weight="600" fill="#243c39" text-anchor="middle" ${site.name.length>19?'textLength="138" lengthAdjust="spacingAndGlyphs"':''}>${esc(site.name)}</text></g>`;
  }).join('');
  const boundary=edge==='none'?'':`<path d="M0 230H492" stroke="${edge==='railway'?'#818481':'#9acfe3'}" stroke-width="24"/>
    ${edge==='railway'?'<path d="M0 230H492" stroke="#e3e4df" stroke-width="11" stroke-dasharray="8 4"/>':'<path d="M0 224Q70 218 130 224T260 224T400 224T540 224" fill="none" stroke="#d3effa" stroke-width="2"/>'}
    <rect x="203" y="220" width="86" height="20" rx="8" fill="${edge==='railway'?'#f4f3e9':'#9acfe3'}"/>
    <text x="246" y="235" text-anchor="middle" font-size="14" font-weight="600" fill="#264b60">${{railway:'Railway',river:'River',coast:'Sea'}[edge]}</text>`;
  return `<svg class="site-map" lang="en" viewBox="0 0 492 ${edge==='none'?218:242}" role="img" aria-label="${esc(c.title)} · ${esc(plan.period)}">
    <rect width="492" height="218" fill="#edf0dd"/>
    <path d="M0 109H492" stroke="#a7aba5" stroke-width="27"/><path d="${branches}" stroke="#a7aba5" stroke-width="17"/>
    <path d="M0 109H492" stroke="#fffdfa" stroke-width="24"/><path d="${branches}" stroke="#fffdfa" stroke-width="14"/>
    <path d="M0 109H492 ${branches}" stroke="#a7aaa4" stroke-width="1.4" stroke-dasharray="7 5"/>
    <rect x="${246-Math.min(156,c.main_road.length*5+8)}" y="98" width="${Math.min(312,c.main_road.length*10+16)}" height="22" fill="#fffdfa"/>
    <text x="246" y="114" text-anchor="middle" fill="#526066" font-size="15" font-weight="600" letter-spacing=".6">${esc(c.main_road)}</text>
    ${lots}${boundary}
    <g transform="translate(15,8)" fill="#2b4848"><text x="0" y="12" text-anchor="middle" font-size="13" font-weight="700">N</text>
    <path d="M0 16 7 37 0 33-7 37Z"/><path d="M0 20 0 32-5 35Z" fill="#fff"/></g>
    </svg>`;
}
function mapsHTML(c){
  return `<div class="map-pair" lang="en">${[c.before,c.after].map(plan=>`<figure><figcaption>${esc(plan.period)}</figcaption>${mapSVG(c,plan)}</figure>`).join('')}</div>`;
}
function diagramData(c){
  if(c.kind==='process'){
    return `<ol class="stage-list" lang="en">${c.stages.map(s=>`<li><b>${esc(s.label)}</b> · ${esc(s.detail)}</li>`).join('')}</ol>`;
  }
  const junction={north:'North only',south:'South only',none:'No side road',both:'North and south'};
  const row=(label,before,after)=>`<tr><th>${label}</th><td>${esc(before)}</td><td>${esc(after)}</td></tr>`;
  return `<div class="table-wrap map-table" lang="en"><table><thead><tr><th>Location</th><th>${esc(c.before.period)}</th><th>${esc(c.after.period)}</th></tr></thead><tbody>
    ${mapSites.map((key,i)=>row(mapPositions[i],c.before[key].name,c.after[key].name)).join('')}
    ${row('West junction',junction[c.before.west_junction],junction[c.after.west_junction])}
    ${row('East junction',junction[c.before.east_junction],junction[c.after.east_junction])}
    </tbody></table><p>${esc(c.main_road)} runs east–west through the centre of both maps.${c.southern_edge==='none'?'':` Southern edge · ${esc(c.southern_edge)}`}</p></div>`;
}
function diagramHTML(c,asTable,big){
  const label=asTable?'showDiagram':c.kind==='map'?'compareSites':'stepList';
  return `<div class="chart diagram ${big?'big':''}">
    <div class="chart-top"><strong lang="en">${esc(c.title)}</strong>${big?'':button('zoom','expand',tr('enlarge'),'icon-btn',16)}</div>
    ${asTable?diagramData(c):c.kind==='map'?mapsHTML(c):processHTML(c)}
    ${c.cyclic?`<div class="cycle-return" lang="en">↺ &nbsp; Return to stage 1 · ${esc(c.stages[0].label)}</div>`:''}
    <button class="link switch-plot" data-action="${big?'switchBig':'switchPlot'}">${icon(asTable?'chart':'table',15)} ${tr(label)}</button>
  </div>`;
}
function diagramPreview(c){
  if(c.kind==='map')return mapSVG(c,c.after);
  return `<div class="stage-preview">${c.stages.map(s=>stageIcon(s.icon)).join('')}</div>`;
}

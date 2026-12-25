const paths = {
  write:'<path d="M13 5H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8M17.5 3.5a2.12 2.12 0 0 1 3 3L12 15l-4 1 1-4z"/>',
  pen:'<path d="m15 5 4 4M4 16 16.7 3.3a2.83 2.83 0 0 1 4 4L8 20l-5 1z"/>',
  history:'<path d="M3 11a9 9 0 1 1 2.3 7M3 5v6h6M12 7v5l3 2"/>',
  gear:'<circle cx="12" cy="12" r="3.2"/><path d="m9.6 3 .6-1h3.6l.6 2a8.1 8.1 0 0 1 2.2 1.3l2.1-.5 1.9 3.3-1.5 1.6a8 8 0 0 1 0 4.6l1.5 1.6-1.9 3.3-2.1-.5a8.1 8.1 0 0 1-2.2 1.3l-.6 2h-3.6l-.6-2a8.1 8.1 0 0 1-2.2-1.3l-2.1.5-1.9-3.3 1.5-1.6a8 8 0 0 1 0-4.6L3.4 8.1l1.9-3.3 2.1.5A8.1 8.1 0 0 1 9.6 4z"/>',
  plus:'<path d="M5 12h14M12 5v14"/>',
  chart:'<path d="M3 3v18h18M7 15l4-5 4 3 6-8"/>',
  text:'<path d="M4 5h16M4 10h12M4 15h16M4 20h9"/>',
  goal:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  timer:'<circle cx="12" cy="14" r="8"/><path d="M12 10v4l2 1.5M10 2h4m-2 0v3m6 3 2-2"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  play:'<path d="M7 4.5v15l12-7.5Z" fill="currentColor"/>',
  pause:'<path d="M8.5 5v14m7-14v14" stroke-width="3.5"/>',
  book:'<path d="M12 6c-3-2-6-2-10-1v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1Zm0 0v14"/>',
  expand:'<path d="M8 4H4v4M4 4l6 6m6-6h4v4m0-4-6 6m6 6v4h-4m4 0-6-6M8 20H4v-4m0 4 6-6"/>',
  shrink:'<path d="M4 10h6V4m0 6L4 4m16 6h-6V4m0 6 6-6m0 10h-6v6m0-6 6 6M4 14h6v6m0-6-6 6"/>',
  table:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M10 10v10"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9h.01"/>',
  save:'<path d="M20 8v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h10l5 5ZM7 21v-8h9v8M7 3v5h7V3"/>',
  check:'<path d="m5 12 5 5L20 7"/>',
  cloud:'<path d="M6 18a4.5 4.5 0 0 1-.4-9 6.6 6.6 0 0 1 12.8.5A4.3 4.3 0 0 1 18 18M8 15l3 3 5-6"/>',
  spark:'<path d="M10 3c.8 6.2 2.8 8.2 9 9-6.2.8-8.2 2.8-9 9-.8-6.2-2.8-8.2-9-9 6.2-.8 8.2-2.8 9-9Zm9-2v6m-3-3h6m-2 12v5m-2.5-2.5h5"/>',
  close:'<path d="M6 6l12 12M6 18 18 6"/>',
  search:'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
  arrow:'<path d="M4 12h16m-6-6 6 6-6 6"/>',
  back:'<path d="M20 12H4m6 6-6-6 6-6"/>',
  copy:'<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 5V4a1 1 0 0 0-1-1H5a2 2 0 0 0-2 2v10a1 1 0 0 0 1 1h1"/>',
  file:'<path d="M5 3h9l5 5v13H5V3Zm9 0v5h5M8 12h8m-8 4h6"/>',
  key:'<circle cx="16" cy="8" r="5"/><path d="m12.5 11.5-9.5 9.5M5 19l2 2M8 16l2 2"/>',
  bulb:'<path d="M9 18c0-4-4-4-4-9a7 7 0 0 1 14 0c0 5-4 5-4 9zm1 3h4"/>',
  list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.1M3 12h.1M3 18h.1"/>',
  bars:'<path d="M5 20V9m7 11V4m7 16v-7" stroke-width="3.5"/>',
};
function icon(name,size=18) {
  return `<svg class="icon" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>`;
}
function esc(value) {
  return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function button(action, glyph, label, cls='icon-btn', size=18) {
  return `<button type="button" class="${cls}" data-action="${action}" title="${esc(label)}" aria-label="${esc(label)}">${icon(glyph,size)}</button>`;
}

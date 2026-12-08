// /draft/jie-mian/: pick pictures for /jie-mian/. Hands sentences get a Commons photo,
// chosen from data/commons-search.py's hits (thumbnails shown straight from Commons);
// screen sentences get a drawn SVG (jie-mian/art/<key>.svg), judged ok / redo / skip.
// Picks POST to /draft/jie-mian/picks (dev server → the inbox, jie-mian-picks.json) and
// are kept in localStorage so a reload resumes.
(() => {
const PAIRS = [
  ['cut-01', 'cut-02'], ['paste-01', 'paste-02'], ['drag-01', 'drag-02'],
  ['unload-01', 'unload-02'], ['save-01', 'save-02'], ['open-01', 'open-02'],
  ['press-01', 'click-01'], ['rest-01', 'pause-01'], ['bright-01', 'bright-02'],
];
const SOLO = ['copy-01', 'delete-01', 'quit-01', 'shut-01', 'load-01', 'download-01',
  'update-01', 'mute-01', 'password-01', 'back-01'];
const STORE = 'jm-picks';
const status = document.getElementById('status');

let picks = {};
try { picks = JSON.parse(localStorage.getItem(STORE) || '{}'); } catch { picks = {}; }
const pick = k => (picks[k] = picks[k] || {});

Promise.all([
  loadGraph(''),
  fetch('/data/.cache/jie-mian/candidates.json').then(r => (r.ok ? r.json() : {})).catch(() => ({})),
]).then(([G, cands]) => {
  const sent = k => {
    const s = G.byId[`s:jm-${k}-cn`];
    return s ? html`<div class="pk-sent">${s.text}<small>${s.en || ''}</small></div>` : html`<div class="pk-sent">${k}</div>`;
  };
  const photos = k => {
    const cs = cands[k] || [];
    if (!cs.length) { return html`<div class="pk-empty">no candidates yet (data/commons-search.py)</div>`; }
    return html`<div class="pk-photos">${cs.map(c => html`<figure class="pk-ph${pick(k).photo === c.title ? ' on' : ''}" data-k="${k}" data-t="${c.title}">
        <img src="${c.thumb}" alt="" loading="lazy">
        <figcaption title="${c.title} · ${c.credit} · ${c.license}">${c.license} · <a href="${c.source}" target="_blank" rel="noopener">src</a> · ${c.credit}</figcaption>
      </figure>`)}</div>
      <button class="pk-btn pk-none${pick(k).photo === 'none' ? ' on' : ''}" data-k="${k}">none fit</button>`;
  };
  // a screen sentence may have photo candidates too (real screenshots, e.g. an uninstaller)
  const svg = k => html`${(cands[k] || []).length ? photos(k) : ''}<div class="pk-svg"><img src="/jie-mian/art/${k}.svg" alt="${k}">
      <div class="pk-btns">${['ok', 'redo', 'skip'].map(v =>
        html`<button class="pk-btn pk-v${pick(k).svg === v ? ' on' : ''}" data-k="${k}" data-v="${v}">${v}</button>`)}</div>
      <input class="pk-note" data-k="${k}" placeholder="note (what to change)" value="${pick(k).note || ''}">
    </div>`;
  document.getElementById('rows').innerHTML = html`
    ${PAIRS.map(([a, b]) => html`<div class="pk-row">
      <div>${sent(a)}${photos(a)}<input class="pk-note" data-k="${a}" placeholder="note (e.g. search for …)" value="${pick(a).note || ''}"></div>
      <div>${sent(b)}${svg(b)}</div></div>`)}
    <h3 style="margin-top:2rem">屏幕上还有 <span class="en">· screen-only lines</span></h3>
    ${SOLO.map(k => html`<div class="pk-row" style="grid-template-columns:minmax(0,2fr) minmax(0,1fr)"><div>${sent(k)}</div><div>${svg(k)}</div></div>`)}`;
  count();
});

function count() {
  const done = Object.values(picks).filter(p => p.photo || p.svg).length;
  status.textContent = `${done} judged`;
}

let timer = null;
function changed() {
  try { localStorage.setItem(STORE, JSON.stringify(picks)); } catch { /* private window */ }
  count();
  clearTimeout(timer);
  timer = setTimeout(save, 800);
}

function save() {
  fetch('/draft/jie-mian/picks', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ saved: new Date().toISOString(), picks }),
  }).then(r => (r.ok ? r.json() : Promise.reject(r.status)))
    .then(j => { status.textContent = `saved → ${j.path}`; })
    .catch(e => { status.textContent = `not saved (${e}); kept in this browser`; });
}

document.addEventListener('click', e => {
  if (e.target.closest('a')) { return; }
  const ph = e.target.closest('.pk-ph');
  if (ph) {
    const p = pick(ph.dataset.k);
    p.photo = p.photo === ph.dataset.t ? null : ph.dataset.t;
    ph.parentElement.querySelectorAll('.pk-ph').forEach(x => x.classList.toggle('on', x.dataset.t === p.photo));
    ph.parentElement.parentElement.querySelector('.pk-none')?.classList.remove('on');
    changed();
    return;
  }
  const none = e.target.closest('.pk-none');
  if (none) {
    const p = pick(none.dataset.k);
    p.photo = p.photo === 'none' ? null : 'none';
    none.classList.toggle('on', p.photo === 'none');
    none.parentElement.querySelectorAll('.pk-ph').forEach(x => x.classList.remove('on'));
    changed();
    return;
  }
  const v = e.target.closest('.pk-v');
  if (v) {
    const p = pick(v.dataset.k);
    p.svg = p.svg === v.dataset.v ? null : v.dataset.v;
    v.parentElement.querySelectorAll('.pk-v').forEach(x => x.classList.toggle('on', x.dataset.v === p.svg));
    changed();
    return;
  }
  if (e.target.id === 'save') { save(); }
});
document.addEventListener('input', e => {
  const n = e.target.closest('.pk-note');
  if (n) { pick(n.dataset.k).note = n.value; changed(); }
});
})();

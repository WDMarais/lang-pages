// /draft/chong/pick.html: pick Commons photos for /chong/. Candidates come from
// data/commons-search.py on data/chong-photos.json (thumbnails straight from Commons);
// per item one ★ lead and any number of ✓ keeps. Picks POST to /draft/chong/picks (dev
// server → the inbox, chong-picks.json) and are kept in localStorage so a reload resumes.
(() => {
// [group, en, [[key, word, en], …]]: key = the referent slug (or ctx-* / tale-*)
const GROUPS = [
  ['群居', 'colony insects', [['hornet', '大黄蜂', 'hornet'], ['bee', '蜂', 'bee; wasp'], ['honeybee', '蜜蜂', 'honeybee'],
    ['worker-bee', '工蜂', 'worker bee'], ['swarm-of-bees', '蜂群', 'swarm'], ['honeycomb', '蜂巢', 'honeycomb'],
    ['honey', '蜂蜜', 'honey'], ['nectar', '花蜜', 'nectar'], ['ant', '蚂蚁', 'ant'], ['queen-ant', '蚁后', 'queen ant'],
    ['worker-ant', '工蚁', 'worker ant'], ['honeydew', '蜜露', 'honeydew']]],
  ['爬的', 'crawling', [['spider', '蜘蛛', 'spider'], ['spider-web', '蛛网', 'spider web'], ['cockroach', '蟑螂', 'cockroach'],
    ['centipede', '蜈蚣', 'centipede'], ['snail', '蜗牛', 'snail'], ['slug', '蛞蝓', 'slug'], ['worm', '蠕虫', 'worm']]],
  ['咬人的', 'small biters', [['flea', '跳蚤', 'flea'], ['mite', '螨', 'mite'], ['louse', '虱子', 'louse'], ['blackfly', '蚋', 'blackfly'],
    ['horsefly', '虻', 'horsefly'], ['bedbug', '臭虫', 'bedbug'], ['leech', '水蛭', 'leech'], ['aphid', '蚜虫', 'aphid'],
    ['mosquito', '蚊子', 'mosquito']]],
  ['飞的', 'flying', [['housefly', '苍蝇', 'housefly'], ['moth', '蛾', 'moth'], ['firefly', '萤火虫', 'firefly'],
    ['mantis', '螳螂', 'mantis'], ['butterfly', '蝴蝶', 'butterfly'], ['dragonfly', '蜻蜓', 'dragonfly']]],
  ['一生', 'life cycle', [['insect-egg', '虫卵', 'insect egg'], ['larva', '幼虫', 'larva'], ['maggot', '蛆虫', 'maggot'],
    ['cocoon', '茧', 'cocoon'], ['metamorphosis', '蜕变', 'metamorphosis'], ['shed-skin', '蜕壳', 'moult']]],
  ['统称', 'group words', [['pest', '害虫', 'pest'], ['parasite', '寄生虫', 'parasite'], ['reptile', '爬虫', 'reptile'],
    ['beetle', '甲虫', 'beetle'], ['longhorn-beetle', '天牛', 'longhorn beetle']]],
  ['身体', 'body close-ups', [['antenna', '触角', 'antennae'], ['compound-eye', '复眼', 'compound eye'], ['mandible', '大颚', 'mandibles'],
    ['wing-case', '鞘翅', 'wing cases'], ['sting', '螫针', 'sting'], ['spinneret', '纺器', 'spinnerets']]],
  ['生活', 'in context', [['ctx-beehive', '蜂箱', 'beehives'], ['ctx-beekeeper', '养蜂人', 'beekeeper'], ['ctx-anthill', '蚁丘', 'anthill'],
    ['ctx-ant-farm', '蚂蚁工坊', 'ant farm'], ['ctx-silkworm', '蚕', 'silkworms'], ['ctx-insect-food', '吃虫', 'insects as food'],
    ['ctx-bee-flower', '采蜜', 'bee at a flower'], ['ctx-cricket', '蟋蟀', 'crickets'], ['ctx-moth-lamp', '飞蛾扑火', 'moths at a lamp']]],
  ['故事', 'tales and paintings', [['tale-butterfly-dream', '庄周梦蝶', 'Zhuangzi\'s butterfly dream'], ['tale-qi-baishi', '齐白石', 'Qi Baishi\'s insects'],
    ['tale-firefly-study', '囊萤夜读', 'reading by firefly light'], ['tale-ant-grasshopper', '蚂蚁和蚱蜢', 'the ant and the grasshopper'],
    ['tale-mantis-cicada', '螳螂捕蝉', 'the mantis stalks the cicada']]],
  ['历史', 'history', [['hist-four-pests', '除四害', 'the Four Pests campaign (1958)'],
    ['hist-patriotic-health', '爱国卫生运动', 'the Patriotic Health campaign'],
    ['hist-swat-fly', '打苍蝇', '"swat the fly" posters (US, public domain)'],
    ['hist-malaria', '防疟疾', 'malaria and mosquito posters (US, public domain)'],
    ['hist-rats', '灭鼠', 'rat-control posters'],
    ['hist-taiwan', '台湾', 'Taiwanese health and campaign posters']]],
];
const STORE = 'chong-picks';
const status = document.getElementById('status');

let picks = {};
try { picks = JSON.parse(localStorage.getItem(STORE) || '{}'); } catch { picks = {}; }
const pick = k => (picks[k] = picks[k] || {});
const state = (k, t) => (pick(k).lead === t ? 'lead' : (pick(k).keep || []).includes(t) ? 'keep' : '');

fetch('/data/.cache/chong/candidates.json').then(r => (r.ok ? r.json() : {})).catch(() => ({})).then(cands => {
  const photos = k => {
    const cs = cands[k] || [];
    if (!cs.length) { return html`<div class="pk-empty">no candidates yet (data/commons-search.py)</div>`; }
    return html`<div class="pk-photos">${cs.map(c => html`<figure class="pk-ph ${state(k, c.title)}" data-k="${k}" data-t="${c.title}">
        <img src="${c.thumb}" alt="" loading="lazy"><button class="pk-star" title="make this the lead">★</button>
        <figcaption title="${c.title} · ${c.credit} · ${c.license}">${c.license} · <a href="${c.source}" target="_blank" rel="noopener">src</a> · ${c.title.replace(/^File:/, '')}</figcaption>
      </figure>`)}</div>`;
  };
  const row = ([k, word, en]) => html`<div class="pk-row" id="k-${k}">
    <div class="pk-head">${word}<small>${en}</small><span class="pk-key">${k}</span></div>
    ${photos(k)}
    <button class="pk-btn pk-none${pick(k).none ? ' on' : ''}" data-k="${k}">none fit</button>
    <input class="pk-note" data-k="${k}" placeholder="note (e.g. search for …)" value="${pick(k).note || ''}">
  </div>`;
  document.getElementById('jump').innerHTML = html`${GROUPS.map(([zh, en]) => html`<a href="#g-${en}">${zh}</a> `)}`;
  document.getElementById('rows').innerHTML = html`${GROUPS.map(([zh, en, items]) => html`<div class="pk-group" id="g-${en}">
    <h3>${zh} <span class="en">· ${en}</span></h3>${items.map(row)}</div>`)}`;
  count();
});

// An item is done once it has a ★ lead or is marked "none fit"; the rest are listed as
// jump links under the bar and dotted in their row heads.
function count() {
  const items = GROUPS.flatMap(g => g[2]);
  const todo = items.filter(([k]) => !(picks[k] && (picks[k].lead || picks[k].none)));
  status.textContent = `${items.length - todo.length} / ${items.length} picked`;
  document.getElementById('todo').innerHTML = todo.length
    ? html`still to pick: ${todo.map(([k, word]) => html`<a href="#k-${k}">${word}</a> `)}`
    : 'all picked';
  items.forEach(([k]) => document.getElementById(`k-${k}`)?.classList.toggle('todo', todo.some(t => t[0] === k)));
}

let timer = null;
function changed() {
  try { localStorage.setItem(STORE, JSON.stringify(picks)); } catch { /* private window */ }
  count();
  clearTimeout(timer);
  timer = setTimeout(save, 800);
}

function save() {
  fetch('/draft/chong/picks', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ saved: new Date().toISOString(), picks }),
  }).then(r => (r.ok ? r.json() : Promise.reject(r.status)))
    .then(j => { status.textContent = `saved → ${j.path}`; })
    .catch(e => { status.textContent = `not saved (${e}); kept in this browser`; });
}

function paint(k) {
  document.querySelectorAll(`#k-${CSS.escape(k)} .pk-ph`).forEach(x => { x.className = `pk-ph ${state(k, x.dataset.t)}`; });
  document.querySelector(`#k-${CSS.escape(k)} .pk-none`).classList.toggle('on', !!pick(k).none);
}

document.addEventListener('click', e => {
  if (e.target.closest('a')) { return; }
  // Two separate controls, as in a photo library: a tap on the photo takes it or drops it
  // (the lead too); the ★ button sets the lead (taking the photo if needed) or, on the
  // lead, clears it. Neither ever changes another photo.
  const star = e.target.closest('.pk-star');
  const ph = e.target.closest('.pk-ph');
  if (ph) {
    const k = ph.dataset.k, t = ph.dataset.t, p = pick(k);
    const s = state(k, t);
    p.keep = (p.keep || []).filter(x => x !== t);
    if (star) {
      if (s === 'lead') {                 // ★ on the lead: still taken, no longer the lead
        p.lead = null;
        p.keep.push(t);
      } else {                            // ★ elsewhere: the old lead stays taken
        if (p.lead) { p.keep.push(p.lead); }
        p.lead = t;
      }
    } else if (s === '') {
      p.keep.push(t);
    } else if (s === 'lead') {
      p.lead = null;                      // dropped (keep already filtered)
    }
    p.none = false;
    paint(k);
    changed();
    return;
  }
  const none = e.target.closest('.pk-none');
  if (none) {
    const p = pick(none.dataset.k);
    p.none = !p.none;
    if (p.none) { p.lead = null; p.keep = []; }
    paint(none.dataset.k);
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

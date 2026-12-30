// /jie-mian/ — 界面, the interface deck. The words a game or app screen is made of,
// each met first as the thing your hands do (剪纸 → 剪切, 卸货 → 卸载, 存钱 → 存档).
// Everything is read from the graph: sentences are data/sentences.json records with
// src "deck:jie-mian", patterns are data/constructions.json, words are data/words.json.
// Three parts:
//   pairs     a hands sentence beside its screen sentence; tap any word for its card
//   patterns  each construction's frame, with the deck's sentences that use it
//   settings  a mock settings window: look mode (tap a label for its card) and find
//             mode (hear a word, tap the control it names)

(() => {
// Another deck page can reuse this script: set window.PAIRS_PAGE before loading it
// ({deck, prefix, pairs, art, hand: [icon, title], scr: [icon, title], solo: heading html}).
// Sections whose element the page lacks (#cx, #screen) are skipped.
const CFG = window.PAIRS_PAGE || {};
const DECK = CFG.deck || 'deck:jie-mian';
const PREFIX = CFG.prefix || 'jm';
// hands sentence → screen sentence (ids without the s: / -cn ends)
const PAIRS = CFG.pairs || [
  ['cut-01', 'cut-02'], ['paste-01', 'paste-02'], ['drag-01', 'drag-02'],
  ['unload-01', 'unload-02'], ['save-01', 'save-02'], ['open-01', 'open-02'],
  ['press-01', 'click-01'], ['rest-01', 'pause-01'], ['bright-01', 'bright-02'],
];
const sid = k => `s:${PREFIX}-${k}-cn`;
const wid = w => `w:${w}@cn`;
// screen sentences with a drawn picture (jie-mian/art/<key>.svg, scripts/jie-mian-art.py)
const ART = new Set(CFG.art || ['cut-02', 'paste-02', 'drag-02', 'unload-02', 'save-02', 'open-02', 'click-01',
  'pause-01', 'bright-02', 'copy-01', 'delete-01', 'quit-01', 'shut-01', 'load-01', 'download-01',
  'update-01', 'mute-01', 'password-01', 'back-01']);
const [HAND_ICO, HAND_T] = CFG.hand || ['✋', '手上'];
const [SCR_ICO, SCR_T] = CFG.scr || ['🖥', '屏幕上'];
const artKey = s => s.id.replace(new RegExp(`^s:${PREFIX}-`), '').replace(/-cn$/, '');
// the picture for a screen sentence (tap = play the sentence), else the plain 🖥 mark
const scrMark = s => (ART.has(artKey(s))
  ? html`<button class="jm-art" aria-label="play"><img src="art/${artKey(s)}.svg" alt=""></button>`
  : html`<span class="jm-ico" title="${SCR_T}">${SCR_ICO}</span>`);

let G = null;

loadGraph('').then(g => {
  G = g;
  pairs();
  if (document.getElementById('cx')) { patterns(); }
  if (document.getElementById('screen')) { screen(); }
}).catch(() => { document.getElementById('pairs').textContent = 'graph unavailable'; });

// ── a node's facts: what the tip and the ruby show ──
function facts(id) {
  const n = G.byId[id];
  if (!n) { return null; }
  if (n.kind === 'word') {
    return { id, text: n.glyph, py: n.reading || '', gloss: n.gloss || '', audio: n.cnAudioKey };
  }
  const f = gdFacts(G, n.glyph);
  const face = (n.script?.simplified?.[0]?.glyph) || n.glyph;
  return { id, text: face, py: f.py, gloss: f.gloss, audio: n.cnAudioKey };
}
const play = (src, label = '▶') => (src ? html`<button class="vplay" data-src="${src}" aria-label="play">${label}</button>` : '');
const wordAudio = f => (f && f.audio ? `/audio/cn/${f.audio}.mp3` : '');

// ── a sentence as tappable tokens; `mark` = ids to highlight ──
function sentHtml(s, mark = new Set()) {
  return raw((s.seg || [{ t: s.text }]).map(t => {
    if (!t.id && !(t.cards || []).some(Boolean)) { return esc(t.t); }
    const one = (text, id, py) => {
      const f = id ? facts(id) : null;
      const reading = py || (f ? f.py : '');
      const cls = `jm-tok${mark.has(id) ? ' hit' : ''}${id && G.byId[id] ? '' : ' plain'}`;
      return `<ruby class="${cls}"${id && G.byId[id] ? ` data-id="${esc(id)}" tabindex="0"` : ''}>${esc(text)}<rt>${esc(reading)}</rt></ruby>`;
    };
    if (!t.miss) { return one(t.t, t.id, t.py); }
    // a word the graph lacks yet: each character on its own card
    return [...t.t].map((ch, i) => one(ch, (t.cards || [])[i])).join('');
  }).join(''));
}
const sentAudio = s => (s.audioKey ? `/audio/sent/${s.audioKey}.mp3` : '');

function sentBlock(s, mark) {
  return html`<div class="jm-sent" data-sid="${s.id}"><div class="jm-txt"><div class="jm-zh">${sentHtml(s, mark)}</div>
    ${s.en ? html`<div class="en jm-en">${s.en}</div>` : ''}</div>${play(sentAudio(s))}</div>`;
}

// ── 1. pairs ──
function pairs() {
  const used = new Set();
  document.getElementById('pairs').innerHTML = html`${PAIRS.map(([a, b]) => {
    const A = G.byId[sid(a)], B = G.byId[sid(b)];
    if (!A || !B) { return ''; }
    used.add(A.id); used.add(B.id);
    return html`<div class="jm-pair">
      <div class="jm-side jm-hand"><span class="jm-ico" title="${HAND_T}">${HAND_ICO}</span>${sentBlock(A)}</div>
      <div class="jm-arrow" aria-hidden="true">→</div>
      <div class="jm-side jm-scr">${scrMark(B)}${sentBlock(B)}</div>
    </div>`;
  })}`;
  const rest = G.nodes.filter(n => n.kind === 'sentence' && n.src === DECK && !used.has(n.id));
  const solo = CFG.solo || '屏幕上还有 <span class="en">· more screen lines</span>';
  document.getElementById('solo').innerHTML = html`<h3 class="jm-h3">${raw(solo)}</h3>
    <div class="jm-solo-grid">${rest.map(s => html`<div class="jm-side jm-scr">${scrMark(s)}${sentBlock(s)}</div>`)}</div>`;
}

// ── 2. patterns ──
function patterns() {
  const partsOf = {};
  Object.entries(G.cxOf).forEach(([part, xs]) => xs.forEach(x => (partsOf[x.id] = partsOf[x.id] || new Set()).add(part)));
  const frame = f => raw(f.split(/(〈[^〉]*〉)/).filter(Boolean).map(p =>
    p.startsWith('〈') ? `<span class="jm-slot">${esc(p.slice(1, -1))}</span>` : `<b class="jm-lit">${esc(p)}</b>`).join(''));
  const xs = G.nodes.filter(n => n.kind === 'construction' && n.lang === 'cn');
  document.getElementById('cx').innerHTML = html`${xs.map(x => {
    const ss = (G.sentOf[x.id] || []).filter(s => s.src === DECK);
    const mark = partsOf[x.id] || new Set();
    return html`<div class="jm-cxcard">
      <div class="jm-frame">${frame(x.frame)}</div>
      ${x.en ? html`<div class="en jm-en">${x.en}</div>` : ''}
      <div class="jm-cxs">${ss.map(s => sentBlock(s, mark))}</div>
    </div>`;
  })}`;
}

// ── 3. the settings screen ──
// Each control names one word; find mode plays a word and waits for a tap on its control.
const CONTROLS = ['设置', '关闭', '语言', '音量', '静音', '亮度', '全屏', '分辨率', '默认', '取消', '确定'];
let mode = 'look', target = null, score = { ok: 0, n: 0 };

function screen() {
  const lab = w => html`<span class="jm-lab" data-w="${w}" tabindex="0">${w}</span>`;
  const row = (w, ctl) => html`<div class="jm-row">${lab(w)}<span class="jm-ctl">${ctl}</span></div>`;
  document.getElementById('screen').innerHTML = html`
    <div class="jm-modes" role="group">
      <button class="jm-mode on" data-mode="look">看 <span class="en">look</span></button>
      <button class="jm-mode" data-mode="find">找 <span class="en">find</span></button>
      <span class="jm-q" hidden></span>
    </div>
    <div class="jm-win" role="group" aria-label="设置">
      <div class="jm-bar">${lab('设置')}<button class="jm-x jm-lab" data-w="关闭" title="关闭">✕</button></div>
      <div class="jm-body">
        ${row('语言', raw('<select disabled><option>中文</option></select>'))}
        ${row('音量', raw('<input type="range" value="70" aria-label="音量">'))}
        ${row('静音', raw('<label class="jm-sw"><input type="checkbox" aria-label="静音"><i></i></label>'))}
        ${row('亮度', raw('<input type="range" value="50" aria-label="亮度">'))}
        ${row('全屏', raw('<label class="jm-sw"><input type="checkbox" checked aria-label="全屏"><i></i></label>'))}
        ${row('分辨率', raw('<select disabled><option>1920 × 1080</option></select>'))}
      </div>
      <div class="jm-foot">
        <button class="jm-btn jm-lab" data-w="默认">默认</button>
        <span class="jm-gap"></span>
        <button class="jm-btn jm-lab" data-w="取消">取消</button>
        <button class="jm-btn jm-ok jm-lab" data-w="确定">确定</button>
      </div>
    </div>`;
  const root = document.getElementById('screen');
  root.querySelector('.jm-modes').addEventListener('click', e => {
    const b = e.target.closest('.jm-mode');
    if (b) { setMode(b.dataset.mode); }
  });
  root.querySelector('.jm-win').addEventListener('click', e => {
    const l = e.target.closest('.jm-lab');
    if (!l) { return; }
    if (mode === 'look') { showTip(l, wid(l.dataset.w)); } else { answer(l); }
  });
}

function setMode(m) {
  mode = m;
  document.querySelectorAll('.jm-mode').forEach(b => b.classList.toggle('on', b.dataset.mode === m));
  hideTip();
  score = { ok: 0, n: 0 };
  if (m === 'find') { ask(); } else { target = null; document.querySelector('.jm-q').hidden = true; }
}

function ask() {
  const pool = CONTROLS.filter(w => w !== target && G.byId[wid(w)]);
  target = pool[Math.floor(Math.random() * pool.length)];
  const q = document.querySelector('.jm-q');
  q.hidden = false;
  q.innerHTML = html`点 ${play(wordAudio(facts(wid(target))), '🔊')}
    <button class="jm-peek">看字 <span class="en">show</span></button><span class="jm-score">${score.ok} / ${score.n}</span>`;
  q.querySelector('.jm-peek').addEventListener('click', e => { e.currentTarget.textContent = target; });
  q.querySelector('.vplay')?.click();
}

function answer(l) {
  const ok = l.dataset.w === target;
  score.n += 1;
  if (ok) { score.ok += 1; }
  l.classList.remove('right', 'wrong');
  void l.offsetWidth;
  l.classList.add(ok ? 'right' : 'wrong');
  if (ok) { hideTip(); setTimeout(ask, 700); } else { showTip(l, wid(l.dataset.w)); }
  const s = document.querySelector('.jm-score');
  if (s) { s.textContent = `${score.ok} / ${score.n}`; }
}

// ── the tip: one word or character's card, next to what was tapped ──
function showTip(el, id) {
  const f = facts(id);
  const tip = document.getElementById('tip');
  if (!f) { hideTip(); return; }
  // two of the deck's lines that use it, so a word met on the screen shows its hands line
  const here = el.closest('.jm-sent')?.dataset.sid;
  const sents = (G.sentOf[id] || []).filter(s => s.src === DECK && s.id !== here).slice(0, 2);
  tip.innerHTML = html`<div class="jm-tip-top"><span class="jm-tip-zh">${f.text}</span>
      <span class="jm-tip-py">${f.py}</span>${play(wordAudio(f))}
      <a class="jm-tip-go" href="/glyph/#${encodeURIComponent(id)}" title="dossier">↗</a></div>
    <div class="en jm-tip-gloss">${f.gloss}</div>
    ${sents.map(s => html`<div class="jm-tip-s">${sentHtml(s, new Set([id]))}</div>`)}`;
  tip.hidden = false;
  const r = el.getBoundingClientRect();
  const w = Math.min(340, window.innerWidth - 32);
  tip.style.width = `${w}px`;
  tip.style.left = `${Math.max(16, Math.min(r.left + window.scrollX, window.scrollX + window.innerWidth - w - 16))}px`;
  tip.style.top = `${r.bottom + window.scrollY + 8}px`;
}
function hideTip() { document.getElementById('tip').hidden = true; }

document.addEventListener('click', e => {
  const t = e.target.closest('.jm-tok[data-id]');
  if (t && !e.target.closest('#tip')) { showTip(t, t.dataset.id); return; }
  const art = e.target.closest('.jm-art');
  if (art) { art.parentElement.querySelector('.jm-sent .vplay')?.click(); return; }
  if (!e.target.closest('#tip, .jm-lab, .vplay, .jm-mode, .jm-peek')) { hideTip(); }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { hideTip(); return; }
  const t = e.target.closest?.('.jm-tok[data-id], .jm-lab');
  if (t && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); t.click(); }
});
})();

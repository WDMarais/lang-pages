// Class-page layout for a public deck page, read from the graph: each scene is a model
// dialogue whose turns are data/sentences.json records (voiced in /audio/sent/), with the
// scene's words as chips that play the word and list its sentences. The dialogue's three
// modes (看着听 / 听了再看 / 只听) are the private class pages' (addons lessons); the
// markup and class names follow theirs so shared/class-page.css styles both.
// Needs base.js (html, esc, raw) and graphdata.js (loadGraph).
//
//   window.CLASS_PAGE = {
//     prefix: 'dm',                                   // sentence ids s:<prefix>-<key>-cn
//     cast: { me: ['我', 'a'], wang: ['小王', 'b'] }, // speaker: [label, colour role]
//     scenes: [{ id: 'standup',                       // mounts into #scene-<id>, #words-<id>
//                who: 'lead lead me …',               // turn n is s:<prefix>-<id>-<nn>-cn
//                words: ['站会', '单元测试', …] }],
//     kin: [['isolate-01', 'isolate-02', 'note'], …], // into #kin: everyday line → work line
//     taboo: [['站会', 'taboo-01'], …],              // into #taboo: a word, and a line that says it without the word
//     ask: [{ q: 'ask-01', a: 'ans-01' },             // into #ask: a question, its answer folded away;
//           { q: 'ask-07', a: 'ans-07', own: true }], // own = about you: the answer is one model, not the answer
//   };

(() => {
const CFG = window.CLASS_PAGE;
const MODES = [
  { id: 'see',    zh: '看着听',   en: 'text on' },
  { id: 'reveal', zh: '听了再看', en: 'tap to reveal' },
  { id: 'ear',    zh: '只听',     en: 'audio only' },
];
const GAP_MS = 700;   // between turns in 全部 playback
const WP_MAX = 4;     // sentences a word chip lists
const sid = k => `s:${CFG.prefix}-${k}-cn`;
const turnKey = (scene, i) => `${scene}-${String(i + 1).padStart(2, '0')}`;
let G = null;

// ── one player for the page: a single clip, or a queue of turns ──
let audio = null, run = 0;
function stopAll() {
  run++;
  if (audio) { audio.pause(); audio = null; }
  document.querySelectorAll('.playing').forEach(b => b.classList.remove('playing'));
  document.querySelectorAll('.turn.now').forEach(t => t.classList.remove('now'));
}
function playOne(src, btn, turn) {
  return new Promise(resolve => {
    if (!src) { resolve(); return; }
    audio = new Audio(src);
    btn?.classList.add('playing'); turn?.classList.add('now');
    const done = () => { btn?.classList.remove('playing'); turn?.classList.remove('now'); resolve(); };
    audio.addEventListener('ended', done);
    audio.addEventListener('error', done);
    audio.play().catch(done);
  });
}
async function playQueue(btn, turns) {
  stopAll();
  const me = run;
  btn.classList.add('playing');
  for (const turn of turns) {
    if (me !== run) { return; }
    const b = turn.querySelector('.vplay');
    await playOne(b.dataset.src, b, turn);
    if (me !== run) { return; }
    await new Promise(r => setTimeout(r, GAP_MS));
  }
  if (me === run) { btn.classList.remove('playing'); }
}
document.addEventListener('click', e => {
  const b = e.target.closest('.vplay[data-src]');
  if (!b) { return; }
  const was = b.classList.contains('playing');
  stopAll();
  if (!was) { playOne(b.dataset.src, b, b.closest('.turn')); }
});

// ── a sentence as ruby tokens (pinyin under the 显示拼音 toggle); `hit` = ids to mark ──
function reading(id) {
  const n = id && G.byId[id];
  if (!n) { return ''; }
  if (n.kind === 'word') { return n.reading || ''; }
  return gdFacts(G, n.glyph).py || '';
}
function sentHtml(s, hit = new Set()) {
  return raw((s.seg || [{ t: s.text }]).map(t => {
    const one = (text, id) => {
      const body = hit.has(id) ? `<mark>${esc(text)}</mark>` : esc(text);
      const py = t.py || reading(id);
      return py ? `<ruby>${body}<rt>${esc(py)}</rt></ruby>` : body;
    };
    if (!t.miss) { return one(t.t, t.id); }
    return [...t.t].map((ch, i) => one(ch, (t.cards || [])[i])).join('');   // a word the graph lacks: per character
  }).join(''));
}
const sentAudio = s => (s && s.audioKey ? `/audio/sent/${s.audioKey}.mp3` : '');
const lineHtml = (s, hit) => html`<button class="vplay" data-src="${sentAudio(s)}" aria-label="play">▶</button>
  <div class="tbody"><div class="tz"><span class="seg">${sentHtml(s, hit)}</span></div>${s.en ? html`<div class="en ten">${s.en}</div>` : ''}</div>`;

// ── a scene's dialogue: mode bar + play-all + turns ──
function mountScene(sc) {
  const el = document.getElementById(`scene-${sc.id}`);
  if (!el) { return; }
  const who = sc.who.split(/\s+/);
  el.classList.add('dlg');
  el.innerHTML = html`<div class="dlg-bar"><div class="modes" role="group" aria-label="mode">${MODES.map((m, i) => html`
      <button class="mode" data-mode="${m.id}"><span class="mode-n">${i + 1}</span>${m.zh}<span class="en"> · ${m.en}</span></button>`)}</div>
      <button class="play-all">▶ 全部 <span class="en">play all</span></button></div>
    <div class="turns">${who.map((w, i) => {
      const s = G.byId[sid(turnKey(sc.id, i))];
      if (!s) { return ''; }
      const [name, role] = CFG.cast[w];
      return html`<div class="turn role-${role}">
          <button class="vplay" data-src="${sentAudio(s)}" aria-label="play">▶</button>
          <div class="spk">${name}</div>
          <div class="tbody"><div class="tz"><span class="seg">${sentHtml(s)}</span></div>${s.en ? html`<div class="en ten">${s.en}</div>` : ''}</div>
        </div>`;
    })}</div>`;
  const setMode = m => {
    MODES.forEach(x => el.classList.toggle(`m-${x.id}`, x.id === m));
    el.querySelectorAll('.mode').forEach(b => b.classList.toggle('on', b.dataset.mode === m));
    el.querySelectorAll('.turn.shown').forEach(t => t.classList.remove('shown'));
  };
  el.querySelectorAll('.mode').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode)));
  el.querySelector('.play-all').addEventListener('click', e => {
    const btn = e.currentTarget;
    if (btn.classList.contains('playing')) { stopAll(); return; }
    playQueue(btn, [...el.querySelectorAll('.turn')]);
  });
  el.addEventListener('click', e => {   // 听了再看: tap a blurred line to see it
    const body = e.target.closest('.tbody');
    if (body && el.classList.contains('m-reveal')) { body.closest('.turn').classList.toggle('shown'); }
  });
  setMode('see');
}

// ── a scene's word chips: tap = hear the word and list its sentences ──
function mountWords(sc) {
  const el = document.getElementById(`words-${sc.id}`);
  if (!el) { return; }
  el.innerHTML = html`<div class="wchips">${sc.words.map(w => {
    const n = G.byId[`w:${w}@cn`];
    return html`<button class="wchip" data-id="${n ? n.id : ''}" data-zh="${w}" data-src="${n && n.cnAudioKey ? `/audio/cn/${n.cnAudioKey}.mp3` : ''}">
      <span class="wz">${w}</span> <span class="wpy">${n ? n.reading : ''}</span><span class="en"> ${n ? n.gloss : ''}</span></button>`;
  })}</div><div class="wpanel" hidden></div>`;
  el.addEventListener('click', e => {
    const chip = e.target.closest('.wchip');
    if (!chip) { return; }
    stopAll();
    playOne(chip.dataset.src, chip);
    el.querySelectorAll('.wchip.open').forEach(c => c.classList.remove('open'));
    chip.classList.add('open');
    const id = chip.dataset.id, panel = el.querySelector('.wpanel');
    const mine = s => s.src === `deck:${CFG.deck || ''}`;
    const sents = (G.sentOf[id] || []).slice().sort((a, b) => mine(b) - mine(a));
    panel.hidden = false;
    panel.innerHTML = html`<div class="wp-head"><span class="wp-zh">${chip.dataset.zh}</span>
        ${id ? html`<a class="wp-link" href="/glyph/#${encodeURIComponent(id)}">查 <span class="en">dossier</span></a>` : ''}</div>
      ${sents.length ? html`<ul class="wp-list">${sents.slice(0, WP_MAX).map(s => html`<li>${lineHtml(s, new Set([id]))}</li>`)}</ul>`
        : html`<p class="wp-none">还没有例句<span class="en"> no example sentence yet</span></p>`}`;
  });
}

// ── same character, same idea: everyday line → work line ──
function mountKin() {
  const el = document.getElementById('kin');
  if (!el || !CFG.kin) { return; }
  el.innerHTML = html`${CFG.kin.map(([a, b, note]) => {
    const A = G.byId[sid(a)], B = G.byId[sid(b)];
    if (!A || !B) { return ''; }
    return html`<div class="kin-row"><div class="turn">${lineHtml(A)}</div><div class="kin-arrow" aria-hidden="true">→</div>
      <div class="turn">${lineHtml(B)}</div><p class="kin-note">${note}</p></div>`;
  })}`;
}

// ── say it without the word: the word up front, one way of saying it behind a tap ──
function mountTaboo() {
  const el = document.getElementById('taboo');
  if (!el || !CFG.taboo) { return; }
  el.innerHTML = html`${CFG.taboo.map(([w, k]) => {
    const s = G.byId[sid(k)], n = G.byId[`w:${w}@cn`];
    if (!s) { return ''; }
    return html`<details class="taboo-card"><summary><span class="taboo-word">${w}</span>${n ? html`<span class="wpy taboo-py">${n.reading}</span>` : ''}
        <span class="taboo-hint">先自己说 · 再打开<span class="en"> say it first, then open</span></span></summary>
      <div class="turn">${lineHtml(s, new Set())}</div></details>`;
  })}`;
}

// ── answer questions about the dialogues, without looking back at them ──
function mountAsk() {
  const el = document.getElementById('ask');
  if (!el || !CFG.ask) { return; }
  el.innerHTML = html`${CFG.ask.map(({ q, a, own }) => {
    const Q = G.byId[sid(q)], A = G.byId[sid(a)];
    if (!Q || !A) { return ''; }
    return html`<li class="ask-item"><div class="turn">${lineHtml(Q)}</div>
      <details><summary>${own ? '参考说法' : '看参考答案'}<span class="en">${own ? ' one way to say it' : ' reference answer'}</span></summary>
        <div class="turn">${lineHtml(A)}</div></details></li>`;
  })}`;
}

loadGraph('').then(g => {
  G = g;
  CFG.scenes.forEach(sc => { mountScene(sc); mountWords(sc); });
  mountKin();
  mountTaboo();
  mountAsk();
  if (window.lessonToc) { lessonToc(); }
}).catch(err => { console.error(err); });
})();

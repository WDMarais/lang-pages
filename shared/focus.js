// Single-language focus-study view (日本語 /jp/, 中文 /cn/), graph-backed.
//
// Master-detail: a tier-grouped rail of glyphs on the left, one large card on the
// right. Language-forward — the hero is glyph + reading, and the meaning is shown as
// an illustrated REFERENT (procedural dot-piles for number referents) rather than an
// English headline. Reads the GENERATED graph (nodes + edges + bindings): the
// vocabulary and the referent illustration are both edge queries, not card fields.
// Reuses diagram() from cards3.js; owns its own (larger) HanziWriter init.
//
// What differs per language lives in FOCUS_LANG: the rail labels, the reading rows.
// The page picks one with <div id="focus-app" data-lang="jp|cn">.

// Hiragana-folded, mark-free comparison key: KANJIDIC's ひと.つ / ふる- / セン against
// a binding's ひとつ / ふる / せん. Only for matching — never rendered.
function kanaFold(r) {
  return r.replace(/[.\-]/g, '').replace(/[\u30a1-\u30f6]/g, c => String.fromCharCode(c.charCodeAt(0) - 0x60));
}

// 音読み / 訓読み from the JP binding's `yomi` — the kanji's KANJIDIC2 readings
// (data/kanjidic.json, CC BY-SA), stamped by build-graph with a parallel jp-bank clip
// per reading (`yomiAudioKeys`). When the binding's own reading is none of them — and
// for strokes/components, which have no yomi — it gets a row of its own, with its clip.
function jpRows(b, n) {
  if (!b) { return []; }
  const y = b.yomi || {}, keys = b.yomiAudioKeys || {}, voiced = b.readings[0] || '';
  const clip = k => (k ? `${JP_BANK}${k}.mp3` : '');
  let placed = false;
  const items = cls => (y[cls] || []).map((r, i) => {
    placed = placed || Boolean(voiced && kanaFold(r) === kanaFold(voiced));
    return { r, src: clip((keys[cls] || [])[i]) };
  });
  const rows = [{ cls: 'on', tag: '音', items: items('on') }, { cls: 'kun', tag: '訓', items: items('kun') }];
  if (!placed && voiced) { rows.push({ cls: '', tag: '仮', items: [{ r: voiced, src: clip(n.jpAudioKey) }] }); }
  return rows;
}

// 拼音 — the binding's reading, then any other reading a CN sense adds (多音字), each
// with its own clip; then the traditional form(s) the glyph is written as in 繁体.
function cnRows(b, n) {
  if (!b) { return []; }
  const py = [{ r: b.readings[0] || '', src: n.cnAudioKey ? `${CN_BANK}${n.cnAudioKey}.mp3` : '' }]
    .filter(x => x.r);
  (n.senses || []).forEach(s => (s.cn ? s.cn.readings : []).forEach((r, i) => {
    if (!py.some(x => x.r === r)) {
      const k = s.cn.audioKeys && s.cn.audioKeys[i];
      py.push({ r, src: k ? `${CN_BANK}${k}.mp3` : '' });
    }
  }));
  const trad = ((n.script && n.script.traditional) || []).map(t => ({ r: t.glyph, src: '' }));
  return [{ cls: 'pin', tag: '拼', items: py }, { cls: 'trad', tag: '繁', items: trad }];
}

const FOCUS_LANG = {
  jp: {
    tiers: [
      { tier: 'char',      label: '漢字',      sub: 'kanji' },
      { tier: 'component', label: '部首・部件', sub: 'radicals & components' },
      { tier: 'stroke',    label: '画',        sub: 'strokes' },
    ],
    refLabel: '意味', vocabLabel: '語彙', audioKey: 'jpAudioKey', bank: () => JP_BANK,
    rows: jpRows,
  },
  cn: {
    tiers: [
      { tier: 'char',      label: '汉字',      sub: 'characters' },
      { tier: 'component', label: '部首・部件', sub: 'radicals & components' },
      { tier: 'stroke',    label: '笔画',      sub: 'strokes' },
    ],
    refLabel: '意思', vocabLabel: '词语', audioKey: 'cnAudioKey', bank: () => CN_BANK,
    rows: cnRows,
  },
};

// Number referents get a concrete quantity illustration (concrete-first): N dots.
// Non-number referents fall back to the gloss until per-referent icons exist.
const FOCUS_NUM = { one: 1, two: 2, three: 3, four: 4, five: 5,
                    six: 6, seven: 7, eight: 8, nine: 9, ten: 10 };

// KANJIDIC marks okurigana after "." (ひと.つ) — render the tail like a word's (七[つ]).
function fcYomi(r) {
  const i = r.indexOf('.');
  return i < 0 ? r : html`${r.slice(0, i)}<span class="fc-oku">${r.slice(i + 1)}</span>`;
}

function fcReadingRow(row) {
  const { cls, tag, items } = row;
  if (!items.length) { return ''; }
  const out = items.map((x, i) => html`${i ? '・' : ''}${fcYomi(x.r)}${x.src ? play(x.src) : ''}`);
  // a dictionary lists every reading (生: 18 kun) — a long row steps down a size
  const klass = ['fc-yomi', cls, items.length > 6 ? 'fc-yomi-long' : ''].filter(Boolean).join(' ');
  return html`<div class="${klass}"><span class="fc-yomi-tag">${tag}</span>${out}</div>`;
}

// Mark the okurigana tail (七[つ], 入[る]); compounds (二人) render plain.
function fcWordSurface(w) {
  const s = w.glyph, oku = w.okurigana;
  if (oku && s.endsWith(oku)) {
    return html`${s.slice(0, s.length - oku.length)}<span class="fc-oku">${oku}</span>`;
  }
  return html`${s}`;
}

function fcVocab(L, words) {
  if (!words.length) { return ''; }
  const bank = L.bank();
  return html`
      <div class="fc-vocab">
        <div class="fc-vocab-tag">${L.vocabLabel}</div>
        ${words.map(w => html`
        <div class="fc-word">
          <span class="fc-word-surface">${fcWordSurface(w)}</span>
          <span class="fc-word-reading">${w.reading}</span>${w[L.audioKey] ? play(`${bank}${w[L.audioKey]}.mp3`) : ''}
          <span class="fc-word-gloss en">${w.gloss}</span>
        </div>`)}
      </div>`;
}

// Referent slot — the meaning, illustrated. Numbers get a dot-pile (the proof);
// everything else shows the gloss and leaves the illustration slot for later.
function fcReferent(L, ref, gloss) {
  if (!ref) { return ''; }
  const n = FOCUS_NUM[ref.id.slice(2)];  // strip "r:"
  // Ten-frame: a fixed 2×5 grid, first n cells filled. The frame is identical on
  // every number card, so the count reads against a stable anchor (七 = 5 + 2,
  // three short of ten). Our number referents cap at ten.
  const dots = n
    ? html`<div class="fc-dots">${Array.from({ length: 10 }, (_, i) =>
        html`<span class="fc-dot${i < n ? '' : ' empty'}"></span>`)}</div>`
    : html`<div class="fc-illus-todo"></div>`;
  return html`
        <div class="fc-referent">
          <div class="fc-ref-label">${L.refLabel}</div>
          ${dots}
          <div class="fc-ref-gloss en">${gloss || ref.label}</div>
        </div>`;
}

// The glyph as this language writes it: the binding's own form when it has one
// (两 → 両 on /jp/, stamped by build-graph), else the node's.
function fcForm(state, n) {
  const f = (state.bind[n.id] || {}).form;
  return f ? { glyph: f.glyph, animated: f.animated } : { glyph: n.glyph, animated: n.media && n.media.animated };
}

// The referent this language's FIRST sense denotes: a polysemous node lists one sense
// block per referent, each carrying the languages that read it (这: CN "this", JP 這
// "crawl"); mono-sense nodes have just the one denotes edge.
function fcRef(state, n) {
  const s = (n.senses || []).find(bl => bl[state.lang]);
  return (s && state.byId[`r:${s.denotes}`]) || state.refOf[n.id];
}

function fcCard(state, id) {
  const L = state.L, n = state.byId[id], b = state.bind[id];
  // a glyph's vocabulary spans both languages' words — keep this page's own
  const words = (state.vocabOf[id] || []).filter(w => w.audience === state.lang);
  return html`
    <article class="fc-card">
      <div class="fc-top">
        <div class="fc-glyph">${diagram(fcForm(state, n))}</div>
        <div class="fc-head">
          <div class="fc-readings">
            ${L.rows(b, n).map(fcReadingRow)}
          </div>
          ${fcReferent(L, fcRef(state, n), b && b.gloss)}
        </div>
      </div>
      ${fcVocab(L, words)}
    </article>`;
}

function fcRail(state) {
  return state.L.tiers.map(g => {
    const items = state.glyphs.filter(n => n.tier === g.tier);
    if (!items.length) { return ''; }
    return html`
      <div class="fc-rail-group">
        <div class="fc-rail-head">${g.label}</div>
        <div class="fc-rail-items">${items.map(n => {
          const b = state.bind[n.id];
          return html`<button class="fc-rail-item" data-id="${n.id}" title="${b ? b.gloss : ''}"><span class="fc-rail-glyph">${fcForm(state, n).glyph}</span></button>`;
        })}</div>
      </div>`;
  }).join('');
}

// Larger, animated glyph for the focus pane (the grid's writers are ≤200). The
// create contract is shared via cards3's hzCreate (loaded first) — this owns only
// the single-writer LIFECYCLE: each select() replaces the focus innerHTML, detaching
// the previous writer's SVG, but its loop keeps scheduling rAF/timeouts on the
// orphaned node. Stop the old one (pauseAnimation clears its pending timeouts)
// before minting the next, or every navigation leaks another live loop.
function fcHanzi(state, char) {
  const el = document.querySelector('.fc-glyph .sc-hw');
  if (!el || typeof HanziWriter === 'undefined') { return; }
  if (state.focusWriter) { state.focusWriter.pauseAnimation(); }
  const w = hzCreate(el, char, 240, { padding: 16 });
  state.focusWriter = w;
  if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) { w.loopCharacterAnimation(); }
}

function fcMount(state) {
  state.rail.innerHTML = fcRail(state);
  const select = id => {
    state.focus.innerHTML = fcCard(state, id);
    state.rail.querySelectorAll('.fc-rail-item').forEach(b =>
      b.classList.toggle('sel', b.dataset.id === id));
    const f = fcForm(state, state.byId[id]);
    if (f.animated) { fcHanzi(state, f.glyph); }
  };
  state.rail.addEventListener('click', e => {
    const btn = e.target.closest('.fc-rail-item');
    if (btn) { select(btn.dataset.id); }
  });
  const first = state.glyphs.find(n => n.tier === 'char') || state.glyphs[0];
  if (first) { select(first.id); }
}

// One graph-read layer: the page consumes graphdata's loadGraph() (core + bindings +
// vocab + referents) rather than re-fetching and re-indexing the graph itself. `bind`
// is the page language's interface over the core — its binding keyed by node id.
const focusApp = document.getElementById('focus-app');
if (focusApp) {
  const lang = focusApp.dataset.lang;
  loadGraph().then(G => {
    const bind = {};
    G.nodes.forEach(n => {
      if (n.kind !== 'glyph') { return; }
      const b = G.bindById[`b:${n.glyph}@${lang}`];
      if (b) { bind[n.id] = b; }
    });
    fcMount({
      L: FOCUS_LANG[lang], lang,
      byId: G.byId, bind, vocabOf: G.vocabOf, refOf: G.refOf, focusWriter: null,
      glyphs: G.nodes.filter(n => n.kind === 'glyph' && !n.frontier),
      rail: focusApp.querySelector('.fc-rail'),
      focus: focusApp.querySelector('.fc-focus'),
    });
  });
}

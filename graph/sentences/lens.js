// /graph/sentences/ — 句图, the sentence lens over the one content graph.
// Three columns: a set of sentences (a lesson's lines, or the /kangxi/ photo sentences),
// the words they use, and the characters those words are written with. Wires are the
// graph's own edges: `uses` (sentence → word, or a character used as a word) and
// `composes` (glyph → word, drawn word → glyph). Tap a node to see only its paths:
// upstream (who uses it) and downstream (what it is made of); its sentences mark it.
// Each word and character links to its /glyph/ dossier (↗).
//
//   /graph/sentences/#l07               a set
//   /graph/sentences/#l07/w:清蒸@cn      a set with a node in focus

const SETS = {
  l07: { zh: '第七课 · 在餐厅', en: 'lesson 7: at the restaurant' },
  'kangxi-cn': { zh: '康熙 · 中', en: 'Kangxi photo sentences, Chinese' },
  'kangxi-jp': { zh: '康熙 · 日', en: 'Kangxi photo sentences, Japanese' },
  'deck:jie-mian': { zh: '界面', en: 'interface words: hands, then the screen' },
};
const setOf = s => (s.src ? s.src.replace(/^lesson:/, '') : `kangxi-${s.lang}`);

let G = null, L = null, setKey = null, focusId = null;

// A card is keyed by one form (魚, traditional); a CN set shows the form its sentences
// are written in (鱼), and a one-character word finds its card through either form.
const face = n => (n.kind === 'glyph' && L?.sents[0]?.lang === 'cn' && n.script?.simplified?.[0]?.glyph) || n.glyph;
let cardOf = null;   // written form → glyph node id
const cardFor = ch => {
  if (!cardOf) {
    cardOf = {};
    G.nodes.forEach(n => { if (n.kind === 'glyph') { (n.script?.simplified || []).forEach(x => (cardOf[x.glyph] = cardOf[x.glyph] || n.id)); } });
    G.nodes.forEach(n => { if (n.kind === 'glyph') { cardOf[n.glyph] = n.id; } });
  }
  return cardOf[ch];
};

loadGraph('../..').then(g => {
  G = g;
  window.addEventListener('hashchange', route);
  route();
}).catch(() => { document.getElementById('lens').textContent = 'graph unavailable'; });

function route() {
  const h = decodeURIComponent(location.hash.replace(/^#/, ''));
  const [k, ...rest] = h.split('/');
  const keys = [...new Set(G.nodes.filter(n => n.kind === 'sentence').map(setOf))];
  const key = keys.includes(k) ? k : keys.includes('l07') ? 'l07' : keys[0];
  if (key !== setKey) { setKey = key; L = build(key); render(); }
  focus(rest.join('/') || null, false);
  pick(keys);
}

function setHash() {
  const h = `#${setKey}${focusId ? `/${focusId}` : ''}`;
  if (decodeURIComponent(location.hash) !== h) { history.replaceState(null, '', h); }
}

// ── the lens's own little graph ──
// Column 2 is what a sentence uses: a word, or a character used as a word (鱼, 来);
// column 3 is what the multi-character words are written with. A character can sit in
// both (鱼 on its own, and in 鱼片), so a node's key is column|id; focus works on the id.
function build(key) {
  const sents = G.nodes.filter(n => n.kind === 'sentence' && setOf(n) === key);
  const glyphsOf = {};        // word → its glyphs, from composes (indexed glyph → words as vocabOf)
  Object.entries(G.vocabOf).forEach(([gid, ws]) => ws.forEach(w => (glyphsOf[w.id] = glyphsOf[w.id] || []).push(gid)));
  const units = [], glyphs = [], edges = [], fwd = {}, back = {};
  const add = (list, k) => { if (!list.includes(k)) { list.push(k); } };
  const edge = (a, b) => {
    if ((fwd[a] || []).includes(b)) { return; }
    edges.push({ a, b });
    (fwd[a] = fwd[a] || []).push(b);
    (back[b] = back[b] || []).push(a);
  };
  sents.forEach(s => (s.seg || []).forEach(t => {
    [t.id, ...(t.cards || [])].filter(id => id && G.byId[id]).forEach(id => { add(units, `u|${id}`); edge(`s|${s.id}`, `u|${id}`); });
  }));
  units.forEach(u => {
    const w = u.slice(2);
    if (G.byId[w].kind !== 'word' || [...G.byId[w].glyph].length < 2) { return; }
    const surf = [...G.byId[w].glyph];
    const at = gid => { const n = G.byId[gid], i = n ? Math.max(surf.indexOf(n.glyph), surf.indexOf(face(n))) : -1; return i < 0 ? 99 : i; };
    (glyphsOf[w] || []).slice().sort((x, y) => at(x) - at(y)).forEach(gid => { add(glyphs, `c|${gid}`); edge(u, `c|${gid}`); });
  });
  return { sents, units, glyphs, edges, fwd, back };
}

// ── rendering ──
function pick(keys) {
  document.getElementById('lens-pick').innerHTML = html`${keys.map(k => html`
    <a class="lens-set${k === setKey ? ' on' : ''}" href="#${k}">${(SETS[k] || { zh: k }).zh}<span class="en"> · ${(SETS[k] || { en: '' }).en}</span></a>`)}`;
}

function nodeHtml(k, cls) {
  const id = k.slice(2), n = G.byId[id];
  const f = n.kind === 'glyph' ? gdFacts(G, n.glyph) : null;
  const read = !f ? (n.reading || '') : L.sents[0]?.lang === 'jp' ? (f.kana || '') : (f.py || '');
  return html`<div class="ln ${cls}${n.kind === 'glyph' ? ' is-glyph' : ''}" data-k="${k}" data-id="${id}" tabindex="0">
    <span class="ln-zh">${face(n)}</span><span class="ln-py">${read}</span>
    <a class="ln-go" href="/glyph/#${encodeURIComponent(id)}" title="dossier" aria-label="dossier">↗</a></div>`;
}

function render() {
  const { sents, units, glyphs } = L;
  document.getElementById('lens').innerHTML = html`
    <div class="lens-bar"><p class="lens-count">${sents.length} 句 · ${units.length} 词 · ${glyphs.length} 字</p>
      <button class="lens-all" hidden>全部 <span class="en">show all</span></button></div>
    <div class="lens-cols">
      <svg class="lens-wires" aria-hidden="true"></svg>
      <div class="lc lc-s"><h3>句子 <span class="en">sentences</span></h3>
        ${sents.map(s => html`<div class="ln ln-s" data-k="s|${s.id}" data-id="${s.id}" tabindex="0">
          <div class="ln-t">${gdSentHtml(s, {})}</div>${s.en ? html`<div class="en ln-en">${s.en}</div>` : ''}</div>`)}</div>
      <div class="lc lc-w"><h3>词 <span class="en">what they use</span></h3>${units.map(k => nodeHtml(k, 'ln-w'))}</div>
      <div class="lc lc-g"><h3>字 <span class="en">written with</span></h3>${glyphs.map(k => nodeHtml(k, 'ln-g'))}</div>
    </div>`;
  const cols = document.querySelector('.lens-cols');
  const toggle = n => focus(n.dataset.id === focusId ? null : n.dataset.id);
  cols.addEventListener('click', e => {
    if (e.target.closest('a')) { return; }
    const n = e.target.closest('.ln');
    if (n) { toggle(n); }
  });
  cols.addEventListener('keydown', e => {
    const n = e.target.closest('.ln');
    if (n && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); toggle(n); }
  });
  // overview: no wires until you point at something; hovering previews that node's paths
  cols.addEventListener('mouseover', e => {
    const n = e.target.closest('.ln');
    if (!focusId && n && n.dataset.id !== L.peekId) { peek(n.dataset.id); }
  });
  cols.addEventListener('mouseleave', () => { if (!focusId && L.peekId) { peek(null); } });
  document.querySelector('.lens-all').addEventListener('click', () => focus(null));
  new ResizeObserver(wires).observe(cols);
  document.fonts?.ready.then(wires);
}

// ── focus: only the node's paths, everything downstream and upstream of it ──
function reach(starts, step) {
  const seen = new Set(), todo = [...starts];
  while (todo.length) { (step[todo.pop()] || []).forEach(x => { if (!seen.has(x)) { seen.add(x); todo.push(x); } }); }
  return seen;
}

// A node's paths: the keys it starts from, everything up- and downstream, the wires
// between them, and the sentence marks. id null (or not in this set) → an empty path.
function paths(id) {
  const cols = document.querySelector('.lens-cols');
  const keysOf = x => [...cols.querySelectorAll('.ln')].filter(el => el.dataset.id === x).map(el => el.dataset.k);
  // a one-character word and its character are one thing here: 鱼 the word (used on its
  // own) and 鱼 the character (in 鱼片 鱼头) light together
  const n0 = id && G.byId[id];
  const twin = !n0 ? null : n0.kind === 'glyph' ? `w:${face(n0)}@${L.sents[0]?.lang}`
    : n0.kind === 'word' && [...n0.glyph].length === 1 ? cardFor(n0.glyph) : null;
  const starts = id ? [...keysOf(id), ...(twin ? keysOf(twin) : [])] : [];
  if (twin && !keysOf(id).length && keysOf(twin).length) { id = twin; }
  if (!starts.length) { return { id: null, starts, lit: new Set(), hits: {}, on: () => false }; }
  const down = reach(starts, L.fwd), up = reach(starts, L.back);
  const lit = new Set([...starts, ...down, ...up]);
  // mark the word/glyph in its sentences; a glyph also marks inside its words
  const n = G.byId[id];
  const ch = n.kind !== 'sentence' && [...face(n)].length === 1 ? face(n) : null;
  const hits = n.kind === 'sentence' ? {} : { [id]: true, ...(twin ? { [twin]: true } : {}),
    ...(ch ? Object.fromEntries([...up].filter(k => k.startsWith('u|')).map(k => [k.slice(2), ch])) : {}) };
  const S = new Set(starts);
  const on = e => ((S.has(e.a) || down.has(e.a)) && down.has(e.b)) || ((S.has(e.b) || up.has(e.b)) && up.has(e.a));
  return { id, starts, lit, hits, on };
}

// paint a path onto the page: `cls` is the column state (focused | peeking), `p.id` null clears it
function paint(p, cls) {
  const cols = document.querySelector('.lens-cols');
  cols.classList.remove('focused', 'peeking');
  if (p.id) { cols.classList.add(cls); }
  cols.querySelectorAll('.ln').forEach(el => {
    el.classList.toggle('lit', p.lit.has(el.dataset.k));
    el.classList.toggle('at', p.starts.includes(el.dataset.k));
  });
  L.sents.forEach(s => {
    const t = cols.querySelector(`.ln-s[data-k="${CSS.escape(`s|${s.id}`)}"] .ln-t`);
    if (t) { t.innerHTML = gdSentHtml(s, p.hits); }
  });
  L.on = p.id ? p.on : null;
  wires();
}

function peek(id) {
  const p = paths(id);
  L.peekId = p.id;
  paint(p, 'peeking');
}

function focus(id, push = true) {
  const cols = document.querySelector('.lens-cols');
  if (!cols) { return; }
  const p = paths(id);
  focusId = p.id;
  L.peekId = null;
  document.querySelector('.lens-all').hidden = !focusId;
  paint(p, 'focused');
  if (push) {
    setHash();
    if (focusId && cols.getBoundingClientRect().top < 0) { cols.scrollIntoView({ behavior: 'smooth' }); }
  }
}

// ── wires: a curve from each node's right edge to the next column's left edge ──
function wires() {
  const cols = document.querySelector('.lens-cols'), svg = cols?.querySelector('.lens-wires');
  if (!svg) { return; }
  const box = cols.getBoundingClientRect();
  svg.setAttribute('width', box.width);
  svg.setAttribute('height', box.height);
  svg.setAttribute('viewBox', `0 0 ${box.width} ${box.height}`);
  const at = {};
  cols.querySelectorAll('.ln').forEach(el => { if (el.offsetParent) { at[el.dataset.k] = el.getBoundingClientRect(); } });
  // with nothing focused or hovered, no wires: all of them at once is a hairball
  if (!L.on) { svg.innerHTML = ''; return; }
  const curves = L.edges.filter(L.on).map(e => {
    const a = at[e.a], b = at[e.b];
    if (!a || !b) { return ''; }
    const x1 = a.right - box.left, y1 = a.top + a.height / 2 - box.top;
    const x2 = b.left - box.left, y2 = b.top + b.height / 2 - box.top;
    const dx = Math.max(24, (x2 - x1) / 2);
    return `<path d="M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}" class="w on"/>`;
  });
  svg.innerHTML = curves.join('');
}

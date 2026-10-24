// /scene/ — say what you see. One object (颜色 + 大小 + 形状 in Chinese word order)
// and two objects in a relation (A 在 B 上边 / B 上边有一个 A). Shape data and SVG
// geometry come from shared/scene.js.

// The medium size is the unmarked one: Chinese leaves it unsaid (一个红色的圆).
const SIZE_WORD = { sm: { zh: '小', py: 'xiǎo', en: 'small' }, md: null, lg: { zh: '大', py: 'dà', en: 'big' } };

const COLOR_EN = { red: 'red', orange: 'orange', yellow: 'yellow', green: 'green', blue: 'blue',
  purple: 'purple', pink: 'pink', white: 'white', grey: 'grey', black: 'black' };
const SHAPE_EN = { circle: 'circle', square: 'square', triangle: 'triangle', rect: 'rectangle',
  diamond: 'diamond', star: 'star' };

const RELATIONS = [
  { id: 'up',    zh: '上边', py: 'shàngbian', en: 'above' },
  { id: 'down',  zh: '下边', py: 'xiàbian',   en: 'below' },
  { id: 'left',  zh: '左边', py: 'zuǒbian',   en: 'to the left of' },
  { id: 'right', zh: '右边', py: 'yòubian',   en: 'to the right of' },
  { id: 'in',    zh: '里边', py: 'lǐbian',    en: 'inside' },
];

// Where A and B sit on the 320×240 stage for each relation.
const PLACE = {
  up:    { a: [160, 62],  b: [160, 172] },
  down:  { a: [160, 172], b: [160, 62] },
  left:  { a: [92, 120],  b: [228, 120] },
  right: { a: [228, 120], b: [92, 120] },
  in:    { a: [160, 120], b: [160, 120] },
};

// How many: 两, not 二, before a measure word; 一 is yí before the 4th tone of 个.
const COUNTS = [
  { n: 1, zh: '一', py: 'yí',   en: 'a' },
  { n: 2, zh: '两', py: 'liǎng', en: 'two' },
  { n: 3, zh: '三', py: 'sān',  en: 'three' },
  { n: 4, zh: '四', py: 'sì',   en: 'four' },
  { n: 5, zh: '五', py: 'wǔ',   en: 'five' },
  { n: 6, zh: '六', py: 'liù',  en: 'six' },
];
const LAYOUTS = [
  { id: 'grid', zh: '排成行', py: 'pái chéng háng', en: 'in rows' },
  { id: 'ring', zh: '围成圈', py: 'wéi chéng quān', en: 'in a ring' },
];

const pick = arr => arr[Math.floor(Math.random() * arr.length)];

// ── words ─────────────────────────────────────────
// A phrase is a list of words; each word carries its slot so the page can show
// the word order (数量 → 颜色 → 大小 → 形状).
function colorWord(id) {
  const c = getColor(id);
  return { zh: c.zh + '的', py: c.py + ' de', slot: 'color' };
}
function shapeWord(id) {
  const s = getShape(id);
  return { zh: s.noun, py: s.nounPy, slot: 'shape' };
}
function countWord(n) {
  const c = COUNTS.find(c => c.n === n);
  return { zh: c.zh + '个', py: c.py + ' ge', slot: 'count' };
}
function onePhrase(cfg) {
  const size = SIZE_WORD[cfg.size];
  return [
    countWord(cfg.count),
    colorWord(cfg.color),
    size ? { ...size, slot: 'size' } : null,
    shapeWord(cfg.shape),
  ].filter(Boolean);
}
function oneEn(cfg) {
  const size = SIZE_WORD[cfg.size];
  const c = COUNTS.find(c => c.n === cfg.count);
  return `${c.en} ${size ? size.en + ' ' : ''}${COLOR_EN[cfg.color]} ${SHAPE_EN[cfg.shape]}${cfg.count > 1 ? 's' : ''}`;
}

// 红色的圆在蓝色的正方形上边。 / 蓝色的正方形上边有一个红色的圆。
function posSentences(p) {
  const rel = RELATIONS.find(r => r.id === p.rel);
  const a = [colorWord(p.a.color), shapeWord(p.a.shape)];
  const b = [colorWord(p.b.color), shapeWord(p.b.shape)];
  const relW = { zh: rel.zh, py: rel.py, slot: 'rel' };
  const an = `the ${COLOR_EN[p.a.color]} ${SHAPE_EN[p.a.shape]}`;
  const bn = `the ${COLOR_EN[p.b.color]} ${SHAPE_EN[p.b.shape]}`;
  return [
    { words: [...a, { zh: '在', py: 'zài', slot: 'verb' }, ...b, relW],
      en: `${cap(an)} is ${rel.en} ${bn}.` },
    { words: [...b, relW, { zh: '有', py: 'yǒu', slot: 'verb' }, { zh: '一个', py: 'yí ge', slot: 'count' }, ...a],
      en: `${rel.id === 'in' ? 'Inside' : cap(rel.en)} ${bn} there is a ${COLOR_EN[p.a.color]} ${SHAPE_EN[p.a.shape]}.` },
  ];
}
const cap = s => s[0].toUpperCase() + s.slice(1);

function wordsHtml(words, end) {
  return html`${words.map(w => html`<span class="w w-${w.slot}"><span class="wz">${w.zh}</span><span class="wp">${w.py}</span></span>`)}${end ? html`<span class="w"><span class="wz">${end}</span><span class="wp"></span></span>` : ''}`;
}

// ── drawing ───────────────────────────────────────
// shapeEl draws into a 100×100 box centred on 50,50; move and scale it into place.
function placed(shapeId, colorId, r, [x, y], scale, outline) {
  const c = getColor(colorId);
  const stroke = c.stroke ?? (outline ? '#FFFFFF' : null);
  const sw = c.stroke ? 1.5 : (outline ? 2.5 : 0);
  return `<g transform="translate(${x} ${y}) scale(${scale}) translate(-50 -50)">${shapeEl(shapeId, r, c.hex, stroke, sw / scale)}</g>`;
}

// Half-width and half-height of each shape as multiples of r (see shapeEl).
const EXTENT = { circle: [1, 1], square: [1.3, 1.3], triangle: [1.27, 1.15], rect: [1.75, 0.85],
  diamond: [1, 1.25], star: [0.95, 1] };

// Centres and a shared scale for n shapes on the 160×160 stage. The scale is
// fitted to the biggest size (r 40), so 小/中/大 still differ at every count.
const LG = 40, GAP = 6, EDGE = 6;
function arrange(n, layout, shape) {
  if (n === 1) { return { at: [[80, 80]], scale: 1 }; }
  const [hw, hh] = EXTENT[shape].map(e => e * LG);
  if (layout === 'ring') {
    // vertices of a regular n-gon (two shapes lie side by side); shrink until
    // every pair clears and the ring stays on the stage
    const start = n === 2 ? 0 : -Math.PI / 2;
    for (let s = 1; ; s -= 0.02) {
      const R = 80 - EDGE - Math.max(hw, hh) * s;
      const at = Array.from({ length: n }, (_, i) => {
        const t = start + 2 * Math.PI * i / n;
        return [80 + R * Math.cos(t), 80 + R * Math.sin(t)];
      });
      const clear = at.every((p, i) => at.slice(i + 1).every(q =>
        Math.abs(p[0] - q[0]) >= 2 * hw * s + GAP || Math.abs(p[1] - q[1]) >= 2 * hh * s + GAP));
      if (clear || s <= 0.2) { return { at, scale: s }; }
    }
  }
  // rows of up to three (wide shapes: two), the last row centred
  const cols = hw / hh > 1.5 ? Math.min(n, n <= 3 ? 1 : 2) : n === 4 ? 2 : Math.min(n, 3);
  const rows = Math.ceil(n / cols);
  const room = 160 - 2 * EDGE, px = room / cols, py = room / rows;
  const at = [];
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / cols), inRow = Math.min(cols, n - row * cols);
    const col = i % cols;
    at.push([80 + (col - (inRow - 1) / 2) * px, 80 + (row - (rows - 1) / 2) * py]);
  }
  return { at, scale: Math.min(1, (px - GAP) / (2 * hw), (py - GAP) / (2 * hh)) };
}

function drawOne(svg, cfg) {
  const { at, scale } = arrange(cfg.count, cfg.layout, cfg.shape);
  svg.innerHTML = at.map(p => placed(cfg.shape, cfg.color, getSize(cfg.size).r, p, scale, false)).join('');
}

function drawPos(svg, p) {
  const at = PLACE[p.rel];
  if (p.rel === 'in') {
    // B big, A small; a triangle's open space sits below its bbox centre
    const dy = p.b.shape === 'triangle' ? 16 : 0;
    svg.innerHTML = placed(p.b.shape, p.b.color, 28, at.b, 3.2, false) +
                    placed(p.a.shape, p.a.color, 16, [at.a[0], at.a[1] + dy], 1, true);
    return;
  }
  svg.innerHTML = placed(p.b.shape, p.b.color, 28, at.b, 1, false) +
                  placed(p.a.shape, p.a.color, 28, at.a, 1, false);
}

// ── pickers ───────────────────────────────────────
function shapePicker(el, get, set) {
  el.innerHTML = html`${SHAPES.map(s => html`<button class="pk pk-shape" data-v="${s.id}" title="${s.noun}"><svg viewBox="0 0 24 24">${raw(shapeIcon(s.id))}</svg></button>`)}`;
  bindPicker(el, get, set);
}
function colorPicker(el, get, set) {
  el.innerHTML = html`${COLORS.map(c => html`<button class="pk pk-color" data-v="${c.id}" title="${c.zh}" style="--sw:${c.hex};--sw-line:${c.stroke ?? c.hex}"></button>`)}`;
  bindPicker(el, get, set);
}
function sizePicker(el, get, set) {
  el.innerHTML = html`${SIZES.map(s => html`<button class="pk pk-size" data-v="${s.id}" title="${s.zh}"><span style="--d:${s.btn - 10}px"></span></button>`)}`;
  bindPicker(el, get, set);
}
function wordPicker(items, key) {
  return (el, get, set) => {
    el.innerHTML = html`${items.map(r => html`<button class="pk pk-word" data-v="${r[key]}"><span class="wz">${r.zh}</span><span class="wp">${r.py}</span></button>`)}`;
    bindPicker(el, get, set);
  };
}
const relPicker = wordPicker(RELATIONS, 'id');
const countPicker = wordPicker(COUNTS, 'n');
const layoutPicker = wordPicker(LAYOUTS, 'id');
function bindPicker(el, get, set) {
  el.addEventListener('click', e => {
    const b = e.target.closest('.pk');
    if (b) { set(b.dataset.v); }
  });
  el.sync = () => el.querySelectorAll('.pk').forEach(b => b.classList.toggle('on', b.dataset.v === get()));
}

// ── section 1: one object ─────────────────────────
const one = { count: 1, layout: 'grid', shape: 'triangle', size: 'lg', color: 'red' };
const onePickers = [];

function renderOne() {
  drawOne(document.getElementById('one-svg'), one);
  document.getElementById('one-phrase').innerHTML = wordsHtml(onePhrase(one));
  document.getElementById('one-en').textContent = oneEn(one);
  document.getElementById('one-size-note').hidden = one.size !== 'md';
  document.getElementById('one-liang-note').hidden = one.count !== 2;
  document.getElementById('one-plural-note').hidden = one.count === 1;
  document.getElementById('one-layout-row').classList.toggle('dim', one.count < 3);
  onePickers.forEach(p => p.sync());
}

function initOne() {
  const setter = key => v => { one[key] = v; renderOne(); };
  const g = key => () => one[key];
  const el = id => document.getElementById(id);
  const n = el('one-count'), l = el('one-layout'), s = el('one-shape'), z = el('one-size'), c = el('one-color');
  countPicker(n, () => String(one.count), v => { one.count = Number(v); renderOne(); });
  layoutPicker(l, g('layout'), setter('layout'));
  shapePicker(s, g('shape'), setter('shape'));
  sizePicker(z, g('size'), setter('size'));
  colorPicker(c, g('color'), setter('color'));
  onePickers.push(n, l, s, z, c);
  el('one-rand').addEventListener('click', () => {
    Object.assign(one, { count: pick(COUNTS).n, layout: pick(LAYOUTS).id,
      shape: pick(SHAPES).id, size: pick(SIZES).id, color: pick(COLORS).id });
    renderOne();
  });
  renderOne();
}

// ── section 2: two objects ────────────────────────
const pos = { rel: 'up', a: { shape: 'circle', color: 'red' }, b: { shape: 'square', color: 'blue' } };
const posPickers = [];

function renderPos() {
  drawPos(document.getElementById('pos-svg'), pos);
  document.getElementById('pos-sents').innerHTML = html`${posSentences(pos).map((s, i) => html`
    <div class="sent"><div class="sent-n">${i === 0 ? '在' : '有'}</div>
      <div><div class="phrase">${wordsHtml(s.words, '。')}</div><div class="en sent-en">${s.en}</div></div></div>`)}`;
  posPickers.forEach(p => p.sync());
}

function initPos() {
  const obj = (k, key) => [() => pos[k][key], v => { pos[k][key] = v; renderPos(); }];
  const bind = (id, fn, gs) => { const el = document.getElementById(id); fn(el, ...gs); posPickers.push(el); };
  bind('pos-a-shape', shapePicker, obj('a', 'shape'));
  bind('pos-a-color', colorPicker, obj('a', 'color'));
  bind('pos-b-shape', shapePicker, obj('b', 'shape'));
  bind('pos-b-color', colorPicker, obj('b', 'color'));
  bind('pos-rel', relPicker, [() => pos.rel, v => { pos.rel = v; renderPos(); }]);
  document.getElementById('pos-rand').addEventListener('click', () => {
    const a = { shape: pick(SHAPES).id, color: pick(COLORS).id };
    let b;
    do { b = { shape: pick(SHAPES).id, color: pick(COLORS).id }; } while (b.color === a.color);
    Object.assign(pos, { rel: pick(RELATIONS).id, a, b });
    renderPos();
  });
  renderPos();
}

initOne();
initPos();

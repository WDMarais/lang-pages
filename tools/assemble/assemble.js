// The visual front end to shared/hanzi-data/assemble.py: the same spec
// (<part>[:<i>,<j>…]@<s>,<tx>,<ty>[,<sy>], one per part, in stroke order),
// the same transform (x' = s*x + tx, y' = sy*y + ty in the y-up 1024 em box),
// drawn so the parts can be dragged into place. Read-only: the output is the
// assemble.py command to run, never a written file.

const NS = 'http://www.w3.org/2000/svg';
const NUM = /-?\d+(?:\.\d+)?/g;
const DATA = '/shared/hanzi-data/';

const state = { target: '', items: [], sel: -1, saved: null };
const parts = {};

const $ = id => document.getElementById(id);
const svg = $('svg');

// ── spec ↔ items ──────────────────────────────────────────────

// Accepts a bare spec list or a whole pasted command: everything up to and
// including `assemble.py` is dropped, the next token is the target, flags go.
function parseCommand(text) {
  let toks = text.trim().split(/\s+/).filter(t => t && !t.startsWith('--'));
  const at = toks.findIndex(t => t.endsWith('assemble.py'));
  if (at >= 0) {
    toks = toks.slice(at + 1);
  }
  if (toks.length && !toks[0].includes('@')) {
    state.target = toks.shift();
  }
  return toks.map(parseSpec);
}

function parseSpec(tok) {
  const [part, rest] = tok.split('@');
  const [glyph, sel] = part.split(':');
  const nums = (rest || '').split(',').map(Number);
  if (nums.length < 3 || nums.length > 4 || nums.some(isNaN)) {
    throw new Error(`bad spec ${tok}`);
  }
  return {
    glyph,
    idx: sel ? sel.split(',').map(Number) : null,
    s: nums[0], tx: nums[1], ty: nums[2],
    sy: nums.length === 4 ? nums[3] : null,
  };
}

const r3 = v => String(Math.round(v * 1000) / 1000);
const r0 = v => String(Math.round(v));

function specStr(it) {
  const sel = it.idx ? ':' + it.idx.join(',') : '';
  const sy = it.sy === null ? '' : ',' + r3(it.sy);
  return `${it.glyph}${sel}@${r3(it.s)},${r0(it.tx)},${r0(it.ty)}${sy}`;
}

function command() {
  return `python3 shared/hanzi-data/assemble.py ${state.target} ` +
    state.items.map(specStr).join(' ');
}

// ── the transform (mirrors assemble.py) ───────────────────────

function fmt(v) {
  return String(Math.round(v * 100) / 100);
}

function transformPath(path, it) {
  const sy = it.sy === null ? it.s : it.sy;
  let k = 0;
  return path.replace(NUM, n => {
    const v = Number(n);
    const out = k % 2 === 0 ? v * it.s + it.tx : v * sy + it.ty;
    k += 1;
    return fmt(out);
  });
}

function transformMedian(median, it) {
  const sy = it.sy === null ? it.s : it.sy;
  return median.map(([x, y]) => [Math.round(x * it.s + it.tx), Math.round(y * sy + it.ty)]);
}

function strokeIdx(it) {
  return it.idx || parts[it.glyph].strokes.map((_, i) => i);
}

function assembled() {
  const strokes = [], medians = [], owner = [];
  state.items.forEach((it, n) => {
    const d = parts[it.glyph];
    for (const i of strokeIdx(it)) {
      strokes.push(transformPath(d.strokes[i], it));
      medians.push(transformMedian(d.medians[i], it));
      owner.push(n);
    }
  });
  return { strokes, medians, owner };
}

// Centre of a part's untransformed medians: the fixed point for scaling.
function centre(it) {
  const pts = strokeIdx(it).flatMap(i => parts[it.glyph].medians[i]);
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
}

// ── drawing ───────────────────────────────────────────────────

function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    e.setAttribute(k, v);
  }
  if (parent) {
    parent.appendChild(e);
  }
  return e;
}

function draw() {
  svg.replaceChildren();
  el('rect', { class: 'guide', x: 1, y: 1, width: 1022, height: 1022 }, svg);
  el('path', { class: 'guide', d: 'M512 0V1024M0 512H1024', 'stroke-dasharray': '12 12' }, svg);
  const ref = el('text', {
    class: 'refglyph', x: $('refX').value, y: $('refY').value,
    'font-size': $('refSize').value, opacity: $('refOp').value,
  }, svg);
  ref.textContent = state.target;

  // The em box is y-up with the top at 900 (makemeahanzi's render transform).
  const g = el('g', { transform: 'translate(0,900) scale(1,-1)' }, svg);
  const a = assembled();
  a.strokes.forEach((d, i) => {
    const p = el('path', { d, class: 'st' + (a.owner[i] === state.sel ? ' sel' : '') }, g);
    p.dataset.item = a.owner[i];
  });
  if ($('saved').checked && state.saved) {
    for (const d of state.saved.strokes) {
      el('path', { d, class: 'saved' }, g);
    }
  }
  if ($('nums').checked) {
    a.medians.forEach((m, i) => {
      const t = el('text', { class: 'num', x: m[0][0] - 10, y: 900 - m[0][1] + 12 }, svg);
      t.textContent = i + 1;
    });
  }
  drawTable();
  $('out').value = command();
  const q = new URLSearchParams({ g: state.target, spec: state.items.map(specStr).join(' ') });
  history.replaceState(null, '', '?' + q);
}

function drawTable() {
  const t = $('parts');
  t.innerHTML = '<tr><th>part</th><th>s</th><th>tx</th><th>ty</th><th>sy</th><th></th></tr>';
  state.items.forEach((it, n) => {
    const tr = document.createElement('tr');
    if (n === state.sel) {
      tr.className = 'sel';
    }
    const name = document.createElement('td');
    name.textContent = it.glyph + (it.idx ? ':' + it.idx.join(',') : '');
    name.onclick = () => select(n);
    tr.appendChild(name);
    for (const key of ['s', 'tx', 'ty', 'sy']) {
      const td = document.createElement('td');
      const inp = document.createElement('input');
      inp.type = 'number';
      inp.step = key === 'tx' || key === 'ty' ? '1' : '0.01';
      inp.value = it[key] === null ? '' : (key === 'tx' || key === 'ty' ? r0(it[key]) : r3(it[key]));
      inp.placeholder = key === 'sy' ? '= s' : '';
      inp.onchange = () => {
        it[key] = inp.value === '' && key === 'sy' ? null : Number(inp.value);
        state.sel = n;
        draw();
      };
      td.appendChild(inp);
      tr.appendChild(td);
    }
    const td = document.createElement('td');
    if (strokeIdx(it).length > 1) {
      const b = document.createElement('button');
      b.textContent = 'split';
      b.title = 'one row per stroke, so each moves on its own';
      b.onclick = () => split(n);
      td.appendChild(b);
    }
    tr.appendChild(td);
    t.appendChild(tr);
  });
}

// ── editing ───────────────────────────────────────────────────

function select(n) {
  state.sel = n;
  draw();
  svg.focus();
}

function split(n) {
  const it = state.items[n];
  const rows = strokeIdx(it).map(i => ({ ...it, idx: [i] }));
  state.items.splice(n, 1, ...rows);
  state.sel = n;
  draw();
}

// Scale the selected part about its own centre, so it grows in place.
function scale(it, fx, fy) {
  const [cx, cy] = centre(it);
  const sy = it.sy === null ? it.s : it.sy;
  const px = cx * it.s + it.tx, py = cy * sy + it.ty;
  it.s *= fx;
  const nsy = sy * fy;
  it.sy = it.sy === null && fx === fy ? null : nsy;
  it.tx = px - cx * it.s;
  it.ty = py - cy * nsy;
}

let drag = null;

svg.addEventListener('pointerdown', e => {
  const n = e.target.dataset && e.target.dataset.item;
  if (n === undefined) {
    return;
  }
  state.sel = Number(n);
  const it = state.items[state.sel];
  drag = { x: e.clientX, y: e.clientY, tx: it.tx, ty: it.ty };
  svg.setPointerCapture(e.pointerId);
  svg.focus();
  draw();
});

svg.addEventListener('pointermove', e => {
  if (!drag) {
    return;
  }
  const k = 1024 / svg.getBoundingClientRect().width;
  const it = state.items[state.sel];
  it.tx = drag.tx + (e.clientX - drag.x) * k;
  it.ty = drag.ty - (e.clientY - drag.y) * k;
  draw();
});

svg.addEventListener('pointerup', () => {
  drag = null;
});

svg.addEventListener('wheel', e => {
  const it = state.items[state.sel];
  if (!it) {
    return;
  }
  e.preventDefault();
  // Shift+wheel turns into a horizontal scroll in some browsers.
  const f = (e.deltaY || e.deltaX) < 0 ? 1.01 : 1 / 1.01;
  if (e.shiftKey) {
    scale(it, 1, f);
  } else if (e.altKey) {
    scale(it, f, 1);
  } else {
    scale(it, f, f);
  }
  draw();
}, { passive: false });

svg.addEventListener('keydown', e => {
  const it = state.items[state.sel];
  const step = e.shiftKey ? 10 : 1;
  const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] };
  if (!it || !moves[e.key]) {
    return;
  }
  e.preventDefault();
  it.tx += moves[e.key][0];
  it.ty += moves[e.key][1];
  draw();
});

// ── loading ───────────────────────────────────────────────────

async function fetchJSON(url) {
  const r = await fetch(url);
  return r.ok ? r.json() : null;
}

async function load(text) {
  let items;
  try {
    items = parseCommand(text);
  } catch (err) {
    alert(err.message);
    return;
  }
  for (const it of items) {
    if (!parts[it.glyph]) {
      parts[it.glyph] = await fetchJSON(DATA + encodeURIComponent(it.glyph) + '.json');
      if (!parts[it.glyph]) {
        alert(`no stroke data for ${it.glyph} in ${DATA}`);
        return;
      }
    }
  }
  state.items = items;
  state.sel = -1;
  state.saved = state.target ? await fetchJSON(DATA + encodeURIComponent(state.target) + '.json') : null;
  $('cmd').value = command();
  draw();
}

function play() {
  const a = assembled();
  const box = $('writer');
  box.replaceChildren();
  const w = HanziWriter.create(box, state.target || '?', {
    width: 160, height: 160, padding: 12,
    strokeColor: '#1E2A4A', outlineColor: '#D8D2C4', showOutline: true,
    strokeAnimationSpeed: 1, delayBetweenStrokes: 240,
    charDataLoader: (c, done) => done({ strokes: a.strokes, medians: a.medians }),
  });
  w.animateCharacter();
}

$('load').addEventListener('submit', e => {
  e.preventDefault();
  load($('cmd').value);
});
for (const id of ['refOp', 'refSize', 'refX', 'refY', 'saved', 'nums']) {
  $(id).addEventListener('input', draw);
}
$('play').addEventListener('click', play);
$('copy').addEventListener('click', async () => {
  await navigator.clipboard.writeText($('out').value);
  $('copied').textContent = 'copied';
  setTimeout(() => { $('copied').textContent = ''; }, 1500);
});

const q = new URLSearchParams(location.search);
if (q.get('spec')) {
  load(`${q.get('g') || ''} ${q.get('spec')}`);
}

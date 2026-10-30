// A convex solid you drag to turn, for the few clips whose point is faces a flat
// drawing hides (the d8 die: 8 faces, at most 4 in view). Plain SVG, no library:
// rotate the vertices, drop the faces turned away (back-face culling; on a convex
// solid the faces left never overlap, so no depth sort is needed), shade each by the
// light, and print its number on the face itself.
//
// data/clips.py SOLIDS tags the clip; kangxi/radical.js loads this file on the first
// click and calls kxSolid(el, name), which fills `el` with the live solid.

(() => {
const PAPER = '#F6F1E6';
// The die clip's blues (data/clips.py die()): lit faces toward LIT, the rest toward DIM.
const LIT = [111, 168, 207], DIM = [31, 74, 107];
const CAM = 5;      // camera distance: a little perspective, so it reads as a solid
const SCALE = 34;   // a unit vertex lands this far from the centre (viewBox 0–100)
const LIGHT = norm([-0.45, 0.6, 0.65]);

function norm(p) { const l = Math.hypot(...p); return p.map(x => x / l); }
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const sub = (a, b) => a.map((x, i) => x - b[i]);
const mul = (A, B) => A.map(r => [0, 1, 2].map(j => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
const apply = (R, p) => R.map(r => dot(r, p));
const rotX = t => [[1, 0, 0], [0, Math.cos(t), -Math.sin(t)], [0, Math.sin(t), Math.cos(t)]];
const rotY = t => [[Math.cos(t), 0, Math.sin(t)], [0, 1, 0], [-Math.sin(t), 0, Math.cos(t)]];

// Models: vertices (centred on the origin) and faces (vertex indices, the number on it).
const MODELS = {
  // Octahedron: one face per octant, numbered so opposite faces add up to 9, as on a
  // real d8.
  d8: (() => {
    const v = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
    const num = { '+++': 1, '---': 8, '++-': 2, '--+': 7, '+-+': 3, '-+-': 6, '+--': 4, '-++': 5 };
    const faces = [];
    for (const sx of [1, -1]) {
      for (const sy of [1, -1]) {
        for (const sz of [1, -1]) {
          const key = [sx, sy, sz].map(s => (s > 0 ? '+' : '-')).join('');
          faces.push({ v: [sx > 0 ? 0 : 1, sy > 0 ? 2 : 3, sz > 0 ? 4 : 5], n: num[key] });
        }
      }
    }
    return { v, faces };
  })(),
};

window.kxSolid = (el, name) => {
  const model = MODELS[name];
  if (!model) { return; }
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 100 100');
  svg.setAttribute('class', 'kx-solid');
  svg.setAttribute('tabindex', '0');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', `${model.faces.length} faces: drag or use the arrow keys to turn it`);
  el.append(svg);

  // Screen y points down, the model's y up.
  const project = p => {
    const s = CAM / (CAM - p[2]);
    return [50 + SCALE * s * p[0], 50 - SCALE * s * p[1], s];
  };
  const shade = k => LIT.map((c, i) => Math.round(DIM[i] + (c - DIM[i]) * k));

  let R = mul(rotX(0.45), rotY(0.55));
  function draw() {
    const pts = model.v.map(p => apply(R, p));
    let out = `<rect width="100" height="100" rx="12" fill="${PAPER}"/>`;
    for (const f of model.faces) {
      const vs = f.v.map(i => pts[i]);
      const c = vs.reduce((a, p) => a.map((x, i) => x + p[i] / vs.length), [0, 0, 0]);
      const n = norm(c);  // a regular solid's face normal points along its centre
      if (dot(n, sub([0, 0, CAM], c)) <= 0) { continue; }
      const lit = Math.max(0, dot(n, LIGHT));
      const d = vs.map(project).map(([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`).join(' L');
      out += `<path d="M${d} Z" fill="rgb(${shade(0.25 + 0.75 * lit)})" stroke="#FFFFFF" stroke-width="1.5" stroke-linejoin="round"/>`;
      // The number lies in the face's plane, its top toward the face's first vertex.
      const up = norm(sub(vs[0], c)), right = cross(up, n);
      const [cx, cy, s] = project(c), k = SCALE * s;
      const m = [right[0] * k, -right[1] * k, -up[0] * k, up[1] * k, cx, cy].map(x => x.toFixed(3)).join(' ');
      // 6 is underlined, as on real dice, so it can't be read upside down as 9.
      out += `<g transform="matrix(${m})" fill="#FFFFFF"><text font-size="0.42" font-weight="700" text-anchor="middle"
        dominant-baseline="central" font-family="'Noto Sans', 'Helvetica Neue', Arial, sans-serif">${f.n}</text>${
        f.n === 6 ? '<rect x="-0.11" y="0.19" width="0.22" height="0.045"/>' : ''}</g>`;
    }
    svg.innerHTML = out;
  }
  const turn = (dx, dy) => { R = mul(mul(rotY(dx), rotX(dy)), R); draw(); };

  // A slow idle spin until the first touch (none with reduced motion).
  let spinning = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const spin = () => {
    if (!spinning || !svg.isConnected) { return; }
    turn(0.006, 0.002);
    requestAnimationFrame(spin);
  };
  draw();
  requestAnimationFrame(spin);

  let last = null;
  svg.addEventListener('pointerdown', e => {
    spinning = false;
    last = [e.clientX, e.clientY];
    svg.setPointerCapture(e.pointerId);
  });
  svg.addEventListener('pointermove', e => {
    if (!last) { return; }
    // One full drag across the picture turns it about half a revolution.
    const k = Math.PI / svg.getBoundingClientRect().width;
    turn((e.clientX - last[0]) * k, (e.clientY - last[1]) * k);
    last = [e.clientX, e.clientY];
  });
  const release = () => { last = null; };
  svg.addEventListener('pointerup', release);
  svg.addEventListener('pointercancel', release);
  svg.addEventListener('keydown', e => {
    const step = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, -0.2], ArrowDown: [0, 0.2] }[e.key];
    if (!step) { return; }
    e.preventDefault();
    e.stopPropagation();  // the page's arrow keys go to the next radical
    spinning = false;
    turn(...step);
  });
};
})();

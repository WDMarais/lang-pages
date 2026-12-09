// /draft/chong/: a tappable bug body diagram. Four body plans (ant, bee, beetle, spider)
// drawn as inline SVG; each part is a <g data-part> with its shapes and its label, so a
// tap anywhere on it highlights it and says the word. The words aren't in the graph yet
// (the glyphs come after this spike), so the clips come from scripts/chong-audio.py.
(() => {
const PARTS = {
  头: ['tóu', 'head'], 胸: ['xiōng', 'thorax'], 腹: ['fù', 'abdomen'], 腰: ['yāo', 'waist'],
  触角: ['chùjiǎo', 'antennae'], 复眼: ['fùyǎn', 'compound eyes'], 眼: ['yǎn', 'eyes'],
  大颚: ['dà\'è', 'mandibles'], 足: ['zú', 'legs'], 翅: ['chì', 'wings'], 鞘翅: ['qiàochì', 'wing cases'],
  螫针: ['shìzhēn', 'sting'], 头胸部: ['tóuxiōngbù', 'head-thorax'], 螯肢: ['áozhī', 'fangs'],
  纺器: ['fǎngqì', 'spinnerets'], 丝: ['sī', 'silk'],
};
const CX = 280;

// ── shape helpers (SVG strings) ──
const E = (cx, cy, rx, ry, cls, extra = '') => `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" class="${cls}" ${extra}/>`;
const P = (d, cls, extra = '') => `<path d="${d}" class="${cls}" ${extra}/>`;
const C = (cx, cy, r, cls) => `<circle cx="${cx}" cy="${cy}" r="${r}" class="${cls}"/>`;
// a shape and its mirror across the body's midline
const both = f => f(1) + f(-1);
const mx = (s, dx) => CX + s * dx;
// legs: each [attach dy, knee dx, knee dy, foot dx, foot dy], from a body centre (y), side ±1
const legs = (y, x0, spec) => spec.map(([dy, kx, ky, fx, fy]) => both(s =>
  P(`M${mx(s, x0)} ${y + dy} L${mx(s, kx)} ${y + dy + ky} L${mx(s, fx)} ${y + dy + fy}`, 'line'))).join('');
const INSECT_LEGS = [[-16, 55, -28, 96, -78], [2, 62, -2, 114, 22], [18, 58, 30, 104, 104]];

// each plan: parts (drawn in order) and labels [part, side L|R, label y, anchor x, anchor y]
const PLANS = {
  蚂蚁: {
    en: 'ant',
    fact: ['蚂蚁的腰很细。头、胸、腹，六条腿。', 'An ant\'s waist is very thin. Head, thorax, abdomen, six legs.'],
    parts: {
      足: legs(160, 12, INSECT_LEGS),
      触角: both(s => P(`M${mx(s, 9)} 72 L${mx(s, 24)} 40 L${mx(s, 56)} 26`, 'line')),
      大颚: both(s => P(`M${mx(s, 9)} 72 Q${mx(s, 16)} 50 ${mx(s, 3)} 46`, 'line')),
      头: E(CX, 92, 26, 23, 'body'),
      复眼: both(s => E(mx(s, 19), 86, 6, 9, 'dark')),
      胸: E(CX, 160, 17, 36, 'body'),
      腰: E(CX, 205, 8, 9, 'body') + E(CX, 221, 8, 8, 'body'),
      腹: E(CX, 282, 36, 50, 'body'),
    },
    labels: [['触角', 'L', 40, 250, 36], ['大颚', 'R', 40, 292, 52], ['头', 'L', 100, 256, 98],
      ['复眼', 'R', 100, 300, 88], ['胸', 'R', 165, 296, 160], ['足', 'L', 200, 220, 162],
      ['腰', 'R', 225, 288, 214], ['腹', 'L', 300, 246, 286]],
  },
  蜜蜂: {
    en: 'bee',
    fact: ['蜜蜂有四只翅膀，尾巴上有螫针。', 'A bee has four wings, and a sting at its tail.'],
    parts: {
      翅: both(s => E(mx(s, 74), 128, 64, 22, 'wing', `transform="rotate(${-s * 22} ${mx(s, 74)} 128)"`)
        + E(mx(s, 60), 170, 44, 16, 'wing', `transform="rotate(${s * 12} ${mx(s, 60)} 170)"`)),
      足: legs(152, 18, INSECT_LEGS),
      触角: both(s => P(`M${mx(s, 8)} 70 L${mx(s, 18)} 46 L${mx(s, 34)} 36`, 'line')),
      头: E(CX, 88, 27, 22, 'body'),
      复眼: both(s => E(mx(s, 20), 84, 8, 13, 'dark')),
      胸: E(CX, 152, 32, 32, 'body'),
      腹: `<clipPath id="ch-abd"><ellipse cx="${CX}" cy="250" rx="36" ry="58"/></clipPath>${E(CX, 250, 36, 58, 'body')}`
        + [218, 242, 266].map(y => `<rect x="${CX - 40}" y="${y}" width="80" height="11" class="stripe" clip-path="url(#ch-abd)"/>`).join(''),
      螫针: P(`M${CX - 6} 305 L${CX} 330 L${CX + 6} 305 Z`, 'dark'),
    },
    labels: [['触角', 'L', 40, 254, 50], ['复眼', 'R', 60, 302, 82], ['头', 'L', 100, 258, 96],
      ['翅', 'R', 140, 372, 126], ['胸', 'L', 165, 262, 168], ['足', 'L', 235, 199, 237],
      ['腹', 'R', 250, 312, 252], ['螫针', 'R', 325, 284, 318]],
  },
  甲虫: {
    en: 'beetle',
    fact: ['甲虫的鞘翅很硬，下面藏着会飞的翅。', 'A beetle\'s wing cases are hard; the wings it flies with are folded beneath.'],
    parts: {
      翅: both(s => E(mx(s, 92), 232, 72, 24, 'wing', `transform="rotate(${s * 38} ${mx(s, 92)} 232)"`)),
      足: legs(150, 30, [[-24, 62, -30, 100, -70], [20, 70, 0, 120, 30], [56, 64, 34, 106, 110]]),
      触角: both(s => P(`M${mx(s, 10)} 64 L${mx(s, 30)} 40 L${mx(s, 42)} 22`, 'line') + C(mx(s, 43), 20, 5, 'dark')),
      大颚: both(s => P(`M${mx(s, 8)} 64 Q${mx(s, 18)} 50 ${mx(s, 4)} 44`, 'line')),
      头: E(CX, 78, 22, 18, 'body'),
      复眼: both(s => E(mx(s, 17), 74, 5, 7, 'dark')),
      胸: E(CX, 122, 44, 26, 'body'),
      鞘翅: both(s => P(`M${CX + s * 2} 146 C${mx(s, 44)} 146 ${mx(s, 52)} 200 ${mx(s, 46)} 290 C${mx(s, 38)} 330 ${mx(s, 12)} 344 ${CX + s * 2} 344 Z`,
        'case', `transform="rotate(${-s * 7} ${CX + s * 2} 146)"`)),
    },
    labels: [['触角', 'L', 30, 248, 38], ['大颚', 'R', 40, 290, 50], ['头', 'L', 84, 262, 80],
      ['复眼', 'R', 90, 298, 74], ['胸', 'L', 142, 240, 124], ['足', 'R', 160, 346, 170],
      ['鞘翅', 'R', 250, 318, 240], ['翅', 'L', 285, 176, 270]],
  },
  蜘蛛: {
    en: 'spider',
    fact: ['蜘蛛有八条腿，身体只有两部分，所以不是昆虫。', 'A spider has eight legs and only two body parts, so it isn\'t an insect.'],
    parts: {
      足: legs(140, 30, [[-26, 72, -52, 132, -100], [-9, 84, -16, 146, -34], [9, 84, 16, 146, 54], [26, 70, 56, 122, 140]]),
      丝: P(`M${CX} 336 C${CX + 4} 372 ${CX + 30} 396 ${CX + 22} 436`, 'silk'),
      腹: E(CX, 264, 54, 66, 'body'),
      纺器: E(CX, 332, 7, 8, 'dark'),
      头胸部: E(CX, 140, 42, 46, 'body'),
      螯肢: both(s => P(`M${mx(s, 4)} 98 Q${mx(s, 16)} 80 ${mx(s, 8)} 70 Q${mx(s, 2)} 80 ${mx(s, 4)} 98 Z`, 'dark')),
      眼: [[7, 104, 4], [19, 108, 3.5], [6, 115, 3], [16, 119, 3]].map(([dx, y, r]) => both(s => C(mx(s, dx), y, r, 'dark'))).join(''),
    },
    labels: [['螯肢', 'L', 50, 268, 80], ['眼', 'R', 60, 300, 108], ['头胸部', 'L', 150, 242, 150],
      ['足', 'R', 165, 364, 165], ['腹', 'R', 270, 330, 270], ['纺器', 'L', 335, 274, 334],
      ['丝', 'R', 410, 304, 410]],
  },
};

function label([part, side, y, ax, ay]) {
  const [py, en] = PARTS[part];
  const w = [...part].length * 22 + 10;
  const L = side === 'L';
  const x = L ? 16 : 544, a = L ? 'start' : 'end', lx = L ? x + w : x - w;
  return `<line x1="${lx}" y1="${y - 7}" x2="${ax}" y2="${ay}" class="lead"/>${C(ax, ay, 2.5, 'dark')}
    <text x="${x}" y="${y}" text-anchor="${a}" class="lab">${part}</text>
    <text x="${x}" y="${y + 16}" text-anchor="${a}" class="lab-py">${py}</text>
    <text x="${x}" y="${y + 30}" text-anchor="${a}" class="lab-en">${en}</text>`;
}

function draw(name) {
  const plan = PLANS[name];
  const labs = Object.fromEntries(plan.labels.map(l => [l[0], l]));
  document.getElementById('bug').innerHTML = Object.entries(plan.parts).map(([part, svg]) =>
    `<g data-part="${part}">${svg}${labs[part] ? label(labs[part]) : ''}</g>`).join('');
  document.getElementById('fact').innerHTML = `${plan.fact[0]}<span class="en">${plan.fact[1]}</span>`;
  document.getElementById('parts').innerHTML = plan.labels.map(([part]) =>
    `<li data-part="${part}">${part}<small>${PARTS[part][0]}</small><span class="en">${PARTS[part][1]}</span></li>`).join('');
  document.querySelectorAll('.ch-plan').forEach(b => b.classList.toggle('on', b.dataset.plan === name));
}

// clips from scripts/chong-audio.py (edge-tts); the browser voice only as a fallback
const clips = fetch('/draft/chong/audio/manifest.json').then(r => r.json()).catch(() => ({}));
let playing = null;
async function say(text) {
  const file = (await clips)[text];
  if (playing) { playing.pause(); }
  if (file) { playing = new Audio(`/draft/chong/audio/${file}`); playing.play(); return; }
  if (!window.speechSynthesis) { return; }
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'zh-CN';
  speechSynthesis.speak(u);
}

document.getElementById('plans').innerHTML = Object.entries(PLANS).map(([name, p]) =>
  `<button class="ch-plan" data-plan="${name}">${name} <span class="en">${p.en}</span></button>`).join('');
draw('蚂蚁');

document.addEventListener('click', e => {
  const b = e.target.closest('#plans .ch-plan');
  if (b) { draw(b.dataset.plan); say(b.dataset.plan); return; }
  const p = e.target.closest('#bug [data-part], #parts [data-part]');
  if (p) {
    const part = p.dataset.part;
    document.querySelectorAll('#bug [data-part], #parts [data-part]').forEach(x => x.classList.toggle('on', x.dataset.part === part));
    say(part);
    return;
  }
  if (e.target.closest('.ch-fact')) { say(e.target.closest('.ch-fact').firstChild.textContent); }
});
})();

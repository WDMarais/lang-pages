// 不满: complaining today, one situation at a time. Each situation is two beats: the
// channel the complaint goes through (an app chat, a hotline, a form), then the talk
// with a friend afterwards. A beat names a referent and one of its clips; the words come
// from the graph (every word whose `denotes` is that referent) and the captions from
// data/referents.json, so adding a word or a clip there shows up here with no edit.

const SITUATIONS = [
  {
    title: { cn: '网购：杯子碎了', jp: '通販：マグが割れていた', en: 'Online order: the mug arrived broken' },
    beats: [
      { ref: 'complain', file: 'complain-clip-shop-chat.svg', kind: { cn: '找客服', jp: 'サポートへ', en: 'to the shop' } },
      { ref: 'vent', file: 'vent-clip-shop.svg', kind: { cn: '跟朋友说', jp: '友だちに', en: 'to a friend' } },
    ],
  },
];

// Planned situations, shown as empty frames so the page says where it is going.
const COMING = [
  { cn: '电话客服：工单号', en: 'the hotline: a ticket number' },
  { cn: '12345：账单不对', en: '12345: a wrong bill' },
  { cn: '饭馆：菜是凉的', en: 'restaurant: a cold dish' },
  { cn: '邻居太吵，找物业', en: 'noisy neighbours: tell the management' },
  { cn: '同事发牢骚', en: 'a colleague grumbling' },
  { cn: '成绩单：埋怨', en: 'the report card: blaming' },
];

const LANGS = [['cn', 'cnAudioKey', '../audio/cn/'], ['jp', 'jpAudioKey', '../audio/jp/']];

function wordChip(w) {
  const [, key, dir] = LANGS.find(([lang]) => lang === w.audience);
  const play = w[key] ? html`<button class="vplay chip-play" data-src="${dir}${w[key]}.mp3" aria-label="play">▶</button>` : '';
  return html`<span class="chip chip-${w.audience}" title="${w.gloss}">${play}<b>${w.glyph}</b><span class="chip-rd">${w.reading}</span></span>`;
}

function beat(b, words, captions) {
  const cap = captions[b.file] || {};
  const ws = words[`r:${b.ref}`] || [];
  return html`<figure class="beat">
    <div class="beat-kind">${b.kind.cn}<span class="en"> · ${b.kind.en}</span></div>
    <img src="../shared/referents/${b.file}" alt="${cap.en || b.ref}">
    <figcaption>
      <div class="cap-cn">${cap.cn || ''}</div>
      <div class="cap-jp" lang="ja">${cap.jp || ''}</div>
      <div class="cap-en en">${cap.en || ''}</div>
      <div class="chips">${['cn', 'jp'].map(l => ws.filter(w => w.audience === l).map(wordChip))}</div>
    </figcaption>
  </figure>`;
}

// ── Dialogues: the chat with 客服, then the same story told to a friend ──────────
// cards.json holds the lines (`chat`, `vent`): who, zh / jp / en, one clip per language,
// and an optional `show` for a line that is more than text (a photo, a menu, a rating).
// A player reveals one line at a time and plays it; 自动 runs the whole thing.
const WHO = {
  me: { cn: '我', jp: '私' }, friend: { cn: '朋友', jp: '友だち' },
  bot: { cn: '智能助手', jp: 'AIアシスタント' }, agent: { cn: '人工客服', jp: 'オペレーター' },
};
const MUG = raw('<svg viewBox="-8 -8 20 16" class="photo-mug" aria-hidden="true">'
  + '<path d="M6 -2.5 Q9.5 -2.5 9.5 0.5 Q9.5 3.5 6 3.5" fill="none" stroke="#B9B2A6" stroke-width="2.6"/>'
  + '<path d="M6 -2.5 Q9.5 -2.5 9.5 0.5 Q9.5 3.5 6 3.5" fill="none" stroke="#fff" stroke-width="1.4"/>'
  + '<rect x="-6" y="-5.5" width="12" height="11" rx="1.5" fill="#fff" stroke="#B9B2A6" stroke-width=".6"/>'
  + '<rect x="-6" y="-1" width="12" height="2.2" fill="#FF7A1A" opacity=".8"/>'
  + '<path d="M1 -5 L-1 -2 L1.5 .5 L-.5 3.5" fill="none" stroke="#24211F" stroke-width=".7"/></svg>');

function clipOf(row, lang) {
  return Object.values(row.examples[0].audio).find(src => src.endsWith(`-${lang}.mp3`));
}

function bubble(row, lang) {
  const ex = row.examples[0], said = lang === 'cn' ? ex.zh : ex.jp;
  const photo = row.show === 'photo' ? html`<div class="photo">${MUG}</div>` : '';
  const stars = row.show === 'rate' ? html`<div class="stars">★★★★★</div>` : '';
  if (row.show === 'system') {
    return html`<div class="line line-system"><span>${said}</span><span class="en"> ${ex.en}</span></div>`;
  }
  return html`<div class="line line-${row.who}">
    <div class="who">${WHO[row.who][lang]}</div>
    <div class="say">${photo}<span lang="${lang === 'cn' ? 'zh-CN' : 'ja'}">${said}</span>${stars}
      <button class="vplay line-play" data-src="${clipOf(row, lang)}" aria-label="play">▶</button>
      <div class="en">${ex.en}</div></div>
  </div>`;
}

function player(host, rows, kind) {
  let lang = 'cn', shown = 0, auto = false, audio = null, timer = null;
  host.innerHTML = html`<div class="dlg-bar">
      <button class="btn-ctrl dlg-next">▶ 下一句</button>
      <button class="btn-ctrl dlg-auto">自动播放</button>
      <button class="btn-ctrl dlg-all">全部显示</button>
      <button class="btn-ctrl dlg-reset">重来</button>
      <button class="btn-ctrl dlg-lang">日本語</button>
    </div>
    <div class="dlg dlg-${kind}">${kind === 'chat' ? html`<div class="dlg-head"></div>` : ''}<div class="dlg-scroll"></div></div>`;
  const $ = s => host.querySelector(s), scroll = $('.dlg-scroll');

  function stop() {
    if (audio) { audio.pause(); audio = null; }
    clearTimeout(timer);
  }
  function render() {
    scroll.innerHTML = html`${rows.slice(0, shown).map(r => bubble(r, lang))}`;
    scroll.scrollTo({ top: scroll.scrollHeight, behavior: 'smooth' });
    $('.dlg-next').disabled = shown >= rows.length;
    $('.dlg-auto').textContent = auto ? '暂停' : '自动播放';
  }
  function next() {
    stop();
    if (shown >= rows.length) { auto = false; render(); return; }
    shown++;
    render();
    audio = new Audio(clipOf(rows[shown - 1], lang));
    audio.addEventListener('ended', () => { if (auto) { timer = setTimeout(next, 600); } });
    audio.play().catch(() => {});
  }
  $('.dlg-next').onclick = () => { auto = false; next(); };
  $('.dlg-auto').onclick = () => {
    auto = !auto;
    if (auto) { if (shown >= rows.length) { shown = 0; } next(); } else { stop(); render(); }
  };
  $('.dlg-all').onclick = () => { stop(); auto = false; shown = rows.length; render(); };
  $('.dlg-reset').onclick = () => { stop(); auto = false; shown = 0; render(); };
  $('.dlg-lang').onclick = () => {
    lang = lang === 'cn' ? 'jp' : 'cn';
    $('.dlg-lang').textContent = lang === 'cn' ? '日本語' : '中文';
    render();
  };
  render();
}

fetch('cards.json').then(r => r.json()).then(d => {
  player(document.getElementById('dlg-chat'), d.chat, 'chat');
  player(document.getElementById('dlg-vent'), d.vent, 'talk');
});

Promise.all([
  fetch('../data/nodes.json').then(r => r.json()),
  fetch('../data/edges.json').then(r => r.json()),
  fetch('../data/referents.json').then(r => r.json()),
]).then(([nd, ed, refs]) => {
  const byId = Object.fromEntries(nd.nodes.map(n => [n.id, n]));
  const words = {};  // r:… → [word nodes denoting it]
  ed.edges.forEach(e => {
    if (e.kind === 'denotes' && e.from.startsWith('w:')) {
      (words[e.to] = words[e.to] || []).push(byId[e.from]);
    }
  });
  const captions = {};  // clip file → {cn, jp, en}
  Object.values(refs).forEach(r => (r.images || []).forEach(im => (captions[im.file] = im.caption)));

  document.getElementById('situations').innerHTML = html`${SITUATIONS.map(s => html`
    <article class="situation">
      <h3>${s.title.cn} <span class="sit-jp" lang="ja">${s.title.jp}</span><span class="en sit-en">${s.title.en}</span></h3>
      <div class="beats">${beat(s.beats[0], words, captions)}<div class="beat-arrow" aria-hidden="true">→</div>${beat(s.beats[1], words, captions)}</div>
    </article>`)}`;
  document.getElementById('coming').innerHTML = html`${COMING.map(c => html`
    <li>${c.cn}<span class="en"> · ${c.en}</span></li>`)}`;
});

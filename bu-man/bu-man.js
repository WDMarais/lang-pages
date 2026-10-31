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

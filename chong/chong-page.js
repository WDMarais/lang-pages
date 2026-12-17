// /chong/ (虫): the bugs page. Photos come from
// data/referents.json once fetched (shared/referents/…), else from the pick export's
// Commons thumbnails (data/.cache/chong/{picks,candidates}.json, dev only). Tap a photo
// card to step through its other pictures. The sections, words and sentences are in
// /chong/sections.json; gen-audio's sent-bank voices them, and each photo's sentence.
(() => {
const get = u => fetch(u).then(r => (r.ok ? r.json() : {})).catch(() => ({}));
Promise.all([get('/data/referents.json'), get('/data/.cache/chong/picks.json'), get('/data/.cache/chong/candidates.json'),
  get('/data/words.json'), get('/chong/sections.json'), get('/audio/sent/manifest.json'), get('/data/sentences.json')])
  .then(([refs, pickFile, cands, words, page, sentBank, sentStore]) => {
  // the sentence bank's clips by the text they say (gen-audio voices sections.json into it)
  const clips = Object.fromEntries(Object.entries(sentBank).map(([file, v]) => [v.text, file]));
  const pair = s => (s ? [s.cn, s.en] : null);
  // each photo's own sentence (data/captions.py → data/sentences.json), shown under its card
  const said = Object.fromEntries((sentStore.sentences || []).map(r => [r.id, r]));
  // [id, zh, en, sentence [zh, en] | null, [[key, word, en, caption?], …], kind]
  // kind: grid (photo cards) · strip (life-cycle arrows) · wide (photo + caption) · story · body · lens
  //       · riddle (the sentence is the riddle; the photo and name open on 看答案)
  const SECTIONS = page.sections.map(s => [s.id, s.zh, s.en, pair(s.sentence),
    s.items.map(it => [it.key, it.word, it.en, ...(it.sentence ? [pair(it.sentence)] : [])]), s.kind]);
  // 虫 + a sound part: [glyph, its reading, sound part, the part's reading, word]
  const LENS = page.lens.map(l => [l.glyph, l.reading, l.part, l.partReading, l.word]);
  // the closing language note: paragraphs [{cn, en}] and where its facts come from
  const note = page.note;
  const picks = pickFile.picks || {};
  const wl = Array.isArray(words) ? words : (words.words || []);
  const reading = Object.fromEntries(wl.filter(w => w.audience !== 'jp').map(w => [w.surface, w.reading]));
  const credits = [];
  // a key's pictures: fetched files first, else the pick's Commons thumbnails (lead first)
  const pics = key => {
    const local = (refs[key] && refs[key].images) || [];
    if (local.length) {
      return local.map(im => ({ src: `/shared/referents/${im.file}`, credit: im.credit, license: im.license, source: im.source, local: true,
        // a drawn clip's line is its caption (data/clips.py CAPTIONS), not a sentence record
        sent: said[(im.sentence || {}).cn] || (im.caption && im.caption.cn ? { text: im.caption.cn, en: im.caption.en } : null) }));
    }
    const p = picks[key] || {};
    const byTitle = Object.fromEntries((cands[key] || []).map(c => [c.title, c]));
    return [p.lead, ...(p.keep || [])].filter(t => t && byTitle[t])
      .map(t => ({ src: byTitle[t].thumb, credit: byTitle[t].credit, license: byTitle[t].license, source: byTitle[t].source }));
  };
  // the photo's own credit, top right; links to its source page
  const credit = p => html`<a class="cg-cr" href="${p.source}" target="_blank" rel="noopener" title="${p.credit} · ${p.license}">ⓘ</a>`;
  const py = w => (reading[w] ? html`<div class="py">${reading[w]}</div>` : '');
  const photo = (key, cls = '') => {
    const ps = pics(key);
    ps.forEach(p => credits.push(p));
    if (!ps.length) { return html`<div class="cg-img cg-none ${cls}">no picture yet</div>`; }
    return html`<div class="cg-img ${cls}" data-key="${key}" data-i="0"><img src="${ps[0].src}" alt="" loading="lazy">
      ${ps.length > 1 ? html`<span class="cg-count">1/${ps.length}</span>` : ''}${ps[0].local ? '' : html`<span class="cg-thumb">thumb</span>`}
      ${credit(ps[0])}</div>`;
  };
  // the shown photo's sentence; tapping through the photos swaps it (empty and hidden when none)
  const psent = r => html`<p class="cg-psent" data-say="${r ? r.text : ''}"${r ? '' : ' hidden'}>${r ? r.text : ''}<span class="en">${r ? r.en : ''}</span></p>`;
  const first = key => (pics(key)[0] || {}).sent;
  const card = ([key, word, en]) => html`<figure class="cg-card">${photo(key)}
    <figcaption><div class="cg-word" data-say="${word}">${word}</div>${py(word)}<div class="en">${en}</div>${psent(first(key))}</figcaption></figure>`;
  const sentence = s => (s ? html`<p class="cg-sent" data-say="${s[0]}">${s[0]}<span class="en">${s[1]}</span></p>` : '');
  const body = (kind, items) => {
    if (kind === 'grid') { return html`<div class="cg-grid">${items.map(card)}</div>`; }
    if (kind === 'strip') {
      const main = items.slice(0, 4), side = items.slice(4);
      return html`<div class="cg-strip">${main.map((it, i) => html`${i ? html`<div class="cg-arrow">→</div>` : ''}${card(it)}`)}</div>
        <div class="cg-grid cg-small">${side.map(card)}</div>`;
    }
    if (kind === 'lens') {
      return html`<div class="cg-lens">${LENS.map(([g, gr, part, r, w]) => html`<div class="cg-tile${gr === r ? ' same' : ''}">
        <div class="cg-glyph" data-say="${g}">${g}</div><div class="cg-eq">虫 + <b data-say="${part}">${part}</b></div>
        <div class="cg-r">${gr} <span class="cg-vs">${gr === r ? '=' : '≈'}</span> ${r}</div><div class="cg-w">${w}</div></div>`)}</div>`;
    }
    if (kind === 'body') {
      // the stage body.js draws into (loaded once the sections are on the page)
      return html`<div class="ch-plans" id="plans"></div>
        <div class="ch-stage"><svg id="bug" viewBox="0 0 560 440" role="img" aria-label="bug body diagram"></svg>
          <div class="ch-side"><div class="ch-fact" id="fact"></div><ul class="ch-parts" id="parts"></ul></div></div>
        <div class="cg-grid cg-small">${items.map(card)}</div>`;
    }
    if (kind === 'riddle') {
      // the riddle (the item's sentence) first; 看答案 opens the photo and the name
      return html`<ol class="cg-riddles">${items.map(([key, word, en, s]) => html`<li class="cg-riddle">
        ${sentence(s)}<details><summary>看答案 <span class="en">· answer</span></summary>
          <figure class="cg-card">${photo(key)}<figcaption><div class="cg-word" data-say="${word}">${word}</div>${py(word)}<div class="en">${en}</div></figcaption></figure>
        </details></li>`)}</ol>`;
    }
    // wide / story: picture beside its sentence
    return html`<div class="cg-${kind}">${items.map(([key, word, en, s]) => html`<figure class="cg-row">${photo(key)}
      <figcaption><div class="cg-word" data-say="${word}">${word}</div>${py(word)}<div class="en">${en}</div>${psent(first(key))}${sentence(s)}</figcaption></figure>`)}</div>`;
  };
  document.getElementById('nav').innerHTML = html`${SECTIONS.map(([id, zh]) => html`<a href="#s-${id}">${zh}</a>`)}${note ? html`<a href="#s-note">${note.zh}</a>` : ''}<a href="/srs/words.html?deck=chong">复习 ↗</a>`;
  document.getElementById('sections').innerHTML = html`${SECTIONS.map(([id, zh, en, s, items, kind], n) => html`
    <section class="${n % 2 ? 'bg-cream' : 'bg-white'}" id="s-${id}"><div class="wrap">
      <div class="sec-label">${zh} <span class="en">· ${en}</span></div>
      ${sentence(s)}${body(kind, items)}
    </div></section>`)}
    ${note ? html`<section class="${SECTIONS.length % 2 ? 'bg-cream' : 'bg-white'}" id="s-note"><div class="wrap">
      <div class="sec-label">${note.zh} <span class="en">· ${note.en}</span></div>
      ${note.paras.map(p => sentence([p.cn, p.en]))}
      <ul class="cg-src">${(note.sources || []).map(s => html`<li>${s}</li>`)}</ul>
    </div></section>` : ''}`;
  const seen = new Set();
  document.getElementById('credits').innerHTML = html`${credits.filter(c => !seen.has(c.source) && seen.add(c.source))
    .map(c => html`<li><a href="${c.source}" target="_blank" rel="noopener">${decodeURIComponent((c.source || '').split('File:')[1] || 'source').replace(/_/g, ' ')}</a> · ${c.credit} · ${c.license}</li>`)}`;

  document.body.append(Object.assign(document.createElement('script'), { src: '/chong/body.js?v=1' }));

  // Meeting a word here feeds the review deck (/srs/words.html?deck=chong, set cn-chong):
  // a `met` event puts a resting leech back in the drill and moves a new word up the queue.
  const met = (word, src) => window.LPEvents && LPEvents.append('met', { set: 'cn-chong', item: `w:${word}`, src });
  const want = decodeURIComponent((location.hash.match(/^#w=(.+)/) || [])[1] || '');
  const target = want && [...document.querySelectorAll('.cg-word')].find(n => n.dataset.say === want);
  if (target) {                                          // from the review page: show the card, count it as met
    const fig = target.closest('figure');
    const det = target.closest('details');
    if (det) { det.open = true; }
    fig.scrollIntoView({ block: 'center' });
    if (document.readyState !== 'complete') {          // photos above it still loading shift it down
      addEventListener('load', () => fig.scrollIntoView({ block: 'center' }), { once: true });
    }
    fig.classList.add('cg-hit');
    met(want, 'link');
  }

  let playing = null;
  document.addEventListener('click', e => {             // tap a word or sentence: hear it
    const say = e.target.closest('[data-say]');
    if (!say) { return; }
    if (say.classList.contains('cg-word')) { met(say.dataset.say, 'tap'); }
    const file = clips[say.dataset.say];
    if (!file) { return; }
    if (playing) { playing.pause(); }
    playing = new Audio(`/audio/sent/${file}`);
    playing.play().catch(() => {});   // a quick second tap pauses this one before it starts
  });
  document.addEventListener('click', e => {             // tap a picture: its next photo
    const box = e.target.closest('.cg-img[data-key]');
    if (!box || e.target.closest('.cg-cr')) { return; }
    const ps = pics(box.dataset.key);
    const i = (Number(box.dataset.i) + 1) % ps.length;
    box.dataset.i = i;
    box.querySelector('img').src = ps[i].src;
    const c = box.querySelector('.cg-count');
    if (c) { c.textContent = `${i + 1}/${ps.length}`; }
    box.querySelector('.cg-cr').outerHTML = credit(ps[i]);
    const line = box.closest('figure') && box.closest('figure').querySelector('.cg-psent');
    if (line) { line.outerHTML = psent(ps[i].sent); }
  });
});
})();

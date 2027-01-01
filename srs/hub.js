// /srs/: one tile per deck, both families (letter decks from atoms/<lang>/deck.json, word
// decks from srs/decks/<name>.json). A tile shows what you know (k / N) and whether a round
// is ready, asking srs/plan.js exactly what the reviewer would. Never a count of what's due
// (board: review-load-not-debt, srs-family-navigation).

(function () {
  const P = window.LPPlan;
  const L = window.LPEvents;
  const LETTERS = ['ru', 'ar'];
  const $ = (id) => document.getElementById(id);

  function el(tag, attrs, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined) {
        continue;
      }
      if (k === 'class') {
        n.className = v;
      } else {
        n.setAttribute(k, v);
      }
    }
    for (const k of kids.flat()) {
      if (k !== null && k !== undefined && k !== false) {
        n.append(k instanceof Node ? k : document.createTextNode(String(k)));
      }
    }
    return n;
  }
  // Chinese, with the English beside it hidden unless English is on.
  const zen = (zh, en) => [zh, el('span', { class: 'en' }, ` ${en}`)];


  const getJSON = (url) => fetch(url).then((r) => (r.ok ? r.json() : null)).catch(() => null);

  function gain(label, items, known) {
    const k = items.filter((it) => known.has(it.id)).length;
    const pct = items.length ? Math.round((100 * k) / items.length) : 0;
    return [
      el('div', { class: 'hub-gain' }, `${label} `, el('b', null, k), ` / ${items.length}`),
      el('div', { class: 'hub-bar', 'aria-hidden': 'true' }, el('i', { style: `width:${pct}%` })),
    ];
  }

  // The round button: ready, or resting until the next face comes due.
  function action(href, r, now, deck) {
    const begun = Object.keys(r.state).length > 0;
    if (r.plan.next) {
      return [el('a', { class: 'hub-go', href }, begun ? zen('▶ 一轮', 'round ready') : zen('▶ 开始', 'start'))];
    }
    const due = P.nextDue(r.plan, r.state, now, deck);
    return [
      el('a', { class: 'hub-go rest', href }, '✓'),
      el('span', { class: 'hub-when' }, due ? zen(`${P.fmtInterval(due - now)}后再来`, 'until the next round') : zen('现在都做完了', 'all done for now')),
    ];
  }

  function tile({ name, lang, kind, gains, href, r, page, now, deck }) {
    return el('section', { class: 'hub-tile' },
      el('h2', { lang }, name),
      el('div', { class: 'hub-kind' }, kind),
      ...gains,
      el('div', { class: 'hub-acts' }, ...action(href, r, now, deck),
        page ? el('a', { class: 'hub-page', href: page.href }, page.label) : null));
  }

  async function render() {
    const now = Date.now();
    const tiles = [];
    const decks = [];
    for (const { name, url } of await P.deckList()) {
      const deck = await getJSON(url);
      if (!deck) {
        continue;
      }
      decks.push(deck);
      const r = P.words(deck, now);
      const of = (k) => deck.items.filter((it) => it.kind === k);
      tiles.push(tile({
        deck, name: deck.title, lang: 'zh-CN', kind: zen('中文 · 词和字', 'words and characters'), now, r,
        gains: [...gain('认识的词', of('word'), r.known), ...gain('认识的字', of('glyph'), r.known)],
        href: `words.html?deck=${name}`,
        page: deck.page ? { href: deck.page, label: `${deck.title} 页 ↗` } : null,
      }));
    }
    // The mixed round: every word deck of a language, reviews only, interleaved. With one
    // deck it would repeat that deck's tile, so it shows from the second deck on.
    for (const lang of [...new Set(decks.map((d) => d.lang))]) {
      const same = decks.filter((d) => d.lang === lang);
      if (same.length < 2) {
        continue;
      }
      const deck = P.mix(same);
      const r = P.words(deck, now);
      tiles.unshift(tile({
        deck, name: deck.title, lang: 'zh-CN', kind: zen('中文 · 所有卡组一起复习', 'every deck, reviews only, mixed'), now, r,
        gains: gain('认识的词', deck.items.filter((it) => it.kind === 'word'), r.known),
        href: 'words.html?deck=mix',
      }));
    }
    for (const lang of LETTERS) {
      const full = await getJSON(`../atoms/${lang}/deck.json`);
      if (!full) {
        continue;
      }
      // The reviewer's default is the plain mode (letter → sound); the tile asks the same.
      const deck = P.plainLetters(full);
      const r = P.letters(deck, now);
      tiles.push(tile({
        deck, name: full.profile.endonym, lang, kind: zen('字母 → 读音', 'letters -> their sound'), now, r,
        gains: gain('认识的字母', deck.items, r.known),
        href: `letters.html?deck=${lang}`,
      }));
    }
    $('tiles').replaceChildren(...(tiles.length ? tiles : [el('p', null, '还没有卡组。')]));
    const t = L.all((e) => e.kind === 'review' && e.t >= window.LPSrs.dayStart(now));
    const min = Math.round(t.reduce((a, e) => a + (e.ms_total || 0), 0) / 60000);
    $('stats').textContent = t.length ? `today: ⏱ ${min} min` : '';
  }

  window.LPChrome.init({ onImport: render });
  render();
})();

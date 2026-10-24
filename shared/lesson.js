/* Shared vocab-lesson renderer for the bespoke lessons (cha-cai, chao-fan,
   xi-zhuang, …). Each lesson supplies a cards.json whose top-level keys are
   card groups; every group `k` is rendered into the element `#cards-<k>`.
   renderSection no-ops on a missing container, so a page need only include
   the sections it wants. */

function renderCard(card) {
  const theme = card.theme ? ` ${card.theme}` : '';

  const examples = card.examples.map(ex => {
    const imgSrc = ex.image || '';
    const audioBtns = Object.entries(ex.audio || {}).map(([label, src]) =>
      `<button class="vplay" data-src="${src}">${label}</button>`
    ).join('\n            ');
    return `
          <div class="vex">
            <img class="vex-img" src="${imgSrc}" alt="">
            <div class="zh">${ex.zh}</div>
            <div class="en">${ex.en}</div>
            <div class="vplay-group">
            ${audioBtns}
            </div>
          </div>`;
  }).join('');

  const noteHtml = card.note ? `
          <details class="vnote${card.noteKind ? ` ${card.noteKind}` : ''}">
            <summary></summary>
            <div class="vn">${card.note}</div>
          </details>` : '';

  return `
      <div class="vcard${theme}">
        <div class="vhead">
          <div class="vh">${card.hanzi}</div>
          <div class="vp">${card.pinyin}</div>
        </div>
        <div class="vmean">
          <div class="vm">${card.meaning}</div>
          <div class="vm-zh">${card.meaning_zh}</div>
        </div>
        <div class="vcontent">
          ${examples}${noteHtml}
        </div>
      </div>`;
}

// A passage stored as `seg`: space-separated "hanzi|pinyin" tokens (bare punctuation
// has no pinyin). Words become ruby (pinyin shows with the toggle, see .seg in
// lesson.css); words in glossOf ({zh, en, vocab?}) get a tap/hover gloss, once per seg.
function renderSeg(seg, glossOf = {}) {
  const seen = new Set();
  return seg.split(' ').map(t => {
    const [hz, py] = t.split('|');
    const word = py ? html`<ruby>${hz}<rt>${py}</rt></ruby>` : hz;
    const g = glossOf[hz];
    if (!g || seen.has(hz)) { return word; }
    seen.add(hz);
    return html`<span class="hl${g.vocab ? '' : ' soft'}" tabindex="0" data-zh="${g.zh}" data-en="${g.en}">${word}</span>`;
  });
}

// The plain text a seg spells, to check it against the sentence it was cut from.
function segText(seg) {
  return seg.split(' ').map(t => t.split('|')[0]).join('');
}

function renderSection(containerId, cards) {
  const el = document.getElementById(containerId);
  if (!el || !cards) { return; }
  el.innerHTML = cards.map(renderCard).join('');
}

fetch('cards.json')
  .then(r => r.json())
  .then(data => {
    Object.entries(data).forEach(([group, cards]) => {
      if (Array.isArray(cards)) { renderSection(`cards-${group}`, cards); }
    });
  });

// Glosses open on tap as well as hover: a focused .hl shows its gloss (lesson.css).
document.querySelectorAll('.hl:not([tabindex])').forEach(el => { el.tabIndex = 0; });

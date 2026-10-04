// The WaniKani column on this private page: JP-side, radical + kanji stacked
// (views below; icons + coding from shared/course.js; cards3.js's registerColumn places it).
registerColumn('wk', 'right', c => wkView(c.wk, c.kanji));

// Wanikani column. meaning → green/solid (transfers); mnemonic → red/dashed + icon.
// WaniKani ships radical and kanji as separate items on one glyph; when a kanji
// has unlocked we collapse both into this column (radical above, kanji below)
// rather than spawning a second near-duplicate card. on'yomi shows in katakana,
// kun'yomi in hiragana — the script itself carries the reading-class cue.
function wkView(wk, kanji) {
  if (!wk && !kanji) {
    return html`
      <div class="sc-view v-wk empty">
        <div class="sc-vlabel">Wanikani</div>
        <div class="sc-empty">—</div>
      </div>`;
  }
  // single radical, no kanji yet → original full-bleed layout (unchanged).
  if (wk && !kanji) {
    const glyph = wk.glyph ? html` <span class="sc-altglyph">${wk.glyph}</span>` : '';
    const meaning = wk.kind === 'meaning';
    const visual = meaning ? html`<div class="sc-check">✓</div>` : mnemonic(wk.icon);
    const flag = meaning
      ? html`<div class="sc-only sc-true">实义 · 通用</div>`
      : html`<div class="sc-only">仅助记</div>`;
    return html`
      <div class="sc-view v-wk ${meaning ? 'wk-meaning' : 'wk-mnemonic'}">
        <div class="sc-vlabel">Wanikani <span class="sc-lvl">Lv.${wk.level}</span></div>
        ${visual}
        <div class="sc-nameline"><span class="sc-name">${wk.name}</span>${glyph}</div>
        ${flag}
      </div>`;
  }
  // radical + kanji → stacked items, each carrying its own meaning/mnemonic cue.
  return html`
      <div class="sc-view v-wk v-wk-stack">
        <div class="sc-vlabel">Wanikani</div>
        ${wk ? wkItem('部首', wk) : ''}
        ${kanji ? kanjiItem(kanji) : ''}
      </div>`;
}

// radical sub-item: keeps the mnemonic line-icon (the shape-only warning cue).
function wkItem(tag, wk) {
  const meaning = wk.kind === 'meaning';
  const icon = meaning ? '' : mnemonic(wk.icon);
  const glyph = wk.glyph ? html` <span class="sc-altglyph">${wk.glyph}</span>` : '';
  const flag = meaning ? html`<span class="sc-only sc-true">实义</span>` : html`<span class="sc-only">仅助记</span>`;
  return html`
        <div class="sc-wk-item ${meaning ? 'wk-meaning' : 'wk-mnemonic'}">
          ${icon}
          <div class="sc-wk-head"><span class="sc-wk-tag">${tag}</span>
            <span class="sc-name">${wk.name}</span>${glyph}
            <span class="sc-lvl">Lv.${wk.level}</span></div>
          ${flag}
        </div>`;
}

// kanji sub-item: real meaning (always maps → green) + on/kun reading.
function kanjiItem(k) {
  const on = k.readings || [];
  const kun = k.kun || [];
  const rd = [...on, ...kun].join('・');
  const reading = rd ? html` <span class="sc-reading">${rd}</span>` : '';
  // Script itself cues the class (katakana on'yomi / hiragana kun'yomi); the
  // label just names which classes are present.
  const labels = [];
  if (on.length) { labels.push(k.on ? '音読み' : '訓読み'); }
  if (kun.length) { labels.push('訓読み'); }
  const yomi = labels.join(' · ');
  return html`
        <div class="sc-wk-item wk-meaning">
          <div class="sc-wk-head"><span class="sc-wk-tag">漢字</span>
            <span class="sc-name">${k.name}</span>${reading}
            <span class="sc-lvl">Lv.${k.level}</span></div>
          <span class="sc-only sc-true">${yomi}</span>
        </div>`;
}

// /srs/words.html?deck=chong: review a graph word deck (srs/decks/<name>.json, built by
// data/build-word-deck.py). ?deck=mix reviews every word deck at once, interleaved and
// with no new words (srs/plan.js mix); a card never says which deck it came from. Same log (shared/events.js) and scheduler (shared/srs-core.js)
// as the letter decks on /srs/; only the faces differ, one clear question each
// (board: split-card-faces):
//   #read   the word → say it (back: the clip, pinyin, a photo, its context sentences)
//   #sense  the word → pick its photo out of four; checked, so a wrong pick allows only ✗
//   #see    a photo → the word (back: hanzi, pinyin, the clip)
//   #parts  a glyph → what it's made of (back: its parts, the ones you know marked)
//   #write  a glyph → write it in a HanziWriter quiz; checked, mistakes cap the rating
//   #hear   a sentence's clip and photo → understand it (back: the text)
//   #name   a description of a word, read and heard → say the word ("say it without the
//           word", backwards; back: the word, its clip and pinyin, the photo). No photo on
//           the front: a photo → word question is #see.
//   #ask    a photo and its question (杯子怎么了?, not 叫什么?) → say the sentence (back:
//           the text, its clip). The photo is the question, so it is the lead.
// A #hear card marked photoBack keeps its photo for the back: on the front it would give
// the answer away (杯子 and a full cup make 满 guessable without hearing it).
// Sentences are context first: shown on the backs of their words' cards, and drilled only
// once every deck word in them is known. A glyph's cards wait until a word holding it was
// first reviewed on an earlier day, so the word is met before its glyphs.
// #see and #sense show the referent's lead photo; elsewhere the photo is picked at random
// from the set on every showing. The photo shown is logged with the review (look.photo).
// English stays behind a "?" button; a click logs a `gloss` event.
// Read it aloud: on a turned card, 🎙 (or r) records your own take of the word or sentence
// (shared/clips.js); stopping plays yours, then the reference. ▶ 我的 replays your latest.
//
// Review load, never debt (board: review-load-not-debt):
// - rounds of ROUND cards; the header shows the round, never a due count; each round ends
//   on what was gained (words known, goals such as the page's riddles) and a choice;
// - the retention target is the learner's (a `setting` event, so replay stays exact);
// - new words wait when tomorrow already holds maxLoad faces (limits: srs/plan.js);
// - a face that keeps failing (leech stumbles) leaves the drill and points back to its card
//   on the topic page; meeting it there (the page logs `met`) brings it back;
// - words met on the page lately are introduced first.

(function () {
  const FSRS = window.FSRS;
  const P = window.LPPlan; // srs/plan.js: what the deck shows next (shared with the hub)
  const ROUND = P.WORDS.round;
  const RETENTIONS = P.WORDS.retentions;
  const S = window.LPSrs;
  const L = window.LPEvents;
  let f = null;
  let round = null; // {done, newItems: Set, knownAtStart: Set}
  const RATINGS = [FSRS.Rating.Again, FSRS.Rating.Hard, FSRS.Rating.Good, FSRS.Rating.Easy];
  const SYMBOLS = ['✗', '～', '✓', '✓✓'];
  const CLS = ['again', 'hard', 'good', 'easy'];
  const PROMPT = { read: '读?', sense: '是哪个?', see: '叫什么?', parts: '由什么组成?', write: '写一写', hear: '🔈 懂吗?', name: '说的是什么?' };
  const $ = (id) => document.getElementById(id);
  const pick = (xs) => xs[Math.floor(Math.random() * xs.length)];
  const shuffle = (xs) => xs.map((x) => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map((p) => p[1]);

  let deck = null;
  // Where an item lives: its own deck in the mix, else this deck. Events are logged under
  // the home deck's set, and page links go to its page.
  const home = (item) => item.home || deck;
  // {face, item, kind, look, card, shownAt, revealedAt, allowed: [rating index] | null}
  let current = null;
  let known = new Set(); // known item ids, as of the last render
  let playing = null;
  // an audio key: a bank clip (cn/…, sent/…) under /audio/, or a served path (a private
  // deck's line: /class/cv/audio/…), played as is
  const audioSrc = (key) => (key.startsWith('/') ? `${key}.mp3` : `../audio/${key}.mp3`);
  let lastRated = null; // the card just rated, for a ✎ note that comes a beat late

  // What a ✎ note is about: the face, under its home deck's set, and what it showed.
  function noteTarget(c) {
    const text = c.item.text.length > 24 ? `${c.item.text.slice(0, 23)}…` : c.item.text;
    return { set: home(c.item).set, face: c.face, label: `${text} · ${PROMPT[c.kind]}` };
  }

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


  function play(key) {
    if (!key) {
      return Promise.resolve(false);
    }
    if (playing) {
      playing.pause();
    }
    playing = new Audio(audioSrc(key));
    return playing.play().then(() => true, () => false);
  }

  function speaker(key) {
    const b = el('button', { type: 'button', class: 'speak', 'aria-label': 'play' }, '🔊');
    b.addEventListener('click', () => play(key));
    return b;
  }

  // 🎙 your own take of audio `key` (the clip the back plays), then yours and the reference
  // back to back; ▶ 我的 plays your latest take, from any device that synced it.
  const C = window.LPClips;
  let recording = null; // {stop, button} while the mic is open
  let opening = false; // the mic is being opened: a second press waits for it, not a second recorder
  function playUrl(u) {
    if (playing) {
      playing.pause();
    }
    playing = new Audio(u);
    return new Promise((resolve) => {
      playing.onended = () => resolve(true);
      playing.onerror = () => resolve(false);
      playing.play().catch(() => resolve(false));
    });
  }
  function playMine(e, msg) {
    return C.url(e).then(playUrl, (err) => {
      msg.textContent = `(${err.message})`;
      return false;
    });
  }
  // ⇄ (or c) opens the pitch chart under the row: the reference in blue, the chosen take in
  // red (shared/pitch.js), with ▶ 原 / ▶ 我 / ▶ 原 → 我 and a playhead. With several takes,
  // a dropdown picks which one ▶ 我的 and the chart use (default: the latest); 🗑 deletes
  // the chosen take. The chart stays open on later cards until closed.
  const PT = window.LPPitch;
  const chosen = new Map(); // audio key -> clip id picked in the dropdown
  let chartOpen = false;
  const contours = new Map(); // 'ref:<key>' or a clip id -> Promise of a contour
  function contour(id, src) {
    if (!contours.has(id)) {
      contours.set(id, Promise.resolve(src()).then(PT.analyse).catch((err) => {
        contours.delete(id);
        throw err;
      }));
    }
    return contours.get(id);
  }
  function recorder(key, text) {
    if (!C || !C.supported || !key) {
      return null;
    }
    const msg = el('small', { class: 'w-rec-msg' });
    const mine = el('button', { type: 'button', class: 'speak w-mine', title: 'my take' }, '▶ 我的');
    const cmp = el('button', { type: 'button', class: 'speak w-cmp', title: 'compare pitch with the reference (c)' }, '⇄');
    const panel = el('div', { class: 'w-cmp-panel' });
    panel.hidden = true;
    const pick = () => {
      const all = C.takes(key);
      return all.find((t) => t.clip === chosen.get(key)) || all[all.length - 1] || null;
    };
    const showMine = () => {
      const all = C.takes(key);
      const e = pick();
      mine.hidden = !e;
      cmp.hidden = !e || !PT || !PT.supported;
      mine.textContent = all.length > 1 ? `▶ 我的 ${all.findIndex((t) => t.clip === e.clip) + 1}/${all.length}` : '▶ 我的';
      mine.onclick = e ? () => playMine(e, msg) : null;
      if (!panel.hidden) {
        chart();
      }
    };

    // The chart.
    const canvas = el('canvas', { class: 'w-cmp-chart' });
    const takeSel = el('select', { class: 'w-take-sel', 'aria-label': 'which take' });
    takeSel.addEventListener('change', () => {
      chosen.set(key, takeSel.value);
      showMine();
    });
    const takeDel = el('button', { type: 'button', class: 'speak w-take-del', title: 'delete this take' }, '🗑');
    takeDel.addEventListener('click', async () => {
      const e = pick();
      const all = C.takes(key);
      const n = all.findIndex((t) => t.clip === (e && e.clip)) + 1;
      if (!e || !confirm(`Delete take ${n} of ${all.length}?`)) {
        return;
      }
      await C.remove(e);
      chosen.delete(key);
      contours.delete(e.clip);
      if (!C.takes(key).length) {
        panel.hidden = true;
        cmp.classList.remove('on');
      }
      showMine();
    });
    const bRef = el('button', { type: 'button', class: 'speak w-cmp-ref', title: 'the reference' }, '▶ 原');
    const bMine = el('button', { type: 'button', class: 'speak w-cmp-mine', title: 'the chosen take' }, '▶ 我');
    const bBoth = el('button', { type: 'button', class: 'speak', title: 'reference, then the chosen take' }, '▶ 原 → 我');
    panel.append(canvas, el('div', { class: 'w-row w-cmp-btns' }, bRef, bMine, bBoth, el('span', { class: 'w-take-pick' }, takeSel, takeDel)));
    const labs = PT ? PT.labels(text, key) : [];
    const view = { ref: null, mine: null, head: null };
    const redraw = () => {
      if (!canvas.clientWidth) {
        return requestAnimationFrame(redraw);
      }
      PT.draw(canvas, view.ref, view.mine, { labels: labs, head: view.head });
    };
    async function chart() {
      const e = pick();
      const all = C.takes(key);
      takeSel.textContent = '';
      all.forEach((t, i) => {
        const when = new Date(t.t);
        const today = when.toDateString() === new Date().toDateString();
        const at = today ? when.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
          : when.toLocaleDateString([], { month: 'short', day: 'numeric' });
        takeSel.append(el('option', { value: t.clip }, `第 ${i + 1} 遍 · ${at} · ${(t.ms / 1000).toFixed(1)} 秒`));
      });
      takeSel.value = e ? e.clip : '';
      takeSel.hidden = all.length < 2;
      try {
        view.ref = await contour(`ref:${key}`, () => audioSrc(key));
        view.mine = e ? await contour(e.clip, () => C.url(e)) : null;
      } catch (err) {
        msg.textContent = `(pitch: ${err.message})`;
      }
      redraw();
    }
    async function playWith(which) {
      let src;
      try {
        src = which === 'ref' ? audioSrc(key) : await C.url(pick());
      } catch (err) {
        msg.textContent = `(${err.message})`;
        return false;
      }
      if (playing) {
        playing.pause();
      }
      const a = new Audio(src);
      playing = a;
      const tick = () => {
        const on = playing === a && !a.paused && !a.ended;
        view.head = on ? { which, t: a.currentTime } : null;
        redraw();
        if (on) {
          requestAnimationFrame(tick);
        }
      };
      return new Promise((resolve) => {
        a.onended = () => resolve(true);
        a.onerror = () => resolve(false);
        a.play().then(() => requestAnimationFrame(tick), () => resolve(false));
      });
    }
    bRef.addEventListener('click', () => playWith('ref'));
    bMine.addEventListener('click', () => playWith('mine'));
    bBoth.addEventListener('click', async () => (await playWith('ref')) && playWith('mine'));
    cmp.addEventListener('click', () => {
      chartOpen = panel.hidden;
      panel.hidden = !chartOpen;
      cmp.classList.toggle('on', chartOpen);
      if (chartOpen) {
        chart();
      }
    });
    const rec = el('button', { type: 'button', class: 'speak w-rec', title: 'record yourself (r)' }, '🎙');
    const finish = async () => {
      const r = recording;
      recording = null;
      rec.classList.remove('on');
      rec.textContent = '🎙';
      clearInterval(r.tick);
      const take = await r.stop();
      if (take.ms < 300 || !take.blob.size) {
        msg.textContent = '（太短了）';
        return;
      }
      chosen.delete(key); // the new take becomes the chosen one
      const e = await C.save({ set: home(current ? current.item : r.item).set, face: r.face, key }, take);
      showMine();
      msg.textContent = '';
      e.uploaded.then((err) => {
        if (err) {
          msg.textContent = `（只存在这台设备上：${err}）`;
        }
      });
      if (await playMine(e, msg)) {
        play(key);
      }
    };
    rec.addEventListener('click', async () => {
      if (recording) {
        return recording.button === rec ? finish() : undefined;
      }
      if (opening) {
        return undefined;
      }
      opening = true;
      rec.textContent = '…';
      try {
        if (playing) {
          playing.pause();
        }
        const t0 = Date.now();
        const r = await C.record(() => recording && recording.button === rec && finish());
        recording = { ...r, button: rec, face: current && current.face, item: current && current.item };
        rec.classList.add('on');
        rec.textContent = '⏹ 0:00';
        recording.tick = setInterval(() => {
          const s = Math.max(0, Math.floor((Date.now() - t0) / 1000));
          rec.textContent = `⏹ 0:${String(s).padStart(2, '0')}`;
        }, 250);
        msg.textContent = '';
      } catch (err) {
        msg.textContent = `(mic: ${err.message || err.name})`;
        rec.textContent = '🎙';
      } finally {
        opening = false;
      }
    });
    rec.dataset.rec = '1';
    showMine();
    if (chartOpen && !cmp.hidden) {
      panel.hidden = false;
      cmp.classList.add('on');
      chart();
    }
    return el('div', { class: 'w-recwrap' }, el('div', { class: 'w-row w-recrow' }, rec, mine, cmp, msg), panel);
  }

  // A photo entry's file: a referent photo, or (with `src`) an IconPark icon, which is
  // the picture for a screen word (暂停, 点赞) and sits on a plain tile.
  const src = (p) => `../${p.src || `shared/referents/${p.file}`}`;
  const picClass = (p, base) => (p.kind === 'icon' ? `${base} icon` : base);

  function photo(p) {
    if (!p) {
      return null;
    }
    return el('figure', null,
      el('img', { class: picClass(p, 'w-photo'), alt: '', src: src(p) }),
      el('figcaption', { class: 'w-credit' },
        el('a', { href: p.source || null, target: '_blank', rel: 'noopener' }, `${p.credit} · ${p.license}`)));
  }

  // English, hidden until asked for; asking is logged.
  function glossButton(item, text) {
    const g = el('span', { class: 'w-gloss', hidden: '' }, text);
    const b = el('button', { type: 'button', class: 'w-q', title: 'English' }, '?');
    b.addEventListener('click', () => {
      g.hidden = false;
      b.hidden = true;
      L.append('gloss', { set: home(item).set, word: item.id });
    });
    return [b, g];
  }

  const fmtInterval = P.fmtInterval;

  const retention = () => P.retention(P.wordScope(deck.lang));

  // Back to where the item lives: a word's card on the topic page, a glyph's dossier. The
  // page logs `met` for words; a glyph link logs it on the click.
  function pageLink(item, label) {
    if (item.kind === 'glyph') {
      const a = el('a', { class: 'w-page', href: `/glyph/#${encodeURIComponent(item.text)}`, target: '_blank', rel: 'noopener' }, label);
      a.addEventListener('click', () => L.append('met', { set: home(item).set, item: item.id, src: 'link' }));
      return a;
    }
    const page = home(item).page;
    if (!page) {
      return null;
    }
    const href = item.kind === 'word' ? `${page}#w=${encodeURIComponent(item.text)}` : page;
    return el('a', { class: 'w-page', href, target: '_blank', rel: 'noopener' }, label);
  }

  // The header: this round's progress and today's minutes. Never a count of what's due.
  function stats() {
    const t = S.todayTotals(L.all(), deck.mixed ? P.wordScope(deck.lang) : deck.set, Date.now());
    const pips = el('span', { class: 'w-pips', 'aria-label': `${round.done} / ${ROUND}` },
      ...Array.from({ length: ROUND }, (_, i) => el('i', { class: i < round.done ? 'on' : null })));
    $('stats').replaceChildren(pips, el('span', { class: 'srs-min' }, ` ⏱ ${Math.round(t.ms / 60000)} 分钟`));
  }

  // The retention target, in the ⋯ menu.
  function retentionPicker() {
    const sel = el('select', { id: 'retention' },
      ...RETENTIONS.map((r) => el('option', { value: r }, `${Math.round(r * 100)}%`)));
    sel.value = String(retention());
    sel.addEventListener('change', () => {
      L.append('setting', { set: deck.set, key: 'retention', value: Number(sel.value) });
      f = S.scheduler(FSRS, { retention: Number(sel.value) });
      render();
    });
    return el('label', { class: 'w-ret', title: 'how much you aim to remember: lower means fewer reviews' }, '记住 ', sel,
      el('small', null, ' （低一点，复习就少一点）'));
  }

  // End of a round (or of everything for now): what was gained, then a choice.
  function summary(plan, state) {
    const now = Date.now();
    const known = new Set(S.knownItems(FSRS, deck, state, plan.leeches));
    const chip = (it) => el('span', { class: 'w-chip' }, it.text);
    const body = [el('p', { class: 'w-done-head' }, plan.next ? '✓ 这一轮完成了' : '✓ 现在都做完了')];
    const gainedAll = [];
    for (const [kind, label] of [['word', '认识的词'], ['glyph', '认识的字']]) {
      const all = deck.items.filter((it) => it.kind === kind);
      if (!all.length) {
        continue;
      }
      const k = all.filter((it) => known.has(it.id));
      const gained = k.filter((it) => !round.knownAtStart.has(it.id));
      gainedAll.push(...gained);
      const learning = all.filter((it) => !known.has(it.id) && it.faces.some((face) => state[face])).length;
      body.push(el('p', null, `${label} `, el('b', null, k.length), ` / ${all.length}`,
        gained.length ? el('span', { class: 'w-up' }, ` +${gained.length}`) : null,
        learning ? ` · 在学 ${learning}` : null));
    }
    if (gainedAll.length) {
      body.push(el('div', { class: 'w-chips' }, gainedAll.map(chip)));
    }
    const met = deck.items.filter((it) => round.newItems.has(it.id) && it.kind !== 'sentence');
    if (met.length) {
      body.push(el('p', { class: 'w-sub' }, '新认识: '), el('div', { class: 'w-chips' }, met.map(chip)));
    }
    for (const g of deck.goals || []) {
      const k = g.words.filter((id) => known.has(id)).length;
      body.push(el('p', null, el('a', { href: g.href, target: '_blank', rel: 'noopener' }, g.zh),
        ': 能猜 ', el('b', null, k), ` / ${g.total}`));
    }
    const leechItems = deck.items.filter((it) => it.faces.some((face) => plan.leeches.includes(face)));
    if (leechItems.length) {
      body.push(el('p', { class: 'w-sub' }, '这几个回页面再看看 ',
        el('small', null, '（在页面上见到以前，先不复习）')),
      el('div', { class: 'w-chips' }, leechItems.map((it) => pageLink(it, it.kind === 'sentence' ? '🔈 句子' : it.text) || chip(it))));
    }
    if (plan.throttled && !plan.newLeft) {
      body.push(el('p', { class: 'w-sub' }, '新词明天再来 —— 复习已经够了'));
    }
    if (!plan.next) {
      const due = P.nextDue(plan, state, now, deck);
      if (due) {
        body.push(el('p', { class: 'w-sub' }, `⏱ ${fmtInterval(due - now)}`));
      }
    }
    $('card').replaceChildren(el('div', { class: 'srs-done' }, ...body));
    const acts = [];
    if (plan.next) {
      const again = el('button', { class: 'show', type: 'button' }, '再来一轮');
      again.addEventListener('click', () => {
        newRound(state);
        render();
      });
      acts.push(again);
    }
    if (deck.page) {
      acts.push(el('a', { class: 'btn-ctrl w-back', href: deck.page }, `回到${deck.title}页`));
    }
    $('actions').replaceChildren(...acts);
  }

  function newRound(state) {
    const st = state || S.fold(FSRS, f, L.all(), P.wordScope(deck.lang));
    round = { done: 0, newItems: new Set(), knownAtStart: new Set(S.knownItems(FSRS, deck, st)) };
  }

  // #sense: four lead photos, the word's and three from words sharing none of its glyphs
  // or photos (so 蜜蜂 never sits beside 工蜂's bee). Picking checks the answer.
  function choices(item) {
    const files = new Set(item.photos.map((p) => p.file));
    const others = shuffle(deck.items.filter((it) => it.kind === 'word' && it.id !== item.id && it.photos.length
      && ![...it.text].some((g) => item.text.includes(g))
      && !it.photos.some((p) => files.has(p.file))));
    return shuffle([item, ...others.slice(0, 3)]);
  }

  function choose(i) {
    if (!current || current.kind !== 'sense' || current.allowed) {
      return;
    }
    const picked = current.look.choices[i];
    if (!picked) {
      return;
    }
    const right = picked.id === current.item.id;
    current.look.picked = picked.id;
    current.allowed = right ? [1, 2, 3] : [0];
    $('card').querySelectorAll('.w-pick').forEach((b, j) => {
      b.disabled = true;
      const it = current.look.choices[j];
      if (it.id === current.item.id) {
        b.classList.add('right');
      } else if (j === i) {
        b.classList.add('wrong');
      }
    });
    reveal();
  }

  // #write: a HanziWriter quiz over the outline; mistakes cap the rating.
  function quiz(item) {
    const box = el('div');
    const msg = el('p', { class: 'w-quiz-msg' }, '按笔顺写');
    const giveUp = el('button', { type: 'button', class: 'btn-ctrl' }, '不会 · 看一遍');
    const wrap = [el('div', { class: 'w-quiz' }, box), msg, el('div', { class: 'w-row' }, giveUp)];
    if (typeof HanziWriter === 'undefined') {
      msg.textContent = '（没有笔顺数据：自己打分）';
      giveUp.hidden = true;
      return wrap;
    }
    const face = current.face;
    const sz = Math.min(280, window.innerWidth - 60);
    const navy = getComputedStyle(document.documentElement).getPropertyValue('--navy').trim() || '#1E2A4A';
    const w = HanziWriter.create(box, item.text, {
      width: sz, height: sz, padding: sz * 0.08, showCharacter: false, showOutline: true,
      strokeColor: navy, outlineColor: '#D8D2C4', drawingWidth: 26,
      charDataLoader: (c, done) => fetch(`/shared/hanzi-data/${c}.json`).then((r) => r.json()).then(done),
    });
    const finish = (mistakes) => {
      if (!current || current.face !== face || current.allowed) {
        return;
      }
      // null: gave up and watched it written
      current.look.mistakes = mistakes;
      current.allowed = mistakes === 0 ? [1, 2, 3] : mistakes !== null && mistakes <= 2 ? [0, 1] : [0];
      giveUp.hidden = true;
      msg.textContent = mistakes === 0 ? '✓ 笔顺对了' : mistakes === null ? '看一遍，下次再写' : `错了 ${mistakes} 次`;
      reveal();
    };
    w.quiz({ onComplete: (d) => finish(d.totalMistakes) });
    giveUp.addEventListener('click', () => {
      w.cancelQuiz();
      w.hideCharacter();
      w.animateCharacter();
      finish(null);
    });
    return wrap;
  }

  function front(item, kind, look) {
    const head = el('div', { class: 'srs-kind' }, kind === 'ask' ? item.ask : PROMPT[kind], look.isNew ? el('span', { class: 'new' }, '✨') : null);
    if (kind === 'read' || kind === 'parts') {
      return [head, el('div', { class: 'w-text' }, item.text)];
    }
    if (kind === 'sense') {
      const picks = look.choices.map((it, i) => {
        const b = el('button', { type: 'button', class: 'w-pick', 'aria-label': `${i + 1}` },
          el('img', { class: picClass(it.photos[0], ''), alt: '', src: src(it.photos[0]) }),
          el('span', { class: 'key' }, i + 1));
        b.addEventListener('click', () => choose(i));
        return b;
      });
      return [head, el('div', { class: 'w-text' }, item.text), el('div', { class: 'w-picks' }, picks)];
    }
    if (kind === 'write') {
      return [head, ...quiz(item)];
    }
    if (kind === 'see' || kind === 'ask') {
      return [head, photo(look.photo)];
    }
    if (kind === 'name') {
      play(item.audio);
      return [head, el('div', { class: 'w-sent' }, item.text, speaker(item.audio))];
    }
    const big = el('button', { type: 'button', class: 'srs-cue-play', 'aria-label': 'play' }, '🔊');
    big.addEventListener('click', () => play(item.audio));
    play(item.audio);
    return [head, item.photoBack ? null : photo(look.photo), big];
  }

  // A word's context: the deck sentences holding it, read and heard, never rated here.
  function context(item) {
    const sents = deck.items.filter((it) => it.kind === 'sentence' && it.words.includes(item.id)).slice(0, 2);
    if (!sents.length) {
      return null;
    }
    return el('div', { class: 'w-ctx' }, sents.map((s) =>
      el('p', null, s.text, speaker(s.audio), ...glossButton(s, s.en))));
  }

  function back(item, kind, look) {
    if (kind === 'name') {
      const word = named(item);
      return el('div', { class: 'srs-back' },
        el('div', { class: 'w-text' }, word.text),
        el('div', { class: 'w-py' }, word.reading),
        el('div', { class: 'w-row' }, speaker(word.audio), ...glossButton(word, word.gloss)),
        recorder(word.audio, word.text),
        photo(look.photo));
    }
    if (item.kind === 'sentence') {
      return el('div', { class: 'srs-back' },
        el('div', { class: 'w-sent' }, item.text),
        el('div', { class: 'w-row' }, speaker(item.audio), ...glossButton(item, item.gloss || item.en)),
        recorder(item.audio, item.text),
        item.photoBack ? photo(look.photo) : null);
    }
    const row = el('div', { class: 'w-row' }, speaker(item.audio), ...glossButton(item, item.gloss), pageLink(item, '↗'));
    if (item.kind === 'glyph') {
      return el('div', { class: 'srs-back' },
        el('div', { class: 'w-py' }, item.reading), row,
        kind === 'parts' ? el('div', { class: 'w-parts' }, item.parts.map((p) =>
          el('a', { class: `w-part${known.has(`g:${p.g}`) ? ' known' : ''}`, href: `/glyph/#${encodeURIComponent(p.g)}`, target: '_blank', rel: 'noopener' },
            el('b', null, p.g), p.reading ? el('small', null, p.reading) : null))) : null,
        kind === 'parts' && item.note ? el('p', { class: 'w-note' }, item.note) : null);
    }
    return el('div', { class: 'srs-back' },
      kind === 'see' ? el('div', { class: 'w-text' }, item.text) : null,
      el('div', { class: 'w-py' }, item.reading), row,
      recorder(item.audio, item.text),
      kind === 'read' ? photo(look.photo) : null,
      context(item));
  }

  // the word a #name sentence describes (in ?deck=mix it may live in another deck)
  const named = (item) => deck.items.find((it) => it.id === item.names);

  function render() {
    const now = Date.now();
    const w = P.words(deck, now);
    const { state, plan } = w;
    f = w.f;
    known = w.known;
    stats();
    if (!plan.next || round.done >= ROUND) {
      current = null;
      summary(plan, state);
      return;
    }
    const item = deck.items.find((it) => it.faces.includes(plan.next));
    const kind = plan.next.split('#')[1];
    // A photo → word question needs the clearest picture, so #see always shows the lead
    // (a random keep can show a neighbour: a swarm for 蜜蜂 reads as 蜂群). Elsewhere the
    // photo is a reminder, not the question, so any of the set will do.
    const photos = item.photos || [];
    const p = !photos.length ? null : kind === 'see' || kind === 'sense' || kind === 'ask' ? photos[0] : pick(photos);
    const look = { mode: 'words', photo: p, isNew: !state[plan.next] };
    if (kind === 'sense') {
      look.choices = choices(item);
    }
    current = {
      face: plan.next, item, kind, look, card: state[plan.next] ? state[plan.next].card : null, shownAt: now,
      newItem: !item.faces.some((face) => state[face]), allowed: null,
    };
    // replaceChildren prints a null as the text "null" (a #hear card with no photo did)
    $('card').replaceChildren(...front(item, kind, look).filter((n) => n !== null));
    if (checked(kind)) {
      $('actions').replaceChildren();
      return;
    }
    const show = el('button', { class: 'show', type: 'button' }, '翻过来');
    show.addEventListener('click', reveal);
    $('actions').replaceChildren(show);
  }

  // Faces the page checks itself: they reveal on the answer, not on 翻过来.
  const checked = (kind) => kind === 'sense' || (kind === 'write' && typeof HanziWriter !== 'undefined');

  function reveal() {
    if (!current || current.revealedAt || (checked(current.kind) && !current.allowed)) {
      return;
    }
    const now = Date.now();
    current.revealedAt = now;
    const { item, kind, look } = current;
    $('card').append(back(item, kind, look));
    if (kind === 'name') {
      play(named(item).audio);
    } else if (kind !== 'hear') {
      play(item.audio);
    }
    L.append('exposure', { set: home(item).set, item: item.id });
    const card = current.card || FSRS.createEmptyCard(new Date(now));
    // No Easy on a card's first showing: it would jump a never-seen card weeks ahead.
    const allowed = (current.allowed || [0, 1, 2, 3]).filter((i) => i !== 3 || card.state !== FSRS.State.New);
    current.allowed = allowed;
    $('actions').replaceChildren(...RATINGS.map((r, i) => [r, i]).filter(([, i]) => allowed.includes(i)).map(([r, i]) => {
      const nextDue = f.next(card, new Date(now), r).card.due.getTime();
      const b = el('button', { class: CLS[i], type: 'button' },
        el('span', { class: 'key' }, i + 1),
        el('span', null, SYMBOLS[i]),
        el('small', null, fmtInterval(nextDue - now)));
      b.addEventListener('click', () => rate(r));
      return b;
    }));
  }

  function rate(r) {
    if (recording) {
      return; // finish the take first (r or ⏹)
    }
    if (!current || !current.revealedAt || (current.allowed && !current.allowed.includes(RATINGS.indexOf(r)))) {
      return;
    }
    const now = Date.now();
    const { look } = current;
    const logged = { mode: look.mode, photo: look.photo ? look.photo.file : null };
    if (deck.mixed) {
      logged.queue = 'mix';
    }
    if (look.choices) {
      logged.choices = look.choices.map((it) => it.id);
      logged.picked = look.picked;
    }
    if (look.mistakes !== undefined) {
      logged.mistakes = look.mistakes;
    }
    L.append('review', {
      set: home(current.item).set, face: current.face, rating: r,
      ms_answer: current.revealedAt - current.shownAt, ms_total: now - current.shownAt,
      look: logged,
    });
    lastRated = noteTarget(current);
    round.done++;
    if (current.newItem) {
      round.newItems.add(current.item.id);
    }
    current = null;
    render();
  }

  document.addEventListener('keydown', (e) => {
    if (e.target.closest && e.target.closest('input, textarea')) {
      return;
    }
    if ((e.key === 'r' || e.key === 'R') && !e.ctrlKey && !e.metaKey) {
      const b = document.querySelector('#card .w-rec');
      if (b) {
        b.click();
      }
    } else if ((e.key === 'c' || e.key === 'C') && !e.ctrlKey && !e.metaKey) {
      const b = document.querySelector('#card .w-cmp:not([hidden])');
      if (b) {
        b.click();
      }
    } else if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      if (recording) {
        recording.button.click(); // Space/Enter also ends a take
      } else {
        reveal();
      }
    } else if (['1', '2', '3', '4'].includes(e.key)) {
      if (current && current.kind === 'sense' && !current.revealedAt) {
        choose(Number(e.key) - 1);
      } else {
        rate(RATINGS[Number(e.key) - 1]);
      }
    }
  });

  window.LPChrome.init({
    card: () => (current ? noteTarget(current) : null),
    previous: () => lastRated,
    onImport: () => {
      f = S.scheduler(FSRS, { retention: retention() });
      render();
    },
  });

  async function start() {
    const list = await P.deckList();
    const names = list.map((d) => d.name);
    if (!names.length) {
      $('card').textContent = 'No word decks built yet (python3 data/build-word-deck.py).';
      return;
    }
    const want = new URLSearchParams(location.search).get('deck');
    const load = (n) => fetch(list.find((d) => d.name === n).url, { credentials: 'same-origin' }).then((r) => r.json());
    deck = want === 'mix' ? P.mix(await Promise.all(names.map(load)))
      : await load(names.includes(want) ? want : names[0]);
    document.title = `复习 · ${deck.title}`;
    window.LP_CRUMB = deck.title;
    document.dispatchEvent(new CustomEvent('lp-crumb', { detail: deck.title }));
    window.LPChrome.setTitle(deck.title);
    if (deck.page) {
      $('menuExtra').append(el('a', { class: 'btn-ctrl', href: deck.page }, `${deck.title} 页 ↗`));
    }
    $('menuExtra').append(retentionPicker());
    f = S.scheduler(FSRS, { retention: retention() });
    newRound();
    render();
  }

  start();
})();

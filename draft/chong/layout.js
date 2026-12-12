// /draft/chong/layout.html: a layout sketch for /chong/ (虫). Photos come from
// data/referents.json once fetched (shared/referents/…), else from the pick export's
// Commons thumbnails (data/.cache/chong/{picks,candidates}.json, dev only). Tap a photo
// card to step through its other pictures. Sentences are drafts.
(() => {
// [id, zh, en, sentence [zh, en] | null, [[key, word, en, caption?], …], kind]
// kind: grid (photo cards) · strip (life-cycle arrows) · wide (photo + caption) · story
const SECTIONS = [
  ['colony', '群居', 'living together', ['蜜蜂采花蜜，做成蜂蜜。', 'Bees gather nectar and make honey.'],
    [['honeybee', '蜜蜂', 'honeybee'], ['bee', '蜂', 'bee; wasp'], ['hornet', '大黄蜂', 'hornet'], ['worker-bee', '工蜂', 'worker bee'],
     ['swarm-of-bees', '蜂群', 'swarm'], ['honeycomb', '蜂巢', 'honeycomb'], ['honey', '蜂蜜', 'honey'], ['nectar', '花蜜', 'nectar'],
     ['ant', '蚂蚁', 'ant'], ['queen-ant', '蚁后', 'queen ant'], ['worker-ant', '工蚁', 'worker ant'], ['honeydew', '蜜露', 'honeydew']], 'grid'],
  ['crawl', '爬的', 'crawling', ['蜘蛛有八条腿，不是昆虫。', 'A spider has eight legs: it is not an insect.'],
    [['spider', '蜘蛛', 'spider'], ['spider-web', '蛛网', 'spider web'], ['cockroach', '蟑螂', 'cockroach'], ['centipede', '蜈蚣', 'centipede'],
     ['snail', '蜗牛', 'snail'], ['slug', '蛞蝓', 'slug'], ['worm', '蠕虫', 'worm']], 'grid'],
  ['biters', '咬人的', 'small biters', ['只有母蚊子才吸血。', 'Only female mosquitoes drink blood.'],
    [['mosquito', '蚊子', 'mosquito'], ['flea', '跳蚤', 'flea'], ['louse', '虱子', 'louse'], ['bedbug', '臭虫', 'bedbug'], ['mite', '螨', 'mite'],
     ['blackfly', '蚋', 'blackfly'], ['horsefly', '虻', 'horsefly'], ['leech', '水蛭', 'leech'], ['aphid', '蚜虫', 'aphid']], 'grid'],
  ['flying', '飞的', 'flying', ['萤火虫会发光。', 'Fireflies give off light.'],
    [['butterfly', '蝴蝶', 'butterfly'], ['moth', '蛾', 'moth'], ['dragonfly', '蜻蜓', 'dragonfly'], ['housefly', '苍蝇', 'housefly'],
     ['firefly', '萤火虫', 'firefly'], ['mantis', '螳螂', 'mantis']], 'grid'],
  ['life', '一生', 'life cycle', ['蚕吐丝做茧。', 'A silkworm spins silk into a cocoon.'],
    [['insect-egg', '虫卵', 'egg'], ['larva', '幼虫', 'larva'], ['cocoon', '茧', 'cocoon'], ['metamorphosis', '蜕变', 'change of form'],
     ['shed-skin', '蜕壳', 'moult'], ['maggot', '蛆虫', 'maggot (a fly\'s larva)']], 'strip'],
  ['body', '身体', 'body', ['昆虫的身体分成头、胸、腹三部分。', 'An insect\'s body has three parts: head, thorax, abdomen.'],
    [['antenna', '触角', 'antennae'], ['compound-eye', '复眼', 'compound eye'], ['mandible', '大颚', 'mandibles'],
     ['wing-case', '鞘翅', 'wing cases'], ['sting', '螫针', 'sting'], ['spinneret', '纺器', 'spinnerets']], 'body'],
  ['sound', '形声', 'meaning + sound', ['左边的"虫"表示意思，右边表示读音。', 'The 虫 on the left shows the meaning; the right side shows the reading.'],
    [], 'lens'],
  ['kinds', '统称', 'group words', ['昆虫都有六条腿。', 'Every insect has six legs.'],
    [['beetle', '甲虫', 'beetle'], ['longhorn-beetle', '天牛', 'longhorn beetle'], ['pest', '害虫', 'pest'],
     ['parasite', '寄生虫', 'parasite'], ['reptile', '爬虫', 'reptile']], 'grid'],
  ['life-with', '生活', 'bugs and people', null,
    [['ctx-beehive', '蜂箱', 'beehives', ['养蜂人用蜂箱养蜜蜂。', 'Beekeepers keep bees in hives.']],
     ['ctx-beekeeper', '养蜂人', 'beekeeper', ['养蜂人取蜂蜜。', 'The beekeeper takes the honey.']],
     ['ctx-bee-flower', '采蜜', 'gathering nectar', ['蜜蜂在花上采蜜。', 'A bee gathers nectar on a flower.']],
     ['ctx-anthill', '蚁丘', 'anthill', ['很多蚂蚁住在一个蚁丘里。', 'Many ants live in one anthill.']],
     ['ctx-ant-farm', '蚂蚁工坊', 'ant farm', ['在蚂蚁工坊里，能看到蚂蚁挖洞。', 'In an ant farm you can watch ants dig tunnels.']],
     ['ctx-silkworm', '蚕', 'silkworms', ['蚕吃桑叶。', 'Silkworms eat mulberry leaves.']],
     ['ctx-cricket', '蟋蟀', 'crickets', ['在中国，有人养蟋蟀，听它们叫。', 'In China some people keep crickets to hear them sing.']],
     ['ctx-insect-food', '吃虫', 'insects as food', ['在有些地方，人们吃炸虫子。', 'In some places people eat fried insects.']]], 'wide'],
  ['stories', '故事', 'stories and paintings', null,
    [['tale-butterfly-dream', '庄周梦蝶', 'Zhuangzi\'s butterfly dream', ['庄子梦见自己变成了蝴蝶。醒来以后，他问：是我梦见了蝴蝶，还是蝴蝶梦见了我？', 'Zhuangzi dreamt he was a butterfly. Awake, he asked: did I dream the butterfly, or does the butterfly dream me?']],
     ['tale-firefly-study', '囊萤夜读', 'reading by firefly light', ['车胤家里穷，没钱买灯油。夏天晚上，他把萤火虫装进袋子里，借着光读书。', 'Che Yin was too poor to buy lamp oil. On summer nights he put fireflies in a bag and read by their light.']],
     ['tale-mantis-cicada', '螳螂捕蝉', 'the mantis and the cicada', ['螳螂捕蝉，黄雀在后。', 'The mantis stalks the cicada, not seeing the oriole behind it.']],
     ['tale-ant-grasshopper', '蚂蚁和蚱蜢', 'the ant and the grasshopper', ['夏天，蚂蚁忙着存粮食，蚱蜢只唱歌。冬天来了……', 'All summer the ant stored food and the grasshopper sang. Then winter came…']],
     ['tale-qi-baishi', '齐白石', 'Qi Baishi', ['齐白石爱画虫子、虾和螃蟹。', 'Qi Baishi loved to paint insects, shrimp and crabs.']]], 'story'],
  ['history', '历史', 'history', null,
    [['hist-four-pests', '除四害', 'the Four Pests', ['1958年，"除四害"：老鼠、苍蝇、蚊子、麻雀。后来，麻雀换成了臭虫。', 'In 1958, "wipe out the four pests": rats, flies, mosquitoes, sparrows. Later, bedbugs replaced sparrows.']],
     ['hist-patriotic-health', '爱国卫生运动', 'the Patriotic Health campaign', ['爱国卫生运动从1952年开始，到今天还在。', 'The Patriotic Health campaign began in 1952 and still runs today.']],
     ['hist-rats', '灭鼠', 'killing rats', null],
     ['hist-swat-fly', '打苍蝇', 'swat the fly', null]], 'story'],
];
// 虫 + a sound part: [glyph, its reading, sound part, the part's reading, word]
const LENS = [['蜘', 'zhī', '知', 'zhī', '蜘蛛'], ['蛛', 'zhū', '朱', 'zhū', '蜘蛛'], ['蟑', 'zhāng', '章', 'zhāng', '蟑螂'], ['螂', 'láng', '郎', 'láng', '蟑螂'],
  ['蚂', 'mǎ', '马', 'mǎ', '蚂蚁'], ['蚁', 'yǐ', '义', 'yì', '蚂蚁'], ['蜂', 'fēng', '夆', 'féng', '蜜蜂'], ['蚊', 'wén', '文', 'wén', '蚊子'],
  ['蜻', 'qīng', '青', 'qīng', '蜻蜓'], ['蜓', 'tíng', '廷', 'tíng', '蜻蜓'], ['蜈', 'wú', '吴', 'wú', '蜈蚣'], ['蚣', 'gōng', '公', 'gōng', '蜈蚣'], ['蛾', 'é', '我', 'wǒ', '飞蛾']];

const get = u => fetch(u).then(r => (r.ok ? r.json() : {})).catch(() => ({}));
Promise.all([get('/data/referents.json'), get('/data/.cache/chong/picks.json'), get('/data/.cache/chong/candidates.json'),
  get('/data/words.json')]).then(([refs, pickFile, cands, words]) => {
  const picks = pickFile.picks || {};
  const wl = Array.isArray(words) ? words : (words.words || []);
  const reading = Object.fromEntries(wl.filter(w => w.audience !== 'jp').map(w => [w.surface, w.reading]));
  const credits = [];
  // a key's pictures: fetched files first, else the pick's Commons thumbnails (lead first)
  const pics = key => {
    const local = (refs[key] && refs[key].images) || [];
    if (local.length) { return local.map(im => ({ src: `/shared/referents/${im.file}`, credit: im.credit, license: im.license, source: im.source, local: true })); }
    const p = picks[key] || {};
    const byTitle = Object.fromEntries((cands[key] || []).map(c => [c.title, c]));
    return [p.lead, ...(p.keep || [])].filter(t => t && byTitle[t])
      .map(t => ({ src: byTitle[t].thumb, credit: byTitle[t].credit, license: byTitle[t].license, source: byTitle[t].source }));
  };
  const py = w => (reading[w] ? html`<div class="py">${reading[w]}</div>` : '');
  const photo = (key, cls = '') => {
    const ps = pics(key);
    ps.forEach(p => credits.push(p));
    if (!ps.length) { return html`<div class="cg-img cg-none ${cls}">no picture yet</div>`; }
    return html`<div class="cg-img ${cls}" data-key="${key}" data-i="0"><img src="${ps[0].src}" alt="" loading="lazy">
      ${ps.length > 1 ? html`<span class="cg-count">1/${ps.length}</span>` : ''}${ps[0].local ? '' : html`<span class="cg-thumb">thumb</span>`}</div>`;
  };
  const card = ([key, word, en]) => html`<figure class="cg-card">${photo(key)}
    <figcaption><div class="cg-word">${word}</div>${py(word)}<div class="en">${en}</div></figcaption></figure>`;
  const sentence = s => (s ? html`<p class="cg-sent">${s[0]}<span class="en">${s[1]}</span></p>` : '');
  const body = (kind, items) => {
    if (kind === 'grid') { return html`<div class="cg-grid">${items.map(card)}</div>`; }
    if (kind === 'strip') {
      const main = items.slice(0, 4), side = items.slice(4);
      return html`<div class="cg-strip">${main.map((it, i) => html`${i ? html`<div class="cg-arrow">→</div>` : ''}${card(it)}`)}</div>
        <div class="cg-grid cg-small">${side.map(card)}</div>`;
    }
    if (kind === 'lens') {
      return html`<div class="cg-lens">${LENS.map(([g, gr, part, r, w]) => html`<div class="cg-tile${gr === r ? ' same' : ''}">
        <div class="cg-glyph">${g}</div><div class="cg-eq">虫 + <b>${part}</b></div>
        <div class="cg-r">${gr} <span class="cg-vs">${gr === r ? '=' : '≈'}</span> ${r}</div><div class="cg-w">${w}</div></div>`)}</div>`;
    }
    if (kind === 'body') {
      return html`<p class="cg-link"><a href="/draft/chong/">身体图 · tap the parts on the body diagram →</a></p>
        <div class="cg-grid">${items.map(card)}</div>`;
    }
    // wide / story: picture beside its sentence
    return html`<div class="cg-${kind}">${items.map(([key, word, en, s]) => html`<figure class="cg-row">${photo(key)}
      <figcaption><div class="cg-word">${word}</div>${py(word)}<div class="en">${en}</div>${sentence(s)}</figcaption></figure>`)}</div>`;
  };
  document.getElementById('nav').innerHTML = html`${SECTIONS.map(([id, zh]) => html`<a href="#s-${id}">${zh}</a>`)}`;
  document.getElementById('sections').innerHTML = html`${SECTIONS.map(([id, zh, en, s, items, kind], n) => html`
    <section class="${n % 2 ? 'bg-cream' : 'bg-white'}" id="s-${id}"><div class="wrap">
      <div class="sec-label">${zh} <span class="en">· ${en}</span></div>
      ${sentence(s)}${body(kind, items)}
    </div></section>`)}
    <section class="bg-white" id="s-note"><div class="wrap">
      <div class="sec-label">一个说法 <span class="en">· a turn of phrase</span></div>
      <div class="cg-todo">Language note (to write, in our own words): in some stories bugs are the people, so 虫 stands in for 人.</div>
    </div></section>`;
  const seen = new Set();
  document.getElementById('credits').innerHTML = html`${credits.filter(c => !seen.has(c.source) && seen.add(c.source))
    .map(c => html`<li><a href="${c.source}" target="_blank" rel="noopener">${decodeURIComponent((c.source || '').split('File:')[1] || 'source').replace(/_/g, ' ')}</a> · ${c.credit} · ${c.license}</li>`)}`;

  document.addEventListener('click', e => {             // tap a picture: its next photo
    const box = e.target.closest('.cg-img[data-key]');
    if (!box) { return; }
    const ps = pics(box.dataset.key);
    const i = (Number(box.dataset.i) + 1) % ps.length;
    box.dataset.i = i;
    box.querySelector('img').src = ps[i].src;
    const c = box.querySelector('.cg-count');
    if (c) { c.textContent = `${i + 1}/${ps.length}`; }
  });
});
})();

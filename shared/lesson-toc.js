// Table of contents for a long lesson page: a sidebar on wide screens, a 目录 drawer
// (button in #controls) on narrow ones, with the current section marked as you scroll.
//
// Opt in per section: <section data-toc="生词|Words">. Inside a section, elements with
// data-toc-sub="跟|follow; with" (and an id) become its sub-entries, shown under the
// section you're in. Pages that render sections from JSON call lessonToc() again after
// rendering; the TOC is rebuilt in place.

function lessonToc() {
  const secs = [...document.querySelectorAll('section[data-toc]')];
  if (!secs.length) { return; }
  const split = s => { const [zh, en = ''] = s.split('|'); return { zh, en }; };
  // an anchor to link to: the element's own id, else one from its English label (#grammar)
  const taken = new Set();
  const slug = (el, k, en) => {
    if (el.id) { return el.id; }
    let id = en.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || `toc-${k}`;
    if (taken.has(id) || document.getElementById(id)) { id = `toc-${k}`; }
    taken.add(id);
    return (el.id = id);
  };

  let nav = document.getElementById('lesson-toc');
  if (!nav) {
    nav = document.createElement('nav');
    nav.id = 'lesson-toc';
    nav.setAttribute('aria-label', '目录');
    document.body.appendChild(nav);
    const btn = document.createElement('button');
    btn.className = 'btn-ctrl';
    btn.id = 'tocBtn';
    btn.textContent = '目录';
    document.getElementById('controls')?.prepend(btn);
    btn.addEventListener('click', () => document.body.classList.toggle('toc-open'));
    nav.addEventListener('click', e => { if (e.target.closest('a')) { document.body.classList.remove('toc-open'); } });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') { document.body.classList.remove('toc-open'); } });
    document.addEventListener('click', e => {   // a tap outside the drawer closes it
      if (!e.target.closest('#lesson-toc, #tocBtn')) { document.body.classList.remove('toc-open'); }
    });
  }

  const entries = secs.map((s, i) => {
    const subs = [...s.querySelectorAll('[data-toc-sub]')].map((el, j) => ({ el, id: slug(el, `${i}-${j}`, split(el.dataset.tocSub).en), ...split(el.dataset.tocSub) }));
    return { el: s, id: slug(s, i, split(s.dataset.toc).en), ...split(s.dataset.toc), subs };
  });
  nav.innerHTML = `<div class="toc-head">目录 <span class="en">Contents</span></div><ol>${entries.map(e => `
    <li data-for="${e.id}"><a href="#${e.id}">${e.zh}${e.en ? ` <span class="en">${e.en}</span>` : ''}</a>
      ${e.subs.length ? `<ol class="toc-subs">${e.subs.map(x => `<li data-for="${x.id}"><a href="#${x.id}">${x.zh}${x.en ? ` <span class="en">${x.en}</span>` : ''}</a></li>`).join('')}</ol>` : ''}
    </li>`).join('')}</ol>`;

  // scroll-spy: the last section/sub whose top has passed a line a third down the screen
  const all = entries.flatMap(e => [e, ...e.subs]);
  const mark = () => {
    const line = innerHeight / 3;
    let cur = entries[0], sub = null;
    for (const e of entries) { if (e.el.getBoundingClientRect().top <= line) { cur = e; } }
    for (const x of cur.subs) { if (x.el.getBoundingClientRect().top <= line) { sub = x; } }
    all.forEach(x => nav.querySelector(`[data-for="${x.id}"]`)?.classList.toggle('on', x === cur || x === sub));
    const on = nav.querySelector(`[data-for="${(sub || cur).id}"]`);
    if (on && document.body.classList.contains('toc-wide')) { on.scrollIntoView({ block: 'nearest' }); }
  };
  if (!lessonToc.wired) {
    lessonToc.wired = true;
    let raf = 0;
    addEventListener('scroll', () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => lessonToc.mark?.()); }, { passive: true });
    const mq = matchMedia('(min-width: 1400px)');
    const wide = () => document.body.classList.toggle('toc-wide', mq.matches);
    mq.addEventListener('change', wide);
    wide();
  }
  lessonToc.mark = mark;
  mark();
}

document.addEventListener('DOMContentLoaded', lessonToc);

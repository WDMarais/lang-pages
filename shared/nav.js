// Site top bar + breadcrumb, built from the page list (data/pages.json).
// One tag per page: <script src="/shared/nav.js" defer></script>. It loads its own CSS.
//
// English: hidden by default on every page (body.hide-en, the class base.css already
// uses); the 显示英文 button turns it on, and the choice is kept across pages.
// Private pages: a page under /class/ /wk/ /pd/ only loads after the owner login, so
// loading one sets a flag; with the flag, the bar also fetches /class/pages.json (behind
// the same login) and shows 课堂 and the private entries. Without it the public code
// never names a private page. Hiding is tidiness only: nginx is the lock.
(() => {
  const EN_KEY = 'lp-en';            // 'show' | 'hide' (default hide)
  const PRIV_KEY = 'lp-private';     // '1' once a private page has loaded here
  const SYNC_KEY = 'lp-sync';        // signed-in user's name, set by /api/login (shared/events.js)
  const PRIVATE_LIST = '/class/pages.json';
  // Served prefix <- dev checkout path (scripts/dev-server.py serves both).
  const DEV_ALIAS = [['/addons/lessons/web/', '/class/'], ['/addons/wanikani/web/', '/wk/'],
    ['/addons/pandanese/web/', '/pd/']];

  const css = document.createElement('link');
  css.rel = 'stylesheet'; css.href = '/shared/nav.css';
  document.head.appendChild(css);

  // ── English ───────────────────────────────────────
  const body = document.body;
  body.classList.toggle('hide-en', localStorage.getItem(EN_KEY) !== 'show');
  const enLabel = () => { const b = document.getElementById('enBtn');
    if (b) { b.textContent = body.classList.contains('hide-en') ? '显示英文' : '隐藏英文'; } };
  new MutationObserver(() => {
    localStorage.setItem(EN_KEY, body.classList.contains('hide-en') ? 'hide' : 'show'); enLabel();
  }).observe(body, { attributes: true, attributeFilter: ['class'] });

  // ── Where am I ────────────────────────────────────
  let path = location.pathname;
  for (const [dev, live] of DEV_ALIAS) { if (path.startsWith(dev)) { path = live + path.slice(dev.length); } }
  if (path.endsWith('/index.html')) { path = path.slice(0, -'index.html'.length); }
  const onPrivate = /^\/(class|wk|pd)\//.test(path);
  if (onPrivate) { localStorage.setItem(PRIV_KEY, '1'); }

  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const getJSON = url => fetch(url, { credentials: 'same-origin' }).then(r => r.ok ? r.json() : Promise.reject(r.status));

  async function load() {
    const pub = await getJSON('/data/pages.json');
    let priv = [];
    if (localStorage.getItem(PRIV_KEY) === '1' || localStorage.getItem(SYNC_KEY)) {
      try { priv = (await getJSON(PRIVATE_LIST)).pages.map(p => ({ ...p, priv: true })); }
      catch { if (!onPrivate) { localStorage.removeItem(PRIV_KEY); } }
    }
    return { ...pub, pages: [...pub.pages, ...priv] };
  }

  function findHere(pages) {
    const full = path + location.search;
    return pages.find(p => p.url === full) || pages.find(p => p.url === path)
      || pages.find(p => p.match && new RegExp(p.match).test(path));
  }

  // ── Sign-in (the same on every page) ──────────────
  // Signed out: 登录 goes through the owner login (/api/login sets "lp-sync") and comes
  // back here. Signed in: the name, a menu with the review sync state (live where the page
  // loads shared/events.js) and 退出. Basic auth can't be logged out of from a page, so
  // 退出 only stops this browser syncing and showing private pages.
  function account() {
    const L = window.LPEvents;
    const user = (() => { try { return localStorage.getItem(SYNC_KEY); } catch { return null; } })();
    const g = document.createElement('div');
    g.className = 'lp-group lp-acct';
    const here = location.pathname + location.search;
    if (!user) {
      g.innerHTML = `<a class="lp-btn" href="/api/login?next=${encodeURIComponent(here)}" ` +
        'title="复习记录现在只存在这个浏览器里；登录后在不同设备之间同步">' +
        '<span class="zh">登录</span><span class="en">Sign in</span></a>';
      return g;
    }
    g.innerHTML = `<a class="lp-btn" href="/srs/"><span class="zh">✓ ${esc(user)}</span>` +
      '<span class="en">Signed in</span></a><div class="lp-menu">' +
      '<p class="lp-sync"></p><a href="/srs/"><span class="zh">复习</span><span class="en">Review</span></a>' +
      '<a href="/class/"><span class="zh">课堂</span><span class="en">Class</span></a>' +
      '<a href="#" class="lp-out"><span class="zh">退出</span><span class="en">Sign out</span></a></div>';
    const line = g.querySelector('.lp-sync');
    const hhmm = t => new Date(t).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false });
    const show = st => {
      line.textContent = !st ? '已登录：复习记录会同步。'
        : st.state === 'error' ? `同步失败（${st.error}），稍后再试。`
          : st.state === 'on' ? `复习记录已同步（${hhmm(st.at)}）。` : '正在同步……';
    };
    if (L) {
      L.onSync(st => {
        if (st.state === 'off') { g.replaceWith(account()); } else { show(st); }
      });
      show(L.syncStatus.state === 'off' ? { state: 'busy' } : L.syncStatus);
      L.sync(); // shared with the page's own sync call: one request at a time
    } else { show(null); }
    g.querySelector('.lp-out').addEventListener('click', e => {
      e.preventDefault();
      try { localStorage.removeItem(SYNC_KEY); localStorage.removeItem(PRIV_KEY); } catch { /* nothing stored */ }
      if (L) { L.signOut(); }
      location.reload();
    });
    return g;
  }

  function build(site) {
    const { groups, areas, pages } = site;
    const here = findHere(pages);
    const byUrl = Object.fromEntries(pages.map(p => [p.url, p]));
    const inMenu = p => p.menu !== false;
    const hasPriv = pages.some(p => p.priv);
    const t = (zh, en) => `<span class="zh">${esc(zh)}</span>${en ? `<span class="en">${esc(en)}</span>` : ''}`;
    const link = (p, sub) => `<a href="${esc(p.url)}" class="${sub ? 'sub' : ''} ${here && here.url === p.url ? 'here' : ''}">` +
      `<span class="zh${p.priv ? ' lp-priv' : ''}">${esc(p.zh)}</span><span class="en">${esc(p.en)}</span></a>`;
    // A page and, indented under it, its in-menu children.
    const withKids = list => list.filter(p => !p.parent || !list.includes(byUrl[p.parent]))
      .flatMap(p => [link(p), ...list.filter(c => c.parent === p.url).map(c => link(c, true))]).join('');

    const hereGroup = here?.group;
    let html = '<a class="lp-brand" href="/">中文学习</a>';
    for (const g of groups) {
      if (g.private && !hasPriv) { continue; }
      const items = pages.filter(p => inMenu(p) && (p.group === g.id || p.also === g.id));
      if (!items.length) { continue; }
      let menu;
      if (g.id === 'topics') {
        menu = '<div class="lp-menu wide">' + areas.map(a => {
          const inArea = items.filter(p => p.area === a.id);
          return inArea.length ? `<div><h4>${t(a.zh, a.en)}</h4>${withKids(inArea)}</div>` : '';
        }).join('') + `<a class="all" href="${g.hub}">${t('全部话题', 'All topics')}</a></div>`;
      } else {
        menu = `<div class="lp-menu">${withKids(items)}` +
          (g.hub && !items.some(p => p.url === g.hub) ? `<a class="all" href="${g.hub}">${t('全部', 'All')}</a>` : '') + '</div>';
      }
      html += `<div class="lp-group ${hereGroup === g.id ? 'current' : ''}">` +
        `<a class="lp-btn" href="${esc(g.hub)}">${t(g.zh, g.en)}</a>${menu}</div>`;
    }
    html += '<div class="lp-spacer"></div>';

    const bar = document.createElement('nav');
    bar.className = 'lp-bar'; bar.setAttribute('aria-label', '网站');
    bar.innerHTML = html;

    // The page's own controls move into the bar; every page gets the English switch.
    let ctrl = document.getElementById('controls');
    if (!ctrl) { ctrl = document.createElement('div'); ctrl.id = 'controls'; }
    if (!document.getElementById('enBtn')) {
      const b = document.createElement('button');
      b.className = 'btn-ctrl'; b.id = 'enBtn';
      b.onclick = () => body.classList.toggle('hide-en');
      ctrl.appendChild(b);
    }
    bar.appendChild(ctrl);
    bar.appendChild(account());

    // Breadcrumb: home > group > area > parent > page.
    let crumbs = '';
    if (here && here.url !== '/') {
      const g = groups.find(x => x.id === here.group);
      const parts = ['<a href="/">中文学习</a>'];
      if (g && g.hub !== here.url) { parts.push(`<a href="${esc(g.hub)}">${t(g.zh, g.en)}</a>`); }
      const a = here.area && areas.find(x => x.id === here.area);
      if (a) { parts.push(`<a href="${esc(g.hub)}#${a.id}">${t(a.zh, a.en)}</a>`); }
      const chain = [];
      for (let p = byUrl[here.parent]; p && chain.length < 5 && p.url !== g?.hub; p = byUrl[p.parent]) { chain.unshift(p); }
      parts.push(...chain.map(p => `<a href="${esc(p.url)}">${t(p.zh)}</a>`));
      // A page that shows one of many things (a radical, a deck) names it in the last
      // crumb: window.LP_CRUMB set before the bar is built, or an "lp-crumb" event after.
      // Until then a title that repeats the crumb before it (复习 › 复习) stays hidden.
      const prev = chain.length ? chain[chain.length - 1].zh : a ? a.zh : (g && g.hub !== here.url ? g.zh : '');
      const label = window.LP_CRUMB || here.zh;
      const last = `<span class="lp-last"${label === prev ? ' hidden' : ''}> › <b class="zh">${esc(label)}</b></span>`;
      crumbs = `<div class="lp-crumbs">${parts.join(' › ')}${last}</div>`;
    }
    body.insertAdjacentHTML('afterbegin', crumbs);
    body.prepend(bar);
    enLabel();

    // --lp-clear: how far the bar (+ breadcrumb) still reaches into the window, so fixed
    // rails (the lesson contents sidebar) start below it at the top and at 0 further down.
    const last = body.querySelector('.lp-crumbs') || bar;
    let queued = false;
    const clear = () => { queued = false;
      document.documentElement.style.setProperty('--lp-clear', `${Math.max(0, last.getBoundingClientRect().bottom)}px`); };
    const queue = () => { if (!queued) { queued = true; requestAnimationFrame(clear); } };
    addEventListener('scroll', queue, { passive: true }); addEventListener('resize', queue); clear();

    // Menus: open on hover, or on a tap of the group (a second tap follows the link).
    const gs = [...bar.querySelectorAll('.lp-group')];
    const close = () => gs.forEach(x => x.classList.remove('open'));
    for (const gr of gs) {
      gr.addEventListener('mouseenter', () => { close(); gr.classList.add('open'); });
      gr.addEventListener('mouseleave', () => gr.classList.remove('open'));
      gr.querySelector('.lp-btn').addEventListener('click', e => {
        if (matchMedia('(hover: none)').matches && !gr.classList.contains('open')) {
          e.preventDefault(); close(); gr.classList.add('open'); }
      });
    }
    document.addEventListener('click', e => { if (!bar.contains(e.target)) { close(); } });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') { close(); } });
    // A link to a private page (<a data-private hidden href="/class/...">) shows only once
    // the private list has loaded and names that page: signed out, it stays hidden.
    const privUrls = new Set(pages.filter(p => p.priv).map(p => p.url));
    document.querySelectorAll('a[data-private]').forEach(el => {
      if (privUrls.has(new URL(el.href, location.href).pathname)) { el.hidden = false; }
    });
    document.addEventListener('lp-crumb', e => {
      const l = body.querySelector('.lp-crumbs .lp-last');
      if (l) { l.querySelector('b').textContent = e.detail; l.hidden = false; }
    });
    window.lpSite = site;
    document.dispatchEvent(new CustomEvent('lp-site', { detail: site }));
  }

  load().then(build).catch(err => console.warn('nav: page list unavailable', err));
})();

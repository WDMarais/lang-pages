// A group page (/topics/ /script/ /sound/ /tools/) from the page list. The shell is
// <main id="hub" data-group="topics"></main>; shared/nav.js loads the list (public, plus
// the private half when signed in) and hands it over in the 'lp-site' event.
(() => {
  const root = document.getElementById('hub');
  const groupId = root.dataset.group;
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const t = (zh, en) => `<span class="zh">${esc(zh)}</span>${en ? ` <span class="en">${esc(en)}</span>` : ''}`;
  const deckUrl = p => (p.url.startsWith('/srs/') ? null : `/srs/words.html?deck=${encodeURIComponent(p.deck)}`);

  // Topics cards always show a picture (or the title large, until one exists); the plainer
  // group pages show one only when the page has a picture.
  function card(p, kids, compact) {
    const thumb = p.img
      ? `<div class="hub-thumb${/\.svg$/.test(p.img) ? ' contain' : ''}" style="background-image:url('${esc(p.img)}')"></div>`
      : compact ? '' : `<div class="hub-thumb glyph">${esc(p.zh)}</div>`;
    const subs = kids.length ? `<div class="hub-subs">${kids.map(k => `<a href="${esc(k.url)}">${t(k.zh)}</a>`).join('')}</div>` : '';
    const d = p.deck && deckUrl(p);
    const chips = [d ? `<a class="hub-chip deck" href="${esc(d)}">卡组</a>` : '',
      p.priv ? '<span class="hub-chip priv">私</span>' : ''].join('');
    return `<div class="hub-card" data-href="${esc(p.url)}" role="link" tabindex="0">${thumb}<div class="hub-body">` +
      `<div class="hub-title">${t(p.zh, p.en)}</div><div class="hub-desc">${esc(p.blurb)}</div>${subs}` +
      `${chips ? `<div class="hub-chips">${chips}</div>` : ''}</div></div>`;
  }

  // The landing page: one card per group, listing its pages as links.
  function renderHome(site) {
    const hasPriv = site.pages.some(p => p.priv);
    root.innerHTML = '<section class="hub-area"><div class="hub-groups">' + site.groups
      .filter(g => !g.private || hasPriv)
      .map(g => {
        const list = site.pages.filter(p => p.menu !== false && !p.parent && (p.group === g.id || p.also === g.id));
        return `<div class="hub-group" data-href="${esc(g.hub)}" role="link" tabindex="0">` +
          `<div class="hub-group-h">${t(g.zh, g.en)}${g.private ? '<span class="hub-chip priv">私</span>' : ''}</div>` +
          `<div class="hub-desc">${esc(g.blurb)}</div>` +
          `<div class="hub-subs">${list.map(p => `<a href="${esc(p.url)}">${t(p.zh)}</a>`).join('')}</div></div>`;
      }).join('') + '</div></section>';
  }

  function render(site) {
    if (groupId === 'home') { return renderHome(site); }
    const g = site.groups.find(x => x.id === groupId);
    const top = site.pages.filter(p => p.menu !== false && !p.parent && (p.group === groupId || p.also === groupId));
    const kidsOf = p => site.pages.filter(c => c.parent === p.url && c.menu !== false);
    const grid = (list, compact) => `<div class="hub-cards${compact ? ' compact' : ''}">${list.map(p => card(p, kidsOf(p), compact)).join('')}</div>`;
    let html = `<header class="hub-head"><h1>${t(g.zh, g.en)}</h1><p>${esc(g.blurb)}</p>`;
    if (groupId === 'topics') {
      const areas = site.areas.map(a => ({ ...a, list: top.filter(p => p.area === a.id) })).filter(a => a.list.length);
      html += `<nav class="hub-jump">${areas.map(a => `<a href="#${a.id}">${t(a.zh)}<span class="n">${a.list.length}</span></a>`).join('')}</nav></header>`;
      html += areas.map(a => `<section class="hub-area" id="${a.id}"><div class="hub-area-h">${t(a.zh)}` +
        `<span class="sub">${esc(a.blurb)}</span><span class="n">${a.list.length} 课</span></div>${grid(a.list)}</section>`).join('');
    } else {
      html += `</header><section class="hub-area">${grid(top, true)}</section>`;
    }
    root.innerHTML = html;
    if (location.hash) { document.getElementById(location.hash.slice(1))?.scrollIntoView(); }
  }

  const open = e => {
    const c = e.target.closest('.hub-card, .hub-group');
    if (!c || e.target.closest('a')) { return; }
    if (e.type === 'keydown' && e.key !== 'Enter') { return; }
    location.href = c.dataset.href;
  };
  root.addEventListener('click', open);
  root.addEventListener('keydown', open);
  if (window.lpSite) { render(window.lpSite); }
  else { document.addEventListener('lp-site', e => render(e.detail), { once: true }); }
})();

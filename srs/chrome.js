// The header both reviewers share (srs/letters.html, srs/words.html):
//   ← (the /srs/ hub) · the deck's name · its progress (#stats) · ⋯ menu
// The ⋯ menu holds what is rarely used: the deck's own settings (#menuExtra, filled by the
// reviewer), Export/Import of the log, and the storage warning's advice.
// LPChrome.init({onImport}) wires Export/Import; onImport runs after a successful import,
// and after a sync with the box pulls in events from another device. The menu also
// says whether this browser syncs (shared/events.js), with a sign-in / sign-out link.

(function (root) {
  const L = root.LPEvents;
  const $ = (id) => document.getElementById(id);

  function init(opts) {
    $('exportBtn').addEventListener('click', () => {
      const blob = new Blob([L.exportJSON()], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `lang-pages-events-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(a.href);
    });
    $('importFile').addEventListener('change', async (e) => {
      const file = e.target.files[0];
      if (!file) {
        return;
      }
      try {
        alert(`Imported ${L.importJSON(await file.text())} new event(s).`);
        if (opts && opts.onImport) {
          opts.onImport();
        }
      } catch (err) {
        alert('Import failed: ' + err.message);
      }
      e.target.value = '';
    });
    // The menu closes on a click elsewhere or Escape.
    const menu = document.querySelector('.srs-menu');
    document.addEventListener('click', (e) => {
      if (menu.open && !menu.contains(e.target)) {
        menu.open = false;
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        menu.open = false;
      }
    });
    syncLine(opts);
    if (!L.persistent) {
      $('warn').hidden = false;
      $('warn').textContent = 'This browser is not keeping storage for this page: reviews will be lost when it closes. Export the log (⋯) before leaving.';
    }
  }

  // "Synced as X · sign out" or "This browser only · sign in to sync"; sign-in goes
  // through the owner login and comes back to this page.
  function syncLine(opts) {
    const body = document.querySelector('.srs-menu-body');
    if (!body || !L.sync) {
      return;
    }
    const line = document.createElement('p');
    line.className = 'srs-sync';
    body.append(line);
    const show = (st) => {
      line.textContent = '';
      const link = document.createElement('a');
      if (st.state === 'off') {
        line.append('Reviews: this browser only · ');
        link.href = '/api/login?next=' + encodeURIComponent(location.pathname + location.search);
        link.textContent = 'sign in to sync';
      } else {
        const when = st.at ? new Date(st.at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '';
        line.append(st.state === 'error' ? `Sync failed (${st.error}) · ` : `Synced as ${st.user} ${when} · `);
        link.href = '#';
        link.textContent = 'sign out';
        link.addEventListener('click', (e) => {
          e.preventDefault();
          L.signOut();
        });
      }
      line.append(link);
    };
    L.onSync((st) => {
      show(st);
      if (st.got && opts && opts.onImport) {
        opts.onImport();
      }
    });
    show(L.syncStatus);
    L.sync();
  }

  function setTitle(text, lang) {
    $('deckTitle').textContent = text;
    if (lang) {
      $('deckTitle').lang = lang;
    }
  }

  root.LPChrome = { init, setTitle };
})(typeof self !== 'undefined' ? self : this);

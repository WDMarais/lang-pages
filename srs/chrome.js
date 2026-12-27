// The header both reviewers share (srs/letters.html, srs/words.html):
//   ← (the /srs/ hub) · the deck's name · its progress (#stats) · ⋯ menu
// The ⋯ menu holds what is rarely used: the deck's own settings (#menuExtra, filled by the
// reviewer), Export/Import of the log, and the storage warning's advice.
// LPChrome.init({onImport}) wires Export/Import; onImport runs after a successful import,
// and after a sync with the box pulls in events from another device. The menu also
// says whether this browser syncs (shared/events.js), with a sign-in / sign-out link.
// Card notes: given opts.card() (the card on screen: {set, face, label} or null) and
// opts.previous() (the card just rated), the header gets a ✎ button and the `n` key: a
// one-line note on the card, Enter saves (a card-note event, synced like reviews), Esc
// cancels, and the review carries on. The menu links to /srs/notes.html, where they're
// circled back to in a batch.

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
    takesLine();
    notesLink();
    if (opts && opts.card) {
      noteBox(opts);
    }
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

  // "🎙 12 takes · 3.4 of 500 MB on the server" in the menu (pages that load clips.js), and
  // a warning in the header bar once the box's take storage is 90% used or refused one.
  function takesLine() {
    const C = root.LPClips;
    const body = document.querySelector('.srs-menu-body');
    if (!C || !C.supported || !body) {
      return;
    }
    const line = document.createElement('p');
    line.className = 'srs-takes';
    body.append(line);
    const warn = document.createElement('span');
    warn.className = 'srs-takes-warn';
    warn.hidden = true;
    const bar = document.querySelector('.srs-bar');
    if (bar) {
      bar.insertBefore(warn, document.querySelector('.srs-menu'));
    }
    const mb = (b) => (b / 1048576).toFixed(b < 10485760 ? 1 : 0);
    const show = () => {
      const st = C.status;
      const parts = [`🎙 ${st.takes} take${st.takes === 1 ? '' : 's'}`];
      if (st.server) {
        parts.push(`${mb(st.server.bytes)} of ${mb(st.server.quota)} MB on the server`);
      }
      if (st.pending) {
        parts.push(`${st.pending} on this device only`);
      }
      const near = C.nearFull();
      line.textContent = parts.join(' · ');
      line.classList.toggle('warn', near);
      warn.hidden = !near;
      if (near) {
        const msg = st.full
          ? 'Server storage for takes is full: new takes stay on this device.'
          : `Server storage for takes is ${Math.round((100 * st.server.bytes) / st.server.quota)}% full.`;
        warn.textContent = st.full ? '🎙 full' : '🎙 ' + msg.match(/\d+%/)[0];
        warn.title = msg;
        line.textContent += ' · ' + msg;
      }
    };
    document.addEventListener('lp-clips', show);
    show();
    C.refresh();
    micPicker(C, body);
  }

  // "Mic: [Default ▾]" under the takes line, filled each time the menu opens (device names
  // only show once the page has had the mic). Bluetooth headphones go tinny while their
  // own mic is open, so a laptop mic is worth picking.
  function micPicker(C, body) {
    const sel = document.createElement('select');
    sel.className = 'srs-mic';
    sel.setAttribute('aria-label', 'Microphone for takes');
    const label = document.createElement('label');
    label.className = 'srs-mic-row';
    label.append('🎙 Mic: ', sel);
    body.append(label);
    const fill = async () => {
      const list = await C.mics().catch(() => []);
      const want = C.micId();
      sel.textContent = '';
      sel.append(new Option('System default', ''));
      for (const m of list) {
        sel.append(new Option(m.label, m.id));
      }
      sel.value = list.some((m) => m.id === want) ? want : '';
    };
    sel.addEventListener('change', () => C.setMic(sel.value));
    const menu = document.querySelector('.srs-menu');
    if (menu) {
      menu.addEventListener('toggle', () => menu.open && fill());
    }
    fill();
  }

  function openNotes() {
    return L.notes ? L.notes().filter((n) => !n.done).length : 0;
  }

  function notesLink() {
    const body = document.querySelector('.srs-menu-body');
    if (!body || !L.notes) {
      return;
    }
    const a = document.createElement('a');
    a.className = 'btn-ctrl';
    a.href = 'notes.html';
    const show = () => {
      const n = openNotes();
      a.textContent = `✎ Card notes${n ? ` (${n} open)` : ''}`;
    };
    show();
    document.addEventListener('lp-note', show);
    L.onSync(show);
    body.insertBefore(a, $('exportBtn'));
  }

  // The ✎ box: one line under the header. It notes the card on screen; "↶" switches it to
  // the card just rated (the thought often comes as the next card appears).
  function noteBox(opts) {
    const bar = document.querySelector('.srs-bar');
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'srs-note-btn';
    btn.title = 'Note on this card (n)';
    btn.setAttribute('aria-label', 'Note on this card');
    btn.textContent = '✎';
    bar.insertBefore(btn, document.querySelector('.srs-menu'));

    const form = document.createElement('form');
    form.className = 'srs-notebox';
    form.hidden = true;
    const on = document.createElement('div');
    on.className = 'srs-note-on';
    const input = document.createElement('input');
    input.type = 'text';
    input.placeholder = 'redesign as… / why it slips…';
    input.setAttribute('aria-label', 'Note');
    input.lang = 'en';
    form.append(on, input);
    bar.after(form);
    const toast = document.createElement('p');
    toast.className = 'srs-note-toast';
    toast.hidden = true;
    form.after(toast);

    let target = null;
    const describe = () => {
      on.textContent = '';
      on.append('✎ ', target ? target.label : '(no card)');
      const prev = opts.previous && opts.previous();
      if (prev && (!target || prev.face !== target.face)) {
        const sw = document.createElement('button');
        sw.type = 'button';
        sw.className = 'srs-note-prev';
        sw.textContent = `↶ ${prev.label}`;
        sw.title = 'Note the card you just rated instead';
        sw.addEventListener('click', () => {
          target = prev;
          describe();
          input.focus();
        });
        on.append(' ', sw);
      }
    };
    const open = () => {
      target = opts.card() || (opts.previous && opts.previous());
      describe();
      form.hidden = false;
      input.focus();
    };
    const close = () => {
      form.hidden = true;
      input.value = '';
      input.blur();
    };
    btn.addEventListener('click', () => (form.hidden ? open() : close()));
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        close();
      }
    });
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (text && target) {
        L.append('card-note', { set: target.set, face: target.face, label: target.label, text });
        document.dispatchEvent(new Event('lp-note'));
        toast.textContent = `✎ noted on ${target.label}`;
        toast.hidden = false;
        clearTimeout(toast.timer);
        toast.timer = setTimeout(() => (toast.hidden = true), 1800);
      }
      close();
    });
    document.addEventListener('keydown', (e) => {
      if ((e.key === 'n' || e.key === 'N') && !e.ctrlKey && !e.metaKey && !e.altKey
        && !(e.target.closest && e.target.closest('input, textarea, select')) && form.hidden) {
        e.preventDefault();
        open();
      }
    });
  }

  function setTitle(text, lang) {
    $('deckTitle').textContent = text;
    if (lang) {
      $('deckTitle').lang = lang;
    }
  }

  root.LPChrome = { init, setTitle };
})(typeof self !== 'undefined' ? self : this);

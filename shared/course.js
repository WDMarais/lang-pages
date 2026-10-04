// Course-column kit: what a course add-on's private page (addons/<name>/web/) shares
// when it renders its column through cards3.js's registerColumn hook — the coding
// (real meaning → green ✓, transfers; shape mnemonic → red-dashed + line-icon) and
// the line-icons themselves (our own art, keyed by the thing drawn; /ui/ shows them
// all). Each add-on's column.js holds its own views. No public card uses this.

// ── Mnemonic line-icons for a course's shape-mnemonic names ──
const ICONS = {
  ground: '<path d="M5 28 H35"/><path d="M13 28 Q20 18 27 28"/><path d="M9 28 v-3"/><path d="M31 28 v-3"/>',
  slide:  '<path d="M11 33 V13 H15"/><path d="M15 13 C24 13 22 33 31 33"/><path d="M8 33 H34"/><path d="M7 19 H11"/><path d="M7 24 H11"/>',
  drop:   '<path d="M20 6 C20 6 9 21 9 28 a11 11 0 0 0 22 0 C31 21 20 6 20 6 Z"/>',
  barb:   '<circle cx="25" cy="7.3" r="2.3"/><path d="M25 9.6 V20.5 A6.5 6.5 0 1 1 12 20.5 L13.5 13"/><path d="M13.5 13 L8.5 15.5"/>',
  fins:   '<path d="M6 20 C13 12 27 12 33 20 C27 28 13 28 6 20 Z"/><path d="M6 20 L1 15 L3 20 L1 25 Z"/><circle cx="27" cy="18" r="1.3"/><path d="M17 12 l3 -5 l3 5"/>',
  lid:    '<path d="M6 27 a14 9 0 0 1 28 0 Z"/><path d="M5 27 H35"/><path d="M20 14 v-4"/>',
  prison: '<path d="M9 9 H31 V33 H9 Z"/><path d="M16 9 V33"/><path d="M23 9 V33"/>',
  cross:  '<path d="M16 7 H24 V16 H33 V24 H24 V33 H16 V24 H7 V16 H16 Z"/>',
  gun:    '<path d="M7 13 H32 V19 H21 L18 31 H12 L15 19 H7 Z"/><path d="M16 19 q2 4 5 1"/><path d="M26 13 V10 H30 V13"/>',
  toe:    '<ellipse cx="18" cy="27" rx="8" ry="5"/><circle cx="13" cy="15" r="3"/><circle cx="20" cy="12" r="2.6"/><circle cx="26" cy="15" r="2.1"/>',
  tv:     '<path d="M6 15 H30 V31 H6 Z"/><path d="M10 19 H26 V28 H10 Z"/><path d="M14 15 L9 6"/><path d="M22 15 L27 6"/><path d="M13 31 v3"/><path d="M23 31 v3"/>',
};
function mnemonic(name) {
  return html`<svg class="sc-mnemonic" viewBox="0 0 40 40" aria-hidden="true">${raw(ICONS[name] || '')}</svg>`;
}

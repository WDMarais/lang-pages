// Render the IconPark icons the word decks name into shared/icons/park/<name>.svg.
//
//   node scripts/icon-park.mjs        (then python3 data/build-word-deck.py, or data/build.py)
//
// A deck item's `icon` (data/decks/<deck>.json) names an IconPark icon (ByteDance,
// Apache-2.0; https://github.com/bytedance/IconPark, the @icon-park/svg dev dependency).
// For a screen word (暂停, 静音, 点赞) the icon is what you see on the screen, so it is the
// referent's picture, and build-word-deck puts it first in the card's photos. Icons no
// deck names any more are removed, so the folder holds just what the decks use.
import { readdirSync, readFileSync, writeFileSync, mkdirSync, copyFileSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'shared/icons/park');
const require = createRequire(import.meta.url);
const park = require('@icon-park/svg');
const pkg = dirname(require.resolve('@icon-park/svg/package.json'));
const known = new Set(require('@icon-park/svg/icons.json').map((i) => i.name));

// kebab name (scan-code) → the package's export (ScanCode)
const exportName = (name) => name.split('-').map((s) => s[0].toUpperCase() + s.slice(1)).join('');

const decks = join(ROOT, 'data/decks');
const want = new Map(); // icon → decks naming it
for (const f of readdirSync(decks).filter((n) => n.endsWith('.json'))) {
  for (const it of JSON.parse(readFileSync(join(decks, f), 'utf8')).items) {
    if (it.icon) {
      want.set(it.icon, [...(want.get(it.icon) || []), f]);
    }
  }
}

const bad = [...want.keys()].filter((n) => !known.has(n) || !park[exportName(n)]);
if (bad.length) {
  console.error(`not an IconPark icon: ${bad.join(' ')}`);
  process.exit(1);
}

mkdirSync(OUT, { recursive: true });
copyFileSync(join(pkg, 'LICENSE'), join(OUT, 'LICENSE'));
for (const name of want.keys()) {
  const svg = park[exportName(name)]({ theme: 'outline', size: '96', fill: '#333', strokeWidth: 3 });
  writeFileSync(join(OUT, `${name}.svg`), svg.replace(/^<\?xml[^>]*\?>/, '') + '\n');
}
const gone = readdirSync(OUT).filter((n) => n.endsWith('.svg') && !want.has(n.slice(0, -4)));
for (const n of gone) {
  rmSync(join(OUT, n));
}
console.log(`${want.size} icon(s) in shared/icons/park/${gone.length ? `; removed ${gone.join(' ')}` : ''}`);

# Atoms art: our own SVG pictures for anchor words

Anchor words (docs/graph-order-test.md section H) need a picture. Emoji were the stand-in.
Photos are personal and local (scripts/fetch-anchor-photos.py). These are our own drawings,
so they're ours to commit and ship.

## What a picture is

- One recognisable, general instance of the word. Draw a door, not a particular door.
- Drawn in a traditional art style of the word's culture, with the culture's version of
  the thing where it has one:
  - чай: a tea glass in a podstakannik, not a mug;
  - гриб: a boletus, the mushroom you go picking;
  - قَهْوَة: a dallah and finjan, not an espresso cup.
- No text in the picture. The card supplies the word.

## Styles

Russian, one of:
- **Khokhloma**: black ground; red, gold and a little green; curling "травка" grass strokes.
- **Lubok**: a hand-coloured woodcut. Cream paper, heavy black outline, flat red, ochre and
  green fills, hatching, and a double-ruled frame.
- **Gzhel**: cobalt brush strokes on white, petal and teardrop strokes, and a blue rope
  border.

Arabic:
- **Tile and geometry**: a sand ground and a frame of lapis, turquoise and gold; an
  eight-point star (two squares) as the stock ornament; pointed arches.
- **Miniature**: flat colour, dunes and sky in bands, gold accents, patterned cloth.

## Format

- Authored files go in `data/atoms/<lang>/art/<slug>.svg`. The slug is the anchor's
  transliteration in ASCII, lowercase, with no diacritics (arbúz → arbuz, ǧamal → gamal).
- viewBox `0 0 200 200`, a rounded ground (`rx` 16), and flat shapes.
- Self-contained: no `<script>`, no `<image>`, no external `href`, no fonts. Keep each file
  under 12 KB.
- `data/build-atoms.py` checks all of that, copies each picture to `atoms/<lang>/art/`, and
  stamps `art` on its anchor. The review page shows the picture after the card is turned,
  beside any local photo. The emoji is the fallback.

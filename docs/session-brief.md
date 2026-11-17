# Parallel session brief

You are one of several Claude sessions running at once, each on its own branch and
worktree (`scripts/worktree.sh`). One session in the main checkout is the
**integrator**: it merges the branches, and the user pushes and deploys once for the
lot. The plan and the scopes are on the board item
`/home/sitrosi/.orient/vaults/personal/board/lang-pages-kangxi/parallel-run-1.md`;
read it, then the board cards (`kx-NNN.md`) in your scope. (How the whole setup fits
together: `docs/parallel-sessions.md`.)

## Your scope

Each run's board item (`parallel-run-N.md`) names the sessions and their scopes; it
overrides the table below, which is run 1's and stays as an example.

| session     | cards (Kangxi no.)                                              | you own                          |
|-------------|-----------------------------------------------------------------|----------------------------------|
| `motion`    | E clips with walker(): 034 夂, 035 夊, 054 廴, 060 彳, 162 辵, 105 癶, 133 至; then 136 舛, 077 止, 103 疋 | `data/clip-families/motion.py`   |
| `oneoff`    | E one-off SVGs: 037 大, 042 小, 081 比, 168 長, 056 弋, 161 辰, 192 鬯, 189 高 | `data/clip-families/oneoff.py`   |
| `photos`    | D/H Commons fetches into the draft pool: 058 彐, 067 文, 070 方, 126 而, 151 豆, 160 辛, 167 金, 171 隶, 177 革, 186 香, 144 行, 041 寸, 068 斗, 127 耒, 159 車, 113 示, 155 赤, 166 里, 178 韋, 063 戶, 065 支, 132 自 | its cards' entries in `draft/kangxi/gallery.json` |
| `sentences` | F sentence-only cards: 049 己, 071 无, 080 毋, 083 氏, 101 用, 175 非, 138 艮, 165 釆 | its sentences and `ceiling: sentence` notes |

Stay inside it. If a card needs something outside your scope (a shared helper changed,
another family's clip), write a log note on the card and leave it for the integrator.

## Where things go

- **Clips:** in your family file only, never in `data/clips.py`. It runs in clips.py's
  namespace after the built-in clips, so the helpers are just there (`svg()`, `text()`,
  `walker()`, `walk_css()`, `foot()` …):

      CLIPS.update({"follow-behind/walk": follow_behind()})
      CAPTIONS.update({"follow-behind/walk": {"cn": "…", "jp": "…", "en": "…"}})
      LEADS |= {"follow-behind"}

  A helper that several families want stays in your file; say so in a log note and
  the integrator moves it into clips.py afterwards. Then `python3 data/clips.py --apply`
  and `python3 data/build.py`.
- **Photos:** Commons only, with `WIKIMEDIA_CONTACT=https://lang.wdmarais.dev` as always,
  never an email. Fetch into the draft pool; don't tier, fold or pick leads: the user does
  that afterwards in edit mode.
- **Sentences:** true, checkable claims (one CN + one JP), `checked:false`, with the seg
  set by hand where jieba splits badly (`uv run data/sentences.py` segments and links).
  Set `"ceiling": "sentence"` on the radical's entry in `draft/kangxi/notes.json` by hand
  (keyed by the radical number, e.g. `"49"`; see `"149"` for an example). Leave the
  rest of the entry alone.
- Keep each change to its own records. Shared JSON (`data/referents.json`,
  `data/sentences.json`, `draft/kangxi/notes.json`, `draft/kangxi/gallery.json`) is merged by
  record, so adding your own records merges clean. Don't reorder or reformat other
  records.

## Rules

- **Commit on your branch only**, staged by explicit path (never `git add -A`), with
  generated outputs alongside their source, ending with your Co-Authored-By line. Commit
  in `addons/` too if a build changes it.
- **No push, no deploy, no merge into main.** The integrator does those.
- **Board:** set `claimed: claude/<model>@<session id>` on the cards you take, and add
  log notes. Tick a card's box when its work is committed. Never change `state`. Don't
  commit the vault.
- **Your own dev server only**, on the port `worktree.sh new` printed:
  `python3 scripts/dev-server.py <port>`. :8765 is the main checkout's.
- Draft links on the cards point at :8765; use your own port instead:
  `http://localhost:<port>/draft/kangxi/<n>/`.
- The gate (`python3 data/check-source.py`, last step of build.py) must say `0 error(s)`
  before each commit.
- The user cares about visual quality: muted context objects, good contrast, large
  text. Render every clip you draw (`rsvg-convert -w 400 …`) and look at it before you
  show it.

## Done when

- Every card in scope is either committed on your branch or has a log note saying why
  not.
- `git status` is clean in the worktree and in its `addons/`.
- Your questions are on the **review page**, http://localhost:8765/review/, not in a list
  of links. It finds the radicals your branch changed by itself (diffing kangxi.json, the
  draft gallery and notes, and sentences against main) and shows the new images and
  sentences inline. You only add the question for each one, with pick buttons:

      python3 scripts/review.py ask 37 "Drawing or a photo as the lead?" -o drawing -o "a photo"
      python3 scripts/review.py changes    # check what the page will show for your branch

  Your last message is then short: how many cards, and "review at
  http://localhost:8765/review/ (tab <name>)". When the user says the picks are in,
  `python3 scripts/review.py picks` prints them (a pick plus an optional note per
  radical). Apply them and commit, then tell the integrator the branch is ready (a log
  note on parallel-run-1.md).

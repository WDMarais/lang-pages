# /// script
# requires-python = ">=3.10"
# dependencies = ["jieba==0.42.1"]
# ///
"""A game's Chinese text as a word list: frequency, what the graph already knows, topic families.

The game's text is a word *source*, not site content: this reads it from the user's own
install and writes everything to a private store (~/.lang-pages/games/<game>/ by default),
never into the repo or anything the deploy serves. Pages built afterwards use the site's
own photos and sentences; only the word list comes from the game.

Input is a folder of language sheets in the Unity/LanguageSupport format
(<entries><entry name="KEY">text</entry>…</entries>, one file per sheet), e.g. the dump the
Hollow Knight LanguageSupport mod writes under hollow_knight_Data/Managed/Mods/LanguageSupport/
LanguageSupport/ZH/. An EN folder beside it, keyed the same, gives each word an in-game example.

    uv run data/game-vocab.py hollow-knight "/mnt/c/…/LanguageSupport/LanguageSupport/ZH"

Writes words.tsv (one row per word), glyphs.tsv (one row per character, with the coverage
curve), sheets.tsv (coverage per sheet) and report.md (the summary). Glosses come from
CC-CEDICT (CC BY-SA 4.0, cached at ~/.cache/lang-pages/cedict/cedict.txt).
"""
import collections
import html
import json
import re
import sys
from pathlib import Path

import jieba

ROOT = Path(__file__).resolve().parent.parent
CEDICT = Path.home() / ".cache/lang-pages/cedict/cedict.txt"
SKIP_SHEETS = {"Credits List", "Backer Messages", "Credits", "Backer", "Deprecated"}   # names or unused text
HAN = re.compile(r"[㐀-鿿]")

# First-pass topic families, matched on the CC-CEDICT gloss (whole words). Deliberately
# rough: it sorts the long tail so a human reads families, not 3000 rows; refine by hand.
FAMILIES = {
    "bugs": "insect bug beetle moth butterfly fly wasp hornet bee ant worm maggot larva grub spider mantis "
            "centipede millipede mosquito snail slug cocoon caterpillar cicada locust cricket flea louse tick "
            "jellyfish scorpion dragonfly firefly termite weevil aphid",
    "body & shell": "shell carapace wing horn claw pincer mask antenna antennae fang tail scale husk skin bone "
                    "eye eyes head limb leg legs belly body corpse",
    "gems & materials": "gem jewel crystal jade ore stone rock pearl metal gold silver iron steel copper salt "
                        "coin coins money mineral glass amber charm egg",
    "weapons & tools": "sword blade nail needle spear lance hammer shield bow arrow weapon armor armour lantern "
                       "key tool hook rope chain thread silk axe knife dagger pick",
    "places": "cave cavern tunnel mine city kingdom garden temple palace well swamp lake ruins tower bridge "
              "nest tomb grave abyss peak cliff shore sea village town road path chamber hall throne waterway "
              "sewer arena colosseum station basin",
    "nature & forces": "fungus mushroom moss root flower leaf rain water acid fog mist light dark darkness "
                       "dream void soul spirit wind dust fire flame shadow infection plague disease",
    "people & roles": "king queen knight warrior hunter merchant scholar priest mother father child son daughter "
                      "lord master servant guard soldier pilgrim traveler traveller wanderer sage witch god "
                      "goddess ruler maiden",
    "interface": "save load menu setting settings volume screen resolution button keyboard controller option "
                 "options quit continue game language display brightness subtitle subtitles achievement "
                 "pause confirm cancel select default reset audio sound music key slot insert inventory map "
                 "equip view hold press quality performance configure",
}
# interface words are the ones the game's own menus use, whatever their gloss
UI_SHEETS = {"UI", "MainMenu", "Prompts", "StagMenu"}
MENU_ONLY = {"MainMenu"}   # HK's "UI" sheet also carries charm and item text, so only this one is pure menu
FAM_OF = {w: fam for fam, words in FAMILIES.items() for w in words.split()}


def read_sheets(folder):
    """{sheet: {key: text}} with markup stripped (tags arrive escaped, as &lt;br&gt;)."""
    out = {}
    for f in sorted(Path(folder).glob("*.txt")):
        if f.stem in SKIP_SHEETS:
            continue
        raw = f.read_text(encoding="utf-8-sig")
        out[f.stem] = {k: re.sub(r"<[^>]+>", " ", html.unescape(v))
                       for k, v in re.findall(r'<entry name="([^"]+)">(.*?)</entry>', raw, re.S)}
    return out


def load_cedict():
    d = {}
    if not CEDICT.exists():
        return d
    for line in CEDICT.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\S+) (\S+) \[([^\]]+)\] /(.*)/$", line)
        if m:
            d.setdefault(m.group(2), (m.group(3), m.group(4).replace("/", "; ")))
    return d


def family(gloss):
    # the first sense only: later senses drag in 暴怒 "to fly into a rage" as a bug
    first = re.sub(r"\([^)]*\)|CL:\S+", "", gloss.split(";")[0])
    for w in re.findall(r"[a-z]+", first.lower()):
        if w in FAM_OF:
            return FAM_OF[w]
    return ""


def main(game, zh_folder, out=None):
    out = Path(out or Path.home() / ".lang-pages/games" / game)
    out.mkdir(parents=True, exist_ok=True)
    zh = read_sheets(zh_folder)
    en_dir = Path(zh_folder).with_name("EN")
    en = read_sheets(en_dir) if en_dir.is_dir() else {}
    cedict = load_cedict()
    known_glyphs = {p.stem for p in (ROOT / "data/symbols").glob("*.json")}
    known_words = {w["surface"] for w in json.loads((ROOT / "data/words.json").read_text(encoding="utf-8"))["words"]
                   if w.get("audience") != "jp"}

    wc, wsheets, wex = collections.Counter(), collections.defaultdict(set), {}
    gc = collections.Counter()
    sheet_stats = []
    for sheet, entries in zh.items():
        s_tok = s_known = 0
        for key, text in entries.items():
            for ch in HAN.findall(text):
                gc[ch] += 1
                s_tok += 1
                s_known += ch in known_glyphs
            for w in jieba.cut(text):
                if HAN.search(w):
                    wc[w] += 1
                    wsheets[w].add(sheet)
                    if w not in wex:
                        wex[w] = (sheet, key, text.strip()[:80], en.get(sheet, {}).get(key, "").strip()[:120])
        sheet_stats.append((sheet, len(entries), s_tok, s_known))

    total = sum(gc.values())
    # the coverage curve: glyphs in frequency order, the graph's own first
    order = sorted(gc, key=lambda c: (c not in known_glyphs, -gc[c]))
    cum, rows_g = 0, []
    for i, c in enumerate(order, 1):
        cum += gc[c]
        py, gl = cedict.get(c, ("", ""))
        rows_g.append((c, gc[c], "yes" if c in known_glyphs else "", f"{cum / total:.4f}", py, gl[:80]))

    def status(w):
        if w in known_words:
            return "word"
        return "glyphs" if all(c in known_glyphs for c in HAN.findall(w)) else ""

    rows_w = []
    for w, n in wc.most_common():
        py, gl = cedict.get(w, ("", ""))
        sh, key, zx, ex = wex[w]
        f_ = family(gl)
        if f_ == "interface":   # a menu-ish gloss counts only where the menus use it
            f_ = "interface" if wsheets[w] & UI_SHEETS else ""
        elif wsheets[w] <= MENU_ONLY:
            f_ = "interface"
        rows_w.append((w, n, len(wsheets[w]), status(w), f_, py, gl[:100], f"{sh}:{key}", zx, ex))

    def tsv(path, head, rows):
        path.write_text("\t".join(head) + "\n" + "".join(
            "\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in r) + "\n" for r in rows), encoding="utf-8")

    tsv(out / "words.tsv", ["word", "count", "sheets", "known", "family", "pinyin", "gloss", "first_at", "zh", "en"], rows_w)
    tsv(out / "glyphs.tsv", ["glyph", "count", "in_graph", "cum_coverage", "pinyin", "gloss"], rows_g)
    tsv(out / "sheets.tsv", ["sheet", "entries", "hanzi", "glyph_coverage"],
        [(s, e, t, f"{k / t:.3f}" if t else "") for s, e, t, k in sorted(sheet_stats, key=lambda x: -x[2])])

    # the summary
    kg = sum(n for c, n in gc.items() if c in known_glyphs)
    wtot = sum(wc.values())
    kw = sum(n for w, n in wc.items() if status(w) == "word")
    kgw = sum(n for w, n in wc.items() if status(w))
    n_known = sum(1 for c in gc if c in known_glyphs)

    def need(p):   # new glyphs (in frequency order) to reach p of all Hanzi
        for i, r in enumerate(rows_g[n_known:], 1):
            if float(r[3]) >= p:
                return i
        return len(rows_g) - n_known

    fam = collections.defaultdict(list)
    for r in rows_w:
        if not r[3] and r[4]:
            fam[r[4]].append(r)
    L = [f"# {game}: the Chinese text as a word list", "",
         f"- {sum(len(e) for e in zh.values())} entries in {len(zh)} sheets (credits and backer names left out).",
         f"- {total} Hanzi, {len(gc)} distinct. The graph has {n_known} of them, covering {kg / total:.1%} of the text.",
         f"- {wtot} words, {len(wc)} distinct. {kw / wtot:.1%} of word tokens are words in the graph;"
         f" {kgw / wtot:.1%} are words whose glyphs are all in the graph.",
         f"- New glyphs needed, most frequent first: {need(.8)} for 80% of the text, {need(.9)} for 90%,"
         f" {need(.95)} for 95%, {need(.98)} for 98%.", "",
         "## Sheets, by size", "", "| sheet | entries | Hanzi | glyph coverage |", "|---|---|---|---|"]
    L += [f"| {s} | {e} | {t} | {k / t:.0%} |" for s, e, t, k in sorted(sheet_stats, key=lambda x: -x[2]) if t]
    L += ["", "## Most frequent glyphs not in the graph", "",
          " ".join(f"{r[0]}({r[1]})" for r in rows_g[n_known:n_known + 80]), "",
          "## Topic families (words whose glyphs aren't all in the graph; first pass on the gloss)", ""]
    for f_ in FAMILIES:
        rs = fam.get(f_, [])
        L += [f"### {f_}: {len(rs)} words, {sum(r[1] for r in rs)} tokens", "",
              ", ".join(f"{r[0]} {r[6].split(';')[0]} ({r[1]})" for r in rs[:40]), ""]
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {out}/report.md, words.tsv, glyphs.tsv, sheets.tsv")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:4])

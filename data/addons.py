#!/usr/bin/env python3
"""Add-on discovery: the core build's one door to course-specific layers.

An add-on is a directory addons/<name>/ holding an addon.py. The core imports
nothing from it by name; it finds whatever is checked out there. addons/ is its own
private repo (WDMarais/lang-pages-addons), cloned in and gitignored by the core —
left out, the core builds the same public site without it. Contract, all module-level:

  ORDER    int — registry order (tier rows, overlays, emitted card fields)
  PROGRAM  the program's source name ("wanikani")
  TIERS    tier rows for symbols_io.PROGRAM_TIERS
  overlay()                 → {"glyphs": {…}, "words": {…}[, "derived": True]}
  check(rep, syms, words)   optional — the add-on's own source checks, for check-source
  MENTIONS optional regex — the course's names; check-source errors if any authored
           symbol/word text matches (the public core never names a course)
  TAGS     optional path — the hand-authored overlay file overlay() reads; ingest
           tools (add-words.py --tag) append to it. Absent = derived, never written
  DECK     optional path — build-pages writes the add-on's level-grouped card deck
           there (its web/ page, served only behind the private login)
"""
import importlib.util

from paths import ROOT

ADDONS = ROOT / "addons"
_cache = None


def discover():
    """The add-on modules present under addons/, in ORDER."""
    global _cache
    if _cache is None:
        mods = []
        for path in sorted(ADDONS.glob("*/addon.py")):
            spec = importlib.util.spec_from_file_location(f"addon_{path.parent.name}", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mods.append(mod)
        _cache = sorted(mods, key=lambda m: m.ORDER)
    return _cache

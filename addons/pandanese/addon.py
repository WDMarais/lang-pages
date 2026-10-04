"""Pandanese add-on: PD's tags on our glyphs and words, authored by hand in
tags.json (PD has no API). Same contract as addons/wanikani (data/addons.py);
standard library only — this directory is meant to become its own (private) repo.
"""
import json
from pathlib import Path

TAGS = Path(__file__).resolve().parent / "tags.json"

ORDER = 20
PROGRAM = "pandanese"

# Tier rows for the core registry (symbols_io.PROGRAM_TIERS documents the columns).
TIERS = [
    {"source": "pandanese", "role": "radical", "lang": "cn", "card": "pd",
     "nest": None, "fields": ["name", "level", "kind", "icon"]},
    {"source": "pandanese", "role": "character", "lang": "cn", "card": "pdc",
     "nest": "character", "fields": ["name", "kind", "level"]},
]


def overlay():
    """tags.json as is: {"glyphs": {glyph: [tier entry…]}, "words": {"surface@aud": {…}}}."""
    return json.loads(TAGS.read_text(encoding="utf-8"))

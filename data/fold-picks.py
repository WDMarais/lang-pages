#!/usr/bin/env python3
"""Fold a pick-page export ({picks: {key: {lead, keep, none}}}) into data/referents.json.

Each picked Commons file goes through fetch-referent.py's fetch_title: the licence guard
(PD / CC0 / CC BY / CC BY-SA only), WebP via imaging.to_shipped into shared/referents/,
credit + licence + source recorded. Per key, the ★ lead is fetched first, so on a key with
no images yet it becomes images[0] (the one that stands alone); a key that already has
images keeps its order and is named in the summary. Keys that are not graph referents
(page-only sets such as ctx-beehive, tale-*, hist-*) get `"page": <name>` so they can be
told apart; build-graph ignores them (no r:<key> node).

Re-running is safe: a file whose source is already on the key is skipped. Serial, with
--delay seconds between files on top of fetch-referent's own request spacing.

    python3 data/fold-picks.py ~/.lang-pages/inbox/chong-picks.json --page chong            # plan
    WIKIMEDIA_CONTACT=… python3 data/fold-picks.py ~/.lang-pages/inbox/chong-picks.json --page chong --apply
Then `python3 data/build.py` and `python3 data/referent-dupes.py`.
"""
import argparse
import importlib.util
import sys
import time

import paths

REFS = paths.DATA / "referents.json"


def fetcher():
    spec = importlib.util.spec_from_file_location("fr", paths.DATA / "fetch-referent.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def referent_ids():
    nodes = paths.read_json(paths.DATA / "nodes.json")
    nodes = nodes if isinstance(nodes, list) else nodes.get("nodes", list(nodes.values()))
    return {n["id"][2:] for n in nodes if n["id"].startswith("r:")}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("picks", help="pick-page export (JSON with a `picks` object)")
    ap.add_argument("--page", required=True, help="page name stamped on non-referent keys")
    ap.add_argument("--only", nargs="*", help="fold just these keys")
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between files (default 2)")
    ap.add_argument("--apply", action="store_true", help="fetch and write (default: plan only)")
    a = ap.parse_args()

    picks = paths.read_json(a.picks)["picks"]
    refs = paths.read_json(REFS) if REFS.exists() else {}
    known = referent_ids()
    plan = []
    for key, p in picks.items():
        if a.only and key not in a.only:
            continue
        files = ([p["lead"]] if p.get("lead") else []) + [t for t in p.get("keep", []) if t != p.get("lead")]
        if p.get("none") or not files:
            continue
        plan.append((key, files))
    total = sum(len(f) for _, f in plan)
    page_only = [k for k, _ in plan if k not in known]
    had = [k for k, _ in plan if refs.get(k, {}).get("images")]
    print(f"{len(plan)} keys, {total} files ({len(page_only)} page-only keys: {' '.join(page_only)})")
    if had:
        print(f"already have images (lead appended, not moved first): {' '.join(had)}")
    if not a.apply:
        return 0

    fr = fetcher()
    fr.require_contact()
    failed, n = [], 0
    for key, files in plan:
        for title in files:
            n += 1
            print(f"[{n}/{total}] {key}: {title}", flush=True)
            try:
                fr.fetch_title(key, title, None, None)
            except (SystemExit, Exception) as e:     # fetch_title exits on not-found / non-free
                failed.append((key, title, str(e)))
                print(f"  ! {e}", flush=True)
            time.sleep(a.delay)
        if key not in known:
            store = paths.read_json(REFS)
            store[key]["page"] = a.page
            paths.write_json(REFS, store)
    print(f"done: {total - len(failed)} folded, {len(failed)} failed")
    for f in failed:
        print("  failed:", *f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Replace the hand-drawn pitch graphs (old Japanese Pitch Accent add-on, marked
<!-- user_accent_start -->) in subs2srs pitch-graph with Yomitan's graph, using the same
entry matching as backfill_pitch_graph.py, and set pitch-category from the same entry.

Dry run by default; --apply writes. Every touched note's old pitch-graph, pitch-category
and pitch-manual go to a backup JSON first; --revert FILE puts them back.
Needs Anki (AnkiConnect) and Brave (Yomitan API) open.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backfill_pitch_graph as B

BACKUPS = os.path.expanduser("~/.local/share/sentence-pitch/backups")
FIELDS = ("pitch-graph", "pitch-category", "pitch-manual")


def targets():
    ids = B.anki("findNotes", query='note:subs2srs "pitch-graph:*user_accent_start*"')
    notes = B.anki("notesInfo", notes=ids) if ids else []
    return [n for n in notes if "user_accent_start" in n["fields"]["pitch-graph"]["value"]]


def plan(notes):
    rows = []
    for n in notes:
        f = n["fields"]
        word = B.clean(f["word"]["value"])
        reading = B.clean(f["reading-plain"]["value"]) or B.clean(f["reading"]["value"])
        try:
            entries = B.lookup(word)
            graph, reason = B.pick_graph(entries, word, reading)
            if reason.startswith("ambiguous"):  # e.g. ボケ: prefer the entry spelled exactly like the card
                exact = [e for e in entries if B.clean(e.get("expression")) == word]
                graph = B.pick_graph(exact, word, reading)[0] if exact else None
                reason = "ok (exact spelling)" if graph else reason
        except Exception as e:
            graph, reason, entries = None, f"ERROR: {e}", []
        cat = ""
        if graph:
            cat = next((B.clean(e.get("pitch-accent-categories")) for e in entries
                        if (e.get("pitch-accent-graphs") or "").strip() == graph), "")
        rows.append({"nid": n["noteId"], "word": word, "reading": reading, "graph": graph,
                     "category": cat, "reason": reason,
                     "old": {k: f[k]["value"] for k in FIELDS}})
    return rows


def main():
    if "--revert" in sys.argv:
        saved = json.load(open(sys.argv[sys.argv.index("--revert") + 1]))
        B.write([(int(nid), old) for nid, old in saved.items()])
        print(f"reverted {len(saved)} notes")
        return
    rows = plan(targets())
    ok = [r for r in rows if r["graph"]]
    print(f"{len(rows)} notes with a hand-drawn graph: {len(ok)} have Yomitan pitch data, "
          f"{len(rows) - len(ok)} don't\n")
    for r in sorted(rows, key=lambda r: (not r["graph"], r["word"])):
        old_cat = B.clean(r["old"]["pitch-category"]) or "-"
        new = f"{r['category'] or '?'}" if r["graph"] else f"(no change: {r['reason']})"
        print(f"  {r['word']}\t{r['reading']}\tcategory {old_cat} -> {new}")
    if "--apply" not in sys.argv:
        print("\nDRY RUN: nothing written. --apply to write.")
        return
    os.makedirs(BACKUPS, exist_ok=True)
    path = os.path.join(BACKUPS, f"manual_pitch_{time.strftime('%Y%m%d-%H%M%S')}.json")
    json.dump({r["nid"]: r["old"] for r in rows}, open(path, "w"), ensure_ascii=False)
    # no Yomitan data: clear the drawing, which is what a fresh Yomitan import leaves
    B.write([(r["nid"], {"pitch-graph": r["graph"],
                         **({"pitch-category": r["category"]} if r["category"] else {})})
             if r["graph"] else (r["nid"], {"pitch-graph": ""}) for r in rows])
    print(f"\nreplaced {len(ok)}, cleared {len(rows) - len(ok)}; backup {path}")


if __name__ == "__main__":
    main()

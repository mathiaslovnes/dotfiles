#!/usr/bin/env python3
"""Sentence field of subs2srs notes: every 。 becomes a line break, like the cards mpv
makes; a 。 that ends the sentence (or a line, or comes right before a closing bracket)
is removed instead, so no empty lines appear.

  python3 periods_to_breaks.py            dry run: counts and before/after examples
  python3 periods_to_breaks.py --apply    write

Changed sentences are recoloured by the Sentence pitch add-on (after the next sync, or
Tools > Sentence pitch > Color new and changed sentences). Every change is logged to
~/Documents/anki-script-output/removed/periods-<time>.json (note id: old, new)."""
import json, os, re, sys, time, urllib.request
from collections import Counter

LOG_DIR = os.path.expanduser("~/Documents/anki-script-output/removed")
BR = "\x00BR\x00"
# what may sit between a 。 and the end of its line: whitespace, &nbsp;, inline tags
GAP = r"(?:\s|&nbsp;|</?(?:i|b|u|em|strong|span|font|ruby|rt|rb)\b[^>]*>)*"
LINE_END = re.compile("。(?=" + GAP + r"(?:$|<br\s*/?>|</?div\b|</?p\b|[」』）)】〉》]))", re.I)


def convert(s: str) -> str:
    s = LINE_END.sub("", s)                      # 。 at the end of the sentence or of a line: drop it
    s = s.replace("。", BR)                      # 。 inside a line: new line
    s = re.sub(BR + r"(?:\s|&nbsp;|　)*", "<br>", s)   # no leading space on the new line
    return s


def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]


def main():
    notes = ac("notesInfo", notes=ac("findNotes", query='note:subs2srs "sentence:*。*"'))
    todo, kinds = [], Counter()
    for n in notes:
        old = n["fields"]["sentence"]["value"]
        new = convert(old)
        if new != old:
            todo.append((n["noteId"], old, new))
            kinds["line breaks added" if new.count("<br>") > old.count("<br>") else "only the final 。 removed"] += 1
    print(f"sentences with 。: {len(notes)}, changed: {len(todo)}  ->  " + ", ".join(f"{k}: {v}" for k, v in kinds.items()))
    shown = 0
    for nid, old, new in todo:
        if new.count("<br>") > old.count("<br>") and shown < 8:
            print(f"\n  before: {old[:150]}\n  after:  {new[:150]}")
            shown += 1
    if "--apply" not in sys.argv:
        print("\ndry run: nothing written. Run again with --apply to write.")
        return
    os.makedirs(LOG_DIR, exist_ok=True)
    log = os.path.join(LOG_DIR, f"periods-{time.strftime('%Y%m%d-%H%M%S')}.json")
    json.dump({str(nid): [old, new] for nid, old, new in todo}, open(log, "w"), ensure_ascii=False)
    for i in range(0, len(todo), 200):
        ac("multi", actions=[{"action": "updateNoteFields", "params": {"note": {"id": nid, "fields": {"sentence": new}}}}
                             for nid, _, new in todo[i:i + 200]])
    print(f"\nwrote {len(todo)} sentences. Log (to undo): {log}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""word-classification for subs2srs notes.

  - empty: filled by Yomitan itself. Each word is looked up through the Yomitan API (the
    one Sentence pitch uses, so Brave must be open) and your {word-classification}
    handlebars render the label, exactly as when mining.
  - Core6k cards marked 〘動〙: replaced by Yomitan's label when it says 自 or 他
    (transitivity). Core6k's other labels (〘名〙, 〘名・スル〙, 〘形動〙, ...) are kept: they
    were written for the card's meaning.
  - everything else keeps its content; only the notation is made standard (see standard()).

  python3 fill_word_class.py            dry run: shows what would change, writes nothing
  python3 fill_word_class.py --apply    write

Update the handlebars first: lookups are cached in ~/Documents/anki-script-output/removed, and a cache
made with the old handlebars would keep the old results. Every change is logged to
~/Documents/anki-script-output/removed/word-class-<time>.json (note id: old, new)."""
import html, json, os, re, sys, time, urllib.request
from collections import Counter

YOMITAN = "http://127.0.0.1:19633/ankiFields"
LOG_DIR = os.path.expanduser("~/Documents/anki-script-output/removed")
CACHE = os.path.join(LOG_DIR, "word-class-yomitan-cache-v2.json")
OPEN, CLOSE = "（〔［(\\[｟", "）〕］)\\]｠"
POS = "名代自他動五上下一二段サカ変スル形容副連体感接続頭尾助造語文ナリタダ・"   # what a label may contain (as posRx)
# not a part of speech: a lone kana (〘サ〙) or a classical conjugation (〘タ下二〙, 大辞林's ［文］ form)
JUNK = re.compile(f"^[〘{OPEN}](?:ダ[^ナ]|[サカナタリスル]|文[〙{CLOSE}])")   # 〔文〕 is 文語 (classical form), not a class


def standard(label, word):
    """The same steps as the end of the handlebars, in the same order."""
    if not re.search("[すず]る$", word):    # 新明解's ━する（自サ）: a noun used with する
        label = re.sub(f"^[〘{OPEN}](自他|自|他)サ変?[〙{CLOSE}]$", r"〘名・\1スル〙", label)
    label = re.sub(f"^[{OPEN}](?=[{POS}]+[{CLOSE}])", "〘", label, count=1)   # ｟俗｠ alone stays ｟俗｠
    label = re.sub(f"^(〘[^{CLOSE}〙]*)[{CLOSE}]", r"\1〙", label, count=1)
    label = label.replace("サ変", "スル")
    label = re.sub("(自他|自|他)サ", r"\1スル", label)
    return label.replace("ダナ", "形動ダ")


def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]


def yomitan(word):
    req = urllib.request.Request(YOMITAN, headers={"Content-Type": "application/json"}, data=json.dumps(
        {"text": word, "type": "term", "markers": ["expression", "reading", "word-classification"],
         "maxEntries": 20, "includeMedia": False}).encode())
    with urllib.request.urlopen(req, timeout=30) as r:
        return [[e.get("expression", ""), e.get("reading", ""), e.get("word-classification", "")]
                for e in json.loads(r.read().decode()).get("fields", [])]


def clean(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", s or ""))
    s = re.sub(r"\[[^\]]*\]", "", s)
    return re.sub(r"[\s　]+", "", s)


def hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def pick(entries, word, reading):
    """The entry you'd mine: same spelling and reading, else same spelling, else (for a
    word Yomitan deinflects, like びっくりする -> びっくり) its first result."""
    for want in (lambda e: e[0] == word and hira(e[1]) == reading, lambda e: e[0] == word):
        for e in entries:
            if want(e) and e[2] and not JUNK.match(e[2]):
                return e[0], e[2]
    if entries and word.startswith(entries[0][0]) and re.fullmatch(r"[ぁ-ゖー]*", word[len(entries[0][0]):]):
        head = entries[0][0]
        for e in entries:
            if e[0] == head and e[2] and not JUNK.match(e[2]):
                return e[0], e[2]
    return word, ""


def main():
    apply = "--apply" in sys.argv
    os.makedirs(LOG_DIR, exist_ok=True)
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    notes = ac("notesInfo", notes=ac("findNotes", query="note:subs2srs"))
    core = set(ac("findNotes", query='"deck:*日本語*::Core6k"'))

    todo, why, lookups = [], Counter(), []
    for n in notes:
        f = n["fields"]
        raw = f["word-classification"]["value"]
        cur = clean(raw)
        word = clean(f["wordDictionaryForm"]["value"])
        verb = n["noteId"] in core and cur == "〘動〙"
        if cur and not verb:
            new = standard(cur, word)
            if new != raw:
                todo.append((n["noteId"], word, raw, new))
                why["notation only"] += 1
            continue
        reading = hira(clean(f.get("readingForSearch", {}).get("value", "")) or clean(f["reading"]["value"]) or word)
        if word:
            lookups.append((n["noteId"], word, reading, raw, verb))

    words = sorted({w for _, w, *_ in lookups} - cache.keys())
    if words:
        try:
            yomitan("あ")
        except Exception as e:
            raise SystemExit(f"Yomitan API not reachable ({e}). Is Brave open?")
        print(f"looking up {len(words)} words in Yomitan (about {len(words) * 0.06 / 60:.0f} min)…")
    for i, w in enumerate(words, 1):
        try:
            cache[w] = yomitan(w)
        except Exception as e:
            print(f"  {w}: {e}")
        if i % 500 == 0 or i == len(words):
            json.dump(cache, open(CACHE, "w"), ensure_ascii=False)
            print(f"  {i}/{len(words)}")

    missing = []
    for nid, word, reading, raw, verb in lookups:
        expr, label = pick(cache.get(word, []), word, reading)
        label = standard(label, expr) if label else ""
        if verb:
            if label and re.search("[自他]", label):
                todo.append((nid, word, raw, label))
                why["Core6k 〘動〙 -> transitivity"] += 1
            else:
                why["Core6k 〘動〙 kept (Yomitan doesn't say 自/他)"] += 1
        elif label:
            todo.append((nid, word, raw, label))
            why["empty -> Yomitan"] += 1
        else:
            missing.append(word)
    why["empty, Yomitan gives nothing"] = len(missing)

    print("\n" + "\n".join(f"  {k}: {v}" for k, v in why.most_common()))
    for title, cond in (("Core6k verbs", lambda o: clean(o) == "〘動〙"), ("filled", lambda o: not clean(o)),
                        ("notation", lambda o: clean(o) and clean(o) != "〘動〙")):
        sample = [f"{w} {clean(o) or '∅'}→{new}" for _, w, o, new in todo if cond(o)]
        print(f"{title}:", "  ".join(sample[:: max(1, len(sample) // 12)][:12]))
    print("most common:", Counter(new for *_, new in todo).most_common(12))
    print("nothing found, e.g.:", "、".join(missing[:30]))
    if not apply:
        print("\ndry run: nothing written. Run again with --apply to write.")
        return
    log = os.path.join(LOG_DIR, f"word-class-{time.strftime('%Y%m%d-%H%M%S')}.json")
    json.dump({str(nid): [old, new] for nid, _, old, new in todo}, open(log, "w"), ensure_ascii=False)
    for i in range(0, len(todo), 200):
        ac("multi", actions=[{"action": "updateNoteFields", "params": {"note": {"id": nid, "fields": {"word-classification": new}}}}
                             for nid, _, _, new in todo[i:i + 200]])
    print(f"\nwrote {len(todo)} labels. Log (to undo): {log}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Backfill freq-harmonic-mean and freq-breakdown on old Anki notes,
using the Yomitan API (browser open) and AnkiConnect (Anki open).

The values come from Yomitan's own templates (frequency-harmonic-rank-custom
and frequency-breakdown), so old cards get exactly what new cards get.
Overwrites a field only when Yomitan's value differs from what's there.
Run with DRY_RUN = True first and check the sample output.

Usage: python3 backfill_freq.py [note type]   (default: subs2srs)
"""

import html
import json
import os
import re
import sys
import unicodedata
import urllib.request

# ---------------- config ----------------
OUT = os.path.expanduser("~/Documents/anki-script-output")  # in Documents, so iCloud keeps the change lists
# Per note type (exact name from Tools > Manage Note Types): the word field, and
# readings to tell homographs apart, tried in order.
NOTE_TYPES = {
    # "reading" is the dictionary form (pitch HTML); old notes have the
    # conjugated form in readingForSearch.
    "subs2srs": {
        "word": "wordDictionaryForm",
        "readings": ["reading", "readingForSearch"],
    },
    "core6k": {"word": "Vocabulary-Kanji", "readings": ["Vocabulary-Kana"]},
}
HM_FIELD = "freq-harmonic-mean"
BREAKDOWN_FIELD = "freq-breakdown"
DRY_RUN = False
LIMIT = None  # only check this many notes; None = all
# ----------------------------------------

ANKI_URL = "http://127.0.0.1:8765"
YOMITAN_URL = "http://127.0.0.1:19633/ankiFields"
HM_MARKER = "frequency-harmonic-rank-custom"
BD_MARKER = "frequency-breakdown"
MARKERS = ["expression", "reading", HM_MARKER, BD_MARKER]
NO_FREQ = "9999999"  # what the template gives a word with no frequency data


def post(url, payload, timeout=60):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def anki(action, **params):
    res = post(ANKI_URL, {"action": action, "version": 6, "params": params})
    if res.get("error"):
        raise RuntimeError(f"AnkiConnect {action}: {res['error']}")
    return res["result"]


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def to_hira(s):
    """Normalize a reading for comparison: katakana -> hiragana, and turn the
    pitch HTML's nasal が (written か + ゜) back into が. Other voicing is kept,
    so じゅう and しゅう stay different."""
    s = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)
    s = unicodedata.normalize("NFD", s)
    s = re.sub("([かきくけこ])[゚゜]", lambda m: chr(ord(m.group(1)) + 1), s)
    return unicodedata.normalize("NFC", s)


_cache = {}


def lookup(word):
    if word not in _cache:
        res = post(
            YOMITAN_URL,
            {
                "text": word,
                "type": "term",
                "markers": MARKERS,
                "maxEntries": 20,
                "includeMedia": False,
            },
        )
        _cache[word] = res.get("fields", [])
    return _cache[word]


def norm_reading(s):
    """Plain, comparable reading from a reading field.
    Drops '(X only)' disambiguation notes, whitespace and list separators."""
    s = re.sub(r"[(（][^)）]*only[)）]", "", s)
    s = re.sub(r"[\s、,・]", "", s)
    return to_hira(s)


def is_kana(s):
    return bool(s) and all(
        "ぁ" <= c <= "ゖ" or "ァ" <= c <= "ヺ" or c == "ー" for c in s
    )


def reading_matches(note_r, entry_r):
    """True if the note's reading is the entry's reading, possibly repeated:
    the pitch field shows the reading once per pitch dictionary."""
    if not note_r or not entry_r:
        return False
    k, rem = divmod(len(note_r), len(entry_r))
    return rem == 0 and note_r == entry_r * k


def entry_reading(e):
    return norm_reading(clean(e.get("reading")))


def hm_of(e):
    return clean(e.get(HM_MARKER))


def pick(entries, word, readings):
    """Return ((harmonic mean, breakdown), reason). None when no safe answer exists.
    readings: the note's readings, best first."""
    # Name entries with no reading (銃 "read" 銃) aren't words.
    pool = [
        e
        for e in entries
        if is_kana(clean(e.get("expression")))
        or clean(e.get("reading")) != clean(e.get("expression"))
    ]

    cands = [e for e in pool if clean(e.get("expression")) == word]
    if not cands and is_kana(word):
        # No kana headword: fall back to entries read that way (それ -> 其れ).
        w = to_hira(word)
        cands = [e for e in pool if entry_reading(e) == w]
    if not cands:
        return None, "no matching entry"

    # The reading only matters when the entries disagree (方: かた / ほう).
    # A kana word is its own reading.
    readings = list(readings) + ([word] if is_kana(word) else [])
    if len({hm_of(e) for e in cands}) > 1 and readings:
        for r in readings:
            note_r = norm_reading(r)
            by_reading = [e for e in cands if reading_matches(note_r, entry_reading(e))]
            if by_reading:
                cands = by_reading
                break
        else:
            return None, "reading mismatch"

    hms = {hm_of(e) for e in cands}
    same_word = (
        len({(clean(e.get("expression")), entry_reading(e)) for e in cands}) == 1
    )
    if len(hms) > 1 and not same_word:
        return None, "ambiguous: " + "/".join(sorted(hms))
    # Same word (ダチ read ダチ / だち), or entries that agree: take Yomitan's
    # first entry, the one at the top of the popup when the card was mined.
    hm = hm_of(cands[0])
    if not hm:
        return None, "empty result (check the template partials)"
    return (hm, cands[0].get(BD_MARKER) or ""), "ok"


def chips(breakdown):
    """'JPDBv2㋕ 39536 | CEJC 13446 | ...' from the breakdown HTML, for the logs."""
    pairs = re.findall(
        r'freq-dict">([^<]*)</span><span class="freq-val">([^<]*)', breakdown
    )
    return " | ".join(f"{d} {html.unescape(v)}" for d, v in pairs) or "-"


def main():
    note_type = sys.argv[1] if len(sys.argv) > 1 else "subs2srs"
    if note_type not in NOTE_TYPES:
        print(f"Unknown note type '{note_type}'. Configured: {', '.join(NOTE_TYPES)}")
        return
    WORD_FIELD = NOTE_TYPES[note_type]["word"]
    READING_FIELDS = NOTE_TYPES[note_type]["readings"]
    changes_file = f"{OUT}/freq_changes_{note_type}.tsv"
    skipped_file = f"{OUT}/freq_skipped_{note_type}.tsv"

    all_ids = anki("findNotes", query=f'"note:{note_type}"')
    if not all_ids:
        print(f"No notes found for note type '{note_type}'")
        return

    first = anki("notesInfo", notes=all_ids[:1])[0]["fields"]
    needed = (WORD_FIELD, *READING_FIELDS, HM_FIELD, BREAKDOWN_FIELD)
    missing = [f for f in needed if f not in first]
    if missing:
        print(f"Field(s) not found on this note type: {missing}")
        print(f"Available fields: {list(first)}")
        return

    try:
        lookup("あ")
    except Exception as e:
        print(f"Yomitan API not reachable ({e}). Is Brave open?")
        return

    updates, skipped, done, unchanged, no_data = [], [], 0, 0, 0
    for i in range(0, len(all_ids), 200):
        if LIMIT is not None and done >= LIMIT:
            break
        for n in anki("notesInfo", notes=all_ids[i : i + 200]):
            if LIMIT is not None and done >= LIMIT:
                break
            done += 1
            f = n["fields"]
            word = clean(f[WORD_FIELD]["value"])
            readings = [clean(f[r]["value"]) for r in READING_FIELDS]
            readings = [r for r in readings if r]
            reading = readings[0] if readings else ""
            if not word:
                skipped.append(f"(empty word)\t{reading}\tempty word field")
                continue
            try:
                result, reason = pick(lookup(word), word, readings)
            except Exception as e:
                skipped.append(f"{word}\t{reading}\tERROR: {e}")
                continue
            if not result:
                skipped.append(f"{word}\t{reading}\t{reason}")
                continue

            hm, bd = result
            if hm == NO_FREQ:
                no_data += 1
            old_hm = clean(f[HM_FIELD]["value"])
            if hm == old_hm and bd == f[BREAKDOWN_FIELD]["value"]:
                unchanged += 1
                continue
            new = {HM_FIELD: hm, BREAKDOWN_FIELD: bd}
            updates.append((n["noteId"], word, reading, old_hm, new))
        print(f"  checked {min(i + 200, len(all_ids))}/{len(all_ids)} notes")

    with open(changes_file, "w", encoding="utf-8") as fh:
        fh.write(
            "\n".join(
                f"{w}\t{r}\t{old or '(empty)'}\t{new[HM_FIELD]}\t{chips(new[BREAKDOWN_FIELD])}"
                for _, w, r, old, new in updates
            )
        )
    with open(skipped_file, "w", encoding="utf-8") as fh:
        fh.write("\n".join(skipped))

    reasons = {}
    for line in skipped:
        key = line.rsplit("\t", 1)[-1].split(":")[0]
        reasons[key] = reasons.get(key, 0) + 1
    print(
        f"\n{done} notes checked: {len(updates)} to update, {unchanged} already up to date, "
        f"{len(skipped)} skipped"
    )
    print(f"  of the updates, no frequency data ({NO_FREQ}): {no_data}")
    for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
        print(f"  skipped, {k}: {v}")
    print(f"Lookups: {len(_cache)} unique words")
    print(f"Full lists: {changes_file}, {skipped_file}")

    if DRY_RUN:
        print("\nDRY RUN - sample of changes (old -> new):")
        for _, word, reading, old, new in updates[:30]:
            print(
                f"  {word} ({reading}): {old or '(empty)'} -> {new[HM_FIELD]}   "
                f"{chips(new[BREAKDOWN_FIELD])}"
            )
        print("\nSet DRY_RUN = False and run again to write.")
        return

    for i in range(0, len(updates), 100):
        batch = updates[i : i + 100]
        actions = [
            {
                "action": "updateNoteFields",
                "version": 6,
                "params": {"note": {"id": nid, "fields": new}},
            }
            for nid, _, _, _, new in batch
        ]
        results = anki("multi", actions=actions)
        errors = [r for r in results if isinstance(r, dict) and r.get("error")]
        if errors:
            print(f"  {len(errors)} errors in batch starting at {i}: {errors[0]}")
        print(f"  wrote {min(i + 100, len(updates))}/{len(updates)}")
    print("Done.")


if __name__ == "__main__":
    main()

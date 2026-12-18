"""Convert every core6k note to subs2srs, keeping cards, scheduling and review history.

Before: sync the phone, then sync this computer.
Run in Anki's Debug Console (Cmd+Shift+;), then press Cmd+Return:
    import runpy; runpy.run_path("/Users/mathiaslovnes/scripts/convert_core6k.py")
It shows the plan and asks before changing anything.
After: sync and choose Upload; then sync the phone (it downloads)."""

import json
import os
import re
import sys
import time
from collections import Counter

from aqt import mw
from aqt.utils import askUser, showInfo

OLD, NEW = "core6k", "subs2srs"
TRANSLATION = "sentenceTranslation"

FIELD_MAP = {                       # subs2srs field <- core6k field
    "wordDictionaryForm": "Vocabulary-Kanji",
    "sentenceCard": "Sentence-Card",
    "sentence": "Expression",
    "sentence-pitch": "sentence-pitch",
    "reading": "Vocabulary-Kana",
    "alternateReading": "Alternate-Readings",
    "word-classification": "Vocabulary-Pos",
    "definition": "Vocabulary-English",
    "llm-definition": "llm-definition",
    "llm-definition-audio": "llm-definition-audio",
    "llm-contrast": "llm-contrast",
    "pitchAccent": "pitch-accent",
    "freq-harmonic-mean": "freq-harmonic-mean",
    "freq-breakdown": "freq-breakdown",
    "sentenceAudio": "Sentence-Audio",
    "wordAudio": "Vocabulary-Audio",
    "pitch-accent-category": "pitch-accent-category",
    TRANSLATION: "Sentence-English",
}

POS = {                             # core6k part of speech -> dictionary-style label
    "Noun": "〘名〙", "Verb": "〘動〙", "Verbal Noun": "〘名・スル〙", "Adverb": "〘副〙",
    "Adjective": "〘形〙", "Adjectival Noun": "〘形動〙", "Adjectivial Noun": "〘形動〙",
    "Pronoun": "〘代名〙", "Interjection": "〘感動〙",
}                                   # anything else ("None", "Noun, Verb", ...) -> empty

SENTENCE_END = "{{^sentence-pitch}}{{edit:sentence}}{{/sentence-pitch}}\n</div>"
TRANSLATION_HTML = ('\n{{#sentenceTranslation}}<div id="sentenceTranslation">{{sentenceTranslation}}</div>'
                    "{{/sentenceTranslation}}")
TRANSLATION_CSS = """

/* English translation of the sentence (from Core6k), under the sentence on the back */
#sentenceTranslation { max-width: 640px; margin: -0.4rem auto 1.2rem; font-size: 1rem; line-height: 1.5; color: #9aa4b2; }
"""

BACKUP_DIR = os.path.expanduser("~/Documents/anki-script-output/removed")


def _strip(value):
    """Drop core6k entries from an add-on config: dict keys named core6k and list items
    with "note_type": "core6k"."""
    if isinstance(value, dict):
        return {k: _strip(v) for k, v in value.items() if k != OLD}
    if isinstance(value, list):
        return [_strip(v) for v in value if not (isinstance(v, dict) and v.get("note_type") == OLD)]
    return value


def _pos(note) -> str:
    return POS.get(re.sub(r"<[^>]+>", "", note["Vocabulary-Pos"]).strip(), "")


def main() -> None:
    col = mw.col
    mm = col.models
    old, new = mm.by_name(OLD), mm.by_name(NEW)
    if not old or not new:
        showInfo(f"Note types not found: {OLD}: {bool(old)}, {NEW}: {bool(new)}")
        return
    if len(old["tmpls"]) != 1 or len(new["tmpls"]) != 1:
        showInfo("Expected one card type in each note type; nothing changed.")
        return
    old_names = [f["name"] for f in old["flds"]]
    new_names = [f["name"] for f in new["flds"]]
    bad = [o for o in FIELD_MAP.values() if o not in old_names]
    bad += [n for n in FIELD_MAP if n not in new_names and n != TRANSLATION]
    back = new["tmpls"][0]["afmt"]
    if bad or (TRANSLATION not in back and back.count(SENTENCE_END) != 1):
        showInfo(f"Field names or template changed since this script was written; nothing changed.\n{bad}")
        return

    nids = col.find_notes(f'"note:{OLD}"')
    notes = [col.get_note(nid) for nid in nids]
    emptied = Counter(re.sub(r"<[^>]+>", "", n["Vocabulary-Pos"]).strip() for n in notes
                      if not _pos(n) and n["Vocabulary-Pos"].strip())
    dropped = [o for o in old_names if o not in FIELD_MAP.values()]
    plan = "\n".join(f"  {n}  ←  {FIELD_MAP[n]}" for n in [*new_names, TRANSLATION] if n in FIELD_MAP)
    text = (f"Convert {len(nids)} {OLD} notes to {NEW}?\n\n{plan}\n\n"
            f"Dropped (saved to a backup file first): {', '.join(dropped)}\n\n"
            "Part of speech: Noun→〘名〙, Verb→〘動〙, Verbal Noun→〘名・スル〙, Adverb→〘副〙, "
            "Adjective→〘形〙, Adjectival Noun→〘形動〙, Pronoun→〘代名〙, Interjection→〘感動〙"
            + (f"\nEmptied (not shown on the card): {dict(emptied)}" if emptied else "")
            + f"\n\nAlso: adds the {TRANSLATION} field to {NEW} (shown under the sentence on the back), "
            f"deletes the then-empty {OLD} note type, removes {OLD} from add-on settings.\n\n"
            "Synced the phone and this computer first?")
    if not askUser(text, title=f"{OLD} → {NEW}"):
        return

    # 1. backup: the note type and every field that won't survive
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = os.path.join(BACKUP_DIR, f"core6k-backup-{stamp}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"notetype": old, "dropped_fields": {str(n.id): {k: n[k] for k in dropped} for n in notes}},
                  f, ensure_ascii=False)

    # 2. subs2srs: translation field, shown under the sentence on the back
    new = mm.get(new["id"])
    if TRANSLATION not in [f["name"] for f in new["flds"]]:
        mm.add_field(new, mm.new_field(TRANSLATION))
    tmpl = new["tmpls"][0]
    if TRANSLATION not in tmpl["afmt"]:
        tmpl["afmt"] = tmpl["afmt"].replace(SENTENCE_END, SENTENCE_END + TRANSLATION_HTML)
    if "#sentenceTranslation" not in new["css"]:
        new["css"] = new["css"].rstrip() + TRANSLATION_CSS
    mm.update_dict(new)

    # 3. part of speech in Japanese
    changed = []
    for n in notes:
        label = _pos(n)
        if n["Vocabulary-Pos"] != label:
            n["Vocabulary-Pos"] = label
            changed.append(n)
    if changed:
        col.update_notes(changed)

    # 4. change the note type
    old, new = mm.get(old["id"]), mm.get(new["id"])
    old_names = [f["name"] for f in old["flds"]]
    new_names = [f["name"] for f in new["flds"]]
    req = mm.change_notetype_info(old_notetype_id=old["id"], new_notetype_id=new["id"]).input
    req.note_ids.extend(nids)
    del req.new_fields[:]
    req.new_fields.extend([old_names.index(FIELD_MAP[n]) if n in FIELD_MAP else -1 for n in new_names])
    del req.new_templates[:]
    req.new_templates.extend([0])
    mm.change_notetype_of_notes(req)

    # 5. remove the empty note type
    left = col.find_notes(f'"note:{OLD}"')
    if not left:
        mm.remove(old["id"])

    # 6. add-on settings without core6k
    cleaned = []
    for addon in ("leech_scaffold", "sentence_pitch", "new_card_order"):
        cfg = mw.addonManager.getConfig(addon)
        if cfg is not None and _strip(cfg) != cfg:
            mw.addonManager.writeConfig(addon, _strip(cfg))
            cleaned.append(addon)
    cfgmod = sys.modules.get("ai_language_explainer_claude.alx.config")
    if cfgmod is not None:
        stripped = _strip(dict(cfgmod.CONFIG))
        if stripped != cfgmod.CONFIG:
            cfgmod.CONFIG.clear()
            cfgmod.CONFIG.update(stripped)
            cfgmod.save_config()
            cleaned.append("ai_language_explainer_claude")

    mw.reset()
    now = len(col.find_notes(f'"note:{NEW}"'))
    showInfo(f"Converted {len(nids)} notes ({len(changed)} part-of-speech labels rewritten).\n"
             f"{NEW} now has {now} notes. {OLD} note type "
             f"{'deleted' if not left else f'kept: {len(left)} notes left'}.\n"
             f"Settings cleaned: {', '.join(cleaned) or 'none'}.\nBackup: {path}\n\n"
             "Now sync and choose Upload, then sync the phone.", title=f"{OLD} → {NEW}")


main()

#!/usr/bin/env python3
"""One-off: let the AI Language Explainer (Claude) add-on handle core6k too.
1. add-on code: per-note-type field settings (alx/profiles.py) + side-aware key routing
2. add-on config (meta.json): core6k entry in extra_note_types
3. core6k template: _cardKey script instead of the old keydown script, + #llmDefinition CSS
Backups are written next to this script before anything changes."""
import json, os, shutil, time, urllib.request

ADDON = os.path.expanduser("~/Library/Application Support/Anki2/addons21/ai_language_explainer_claude")
HERE = os.path.dirname(os.path.abspath(__file__))
STAMP = time.strftime("%Y%m%d-%H%M%S")

def anki(action, **params):
    req = urllib.request.Request("http://127.0.0.1:8765",
        data=json.dumps({"action": action, "version": 6, "params": params}).encode())
    res = json.loads(urllib.request.urlopen(req, timeout=30).read())
    if res.get("error"):
        raise SystemExit(f"AnkiConnect {action}: {res['error']}")
    return res["result"]

# ---------- backups ----------
bdir = os.path.join(HERE, f"backup-core6k-llm-{STAMP}")
os.makedirs(bdir)
shutil.copytree(ADDON, os.path.join(bdir, "addon"), ignore=shutil.ignore_patterns("__pycache__"))
json.dump({"templates": anki("modelTemplates", modelName="core6k"),
           "css": anki("modelStyling", modelName="core6k")["css"]},
          open(os.path.join(bdir, "core6k_templates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("backup:", bdir)

# ---------- 1. add-on code ----------
PROFILES = '''"""Per-note-type field settings. Extra note types live in the add-on config under
"extra_note_types" (list of {note_type, word_field, sentence_field, explanation_field,
explanation_audio_field}); missing keys fall back to the main settings."""

from __future__ import annotations

from .config import CONFIG


def profile_for(model_name: str):
    if model_name == CONFIG.get("note_type"):
        return CONFIG
    for profile in CONFIG.get("extra_note_types") or []:
        if isinstance(profile, dict) and profile.get("note_type") == model_name:
            return profile
    return None


def fcfg(note, key: str) -> str:
    profile = profile_for(note.note_type()["name"]) or CONFIG
    return profile.get(key) or CONFIG.get(key, "")
'''
KEYS = ["word_field", "sentence_field", "explanation_field", "explanation_audio_field"]

def edit(rel, specific=(), imp_after=None, imp=None, generic=True):
    p = os.path.join(ADDON, rel)
    s = open(p, encoding="utf-8").read()
    if "fcfg" in s or "profile_for" in s:
        print("  already patched:", rel); return
    for old, new in specific:
        assert s.count(old) == 1, f"{rel}: expected 1 match for {old[:60]!r}, found {s.count(old)}"
        s = s.replace(old, new)
    if generic:
        for k in KEYS:
            s = s.replace(f'CONFIG["{k}"]', f'fcfg(note, "{k}")')
    if imp:
        assert s.count(imp_after) == 1, f"{rel}: import anchor not found"
        s = s.replace(imp_after, imp_after + imp)
    open(p, "w", encoding="utf-8").write(s)
    print("  patched:", rel)

open(os.path.join(ADDON, "alx", "profiles.py"), "w", encoding="utf-8").write(PROFILES)
edit("alx/processing.py", imp_after="from .config import CONFIG\n", imp="from .profiles import fcfg\n")
edit("alx/menu.py",
     specific=[('if model_name != CONFIG["note_type"]:', 'if profile_for(model_name) is None:')],
     imp_after="from .config import CONFIG\n", imp="from .profiles import fcfg, profile_for\n")
edit("alx/reviewer.py",
     specific=[('if model_name != CONFIG["note_type"]:', 'if profile_for(model_name) is None:'),
               ('if note_type_name == CONFIG["note_type"]:', 'if profile_for(note_type_name) is not None:')],
     imp_after="from .config import CONFIG\n", imp="from .profiles import fcfg, profile_for\n")
edit("alx/ui/bulk_dialog.py", generic=False,
     specific=[('        target_note_type = CONFIG.get("note_type", "")\n'
                '        explanation_field = CONFIG.get("explanation_field", "")\n'
                '        audio_field = CONFIG.get("explanation_audio_field", "")\n', ''),
               ('                if note.note_type()["name"] != target_note_type:\n'
                '                    continue\n',
                '                if profile_for(note.note_type()["name"]) is None:\n'
                '                    continue\n'
                '                explanation_field = fcfg(note, "explanation_field")\n'
                '                audio_field = fcfg(note, "explanation_audio_field")\n')],
     imp_after="from ..config import CONFIG\n", imp="from ..profiles import fcfg, profile_for\n")

# side-aware key routing: on the front, only the front template's _cardKey counts
p = os.path.join(ADDON, "__init__.py")
s = open(p, encoding="utf-8").read()
old = '    return marker in tmpl.get("qfmt", "") + tmpl.get("afmt", "")\n'
new = ('    side = tmpl.get("qfmt", "")\n'
       '    if mw.reviewer.state == "answer":\n'
       '        side += tmpl.get("afmt", "")\n'
       '    return marker in side\n')
if old in s:
    open(p, "w", encoding="utf-8").write(s.replace(old, new, 1)); print("  patched: __init__.py")
elif "side += tmpl" in s:
    print("  already patched: __init__.py")
else:
    raise SystemExit("__init__.py: anchor not found")

# ---------- 2. add-on config ----------
mp = os.path.join(ADDON, "meta.json")
meta = json.load(open(mp, encoding="utf-8"))
cfg = meta.setdefault("config", {})
extra = [e for e in cfg.get("extra_note_types") or [] if e.get("note_type") != "core6k"]
extra.append({"note_type": "core6k",
              "word_field": "Vocabulary-Kanji",
              "sentence_field": "Expression",
              "explanation_field": "llm-definition",
              "explanation_audio_field": "llm-definition-audio"})
cfg["extra_note_types"] = extra
json.dump(meta, open(mp, "w", encoding="utf-8"), ensure_ascii=False)
print("  config: core6k added to extra_note_types")

# ---------- 3. core6k template + styling ----------
import re
CARD_KEY = '''<script>
if (window._rHandler) { document.removeEventListener("keydown", window._rHandler); window._rHandler = null; }
window._cardKey = function (k) {
  function click(sel) { var b = document.querySelector(sel); if (b) b.click(); return !!b; }
  if (k === "r") return click('.word-audio .replay-button') || click('.sentenceAudio .replay-button');
  if (k === "R") return click('.sentenceAudio .replay-button') || click('.word-audio .replay-button');
  if (k === "explain") {
    var d = document.getElementById("llmDefinition");
    if (d) d.open = true;
    return click('#llmDefinition .llm-audio .replay-button');
  }
  return false;
};
</script>'''
CSS = '''

/* AI explanation (解説) */
#llmDefinition { max-width: 640px; margin: 20px auto 28px; }
#llmDefinition summary {
  list-style: none; display: inline-flex; align-items: center; gap: 6px;
  cursor: pointer; user-select: none; padding: 4px 14px;
  border: 1px solid rgba(255, 255, 255, 0.18); border-radius: 999px;
  font-size: 15px; color: #9aa4b2;
}
#llmDefinition summary::-webkit-details-marker { display: none; }
#llmDefinition summary::after { content: "▸"; transition: transform 0.15s; }
#llmDefinition[open] summary::after { transform: rotate(90deg); }
#llmDefinition[open] summary { color: #d6dbe1; border-color: rgba(255, 255, 255, 0.35); }
#llmDefinition .llm-body {
  display: flex; align-items: flex-start; gap: 12px; margin-top: 10px;
  padding: 12px 16px; border-radius: 10px; background: rgba(255, 255, 255, 0.05); text-align: left;
}
#llmDefinition .llm-text { font-size: 20px; line-height: 1.7; color: #e6e6e6; }
#llmDefinition .llm-audio { flex: none; color: #8ab4f8; padding-top: 4px; }
#llmDefinition .llm-audio .replay-button svg { width: 26px; height: 26px; }
#llmDefinition .llm-audio .replay-button svg circle { fill: transparent; stroke: currentColor; stroke-width: 4; }
#llmDefinition .llm-audio .replay-button svg path { fill: currentColor; }
'''
tmpls = anki("modelTemplates", modelName="core6k")
name = "English Translate"
back = tmpls[name]["Back"]
if "_cardKey" in back:
    print("  template: already has _cardKey")
else:
    pat = re.compile(r'<script>\s*document\.addEventListener\("keydown".*?</script>', re.S)
    found = pat.findall(back)
    assert len(found) == 1, f"expected 1 old keydown script, found {len(found)}"
    back = pat.sub(lambda m: CARD_KEY, back)
    anki("updateModelTemplates", model={"name": "core6k", "templates": {name: {"Back": back}}})
    print("  template: keydown script replaced with _cardKey")
css = anki("modelStyling", modelName="core6k")["css"]
if "#llmDefinition" in css:
    print("  styling: already has #llmDefinition")
else:
    anki("updateModelStyling", model={"name": "core6k", "css": css + CSS})
    print("  styling: #llmDefinition added")
print("\nDone. Restart Anki now (before opening the add-on's settings or running a batch).")

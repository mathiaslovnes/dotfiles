#!/usr/bin/env python3
"""Give the contrast (key c) its own field, shown at the bottom of the 解説 panel.
For subs2srs and core6k: add field llm-contrast, show it inside the panel under the
explanation, and add its styling. Safe to run again; finished steps are skipped.
Close the Browser / Cards windows first (Anki refuses note type changes otherwise)."""
import json, urllib.request

FIELD = "llm-contrast"
OLD = '<div class="llm-text">{{llm-definition}}</div>'
NEW = ('<div class="llm-text">{{llm-definition}}'
       '{{#llm-contrast}}<div class="llm-contrast">{{llm-contrast}}</div>{{/llm-contrast}}</div>')
CSS = """

/* contrast with near-synonyms (key c), shown under the explanation */
#llmDefinition .llm-contrast {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
  font-size: 0.9em;
  line-height: 1.8;
  color: #cfd6de;
}
#llmDefinition .llm-contrast b { color: #8ab4f8; font-weight: 600; }
"""


def a(action, **p):
    r = urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:8765", data=json.dumps({"action": action, "version": 6, "params": p}).encode()), timeout=60)
    res = json.loads(r.read())
    if res.get("error"):
        raise SystemExit(f"{action}: {res['error']}")
    return res["result"]


for m in ("subs2srs", "core6k"):
    fields = a("modelFieldNames", modelName=m)
    if FIELD in fields:
        print(f"{m}: field already there")
    else:
        a("modelFieldAdd", modelName=m, fieldName=FIELD, index=fields.index("llm-definition") + 1)
        print(f"{m}: field {FIELD} added")

    tmpls = a("modelTemplates", modelName=m)
    changed = {}
    for name, sides in tmpls.items():
        back = sides["Back"]
        if "{{llm-contrast}}" in back:
            continue
        assert back.count(OLD) == 1, f"{m}/{name}: explanation block not found as expected"
        changed[name] = {"Back": back.replace(OLD, NEW)}
    if changed:
        a("updateModelTemplates", model={"name": m, "templates": changed})
        print(f"{m}: template shows the contrast")
    else:
        print(f"{m}: template already shows it")

    css = a("modelStyling", modelName=m)["css"]
    if ".llm-contrast" in css:
        print(f"{m}: styling already there")
    else:
        a("updateModelStyling", model={"name": m, "css": css + CSS})
        print(f"{m}: styling added")

print("\nDone. Adding a field changes the note type, so the next sync asks to upload or download:")
print("make sure your phone's reviews are synced first, then choose Upload on the Mac.")

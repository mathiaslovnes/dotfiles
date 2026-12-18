#!/usr/bin/env python3
"""解説 panel: contrast not indented when shown alone; with the × buttons the words line up
with the explanation text and the × sits under the play button."""
import json, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

MARK = "/* 解説 v3: contrast alignment */"
CSS = MARK + """
#llmDefinition .llm-exp:has(.llm-audio) + .llm-contrast:has(.llm-cl-x) { margin-left: calc(38px - 1.4em); }
#llmDefinition.hide-exp .llm-exp:has(.llm-audio) + .llm-contrast { margin-left: 0; }
"""
for model in ("subs2srs", "core6k"):
    css = ac("modelStyling", modelName=model)["css"]
    if MARK not in css:
        ac("updateModelStyling", model={"name": model, "css": css.rstrip() + "\n\n" + CSS})
    print(model, "already had it" if MARK in css else "added")

#!/usr/bin/env python3
"""subs2srs: the × in front of a contrast line only shows while the mouse is over that line,
and turns red over the × itself. The space for it stays, so the text doesn't move."""
import json, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

MARK = "/* contrast ×: only on hover */"
CSS = MARK + """
#llmDefinition .llm-cl .llm-cl-x { opacity: 0; transition: opacity 0.12s, color 0.12s; }
#llmDefinition .llm-cl:hover .llm-cl-x { opacity: 0.8; }
#llmDefinition .llm-cl:hover .llm-cl-x:hover { opacity: 1; color: #f28b82; }
"""
css = ac("modelStyling", modelName="subs2srs")["css"]
if MARK not in css:
    ac("updateModelStyling", model={"name": "subs2srs", "css": css.rstrip() + "\n\n" + CSS})
    print("css: × only on hover")
else:
    print("already there")

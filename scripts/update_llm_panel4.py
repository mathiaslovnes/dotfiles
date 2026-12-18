#!/usr/bin/env python3
"""解説 pill: "解説 / 使い分け" titles instead of the g/c keys. A title is bright while its
part is showing; 使い分け and the slash only appear when the note has a contrast.
Close the Browser and any Cards window before running."""
import json, re, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

SUMMARY = ('<summary><span class="t t-exp">解説</span>{{#llm-contrast}}<span class="t-sep">/</span>'
           '<span class="t t-con">使い分け</span>{{/llm-contrast}}</summary>')
OLD_SUMMARY = re.compile(r'<summary>解説<span class="llm-keys">.*?</summary>', re.S)

OLD_CSS = re.compile(r"/\* what the panel holds and shows:.*?#llmDefinition:not\(\.has-con\) \.k-con \{ display: none; \}\n", re.S)
MARK = "/* 解説 v4: part titles */"
CSS = MARK + """
/* 解説 / 使い分け in the pill: a title is bright while its part is showing, dim while hidden */
#llmDefinition summary .t, #llmDefinition summary .t-sep { display: inline; margin: 0; transition: color 0.15s; }
#llmDefinition summary .t-sep { color: #5d6570; }
#llmDefinition[open] summary .t { color: #5d6570; }
#llmDefinition[open]:not(.hide-exp) .t-exp,
#llmDefinition[open]:not(.hide-con) .t-con { color: #e6e6e6; }
#llmDefinition:not(.has-con) .t-sep,
#llmDefinition:not(.has-con) .t-con { display: none; }
"""

for model in ("subs2srs", "core6k"):
    changed = {}
    for name, sides in ac("modelTemplates", modelName=model).items():
        back, n = OLD_SUMMARY.subn(lambda m: SUMMARY, sides["Back"])
        if n:
            changed[name] = {"Front": sides["Front"], "Back": back}
    if changed:
        ac("updateModelTemplates", model={"name": model, "templates": changed})
    css = ac("modelStyling", modelName=model)["css"]
    new, removed = OLD_CSS.subn("", css)
    if MARK not in new:
        new = new.rstrip() + "\n\n" + CSS
    if new != css:
        ac("updateModelStyling", model={"name": model, "css": new})
    print(f"{model}: summary updated in {list(changed)}, key styles removed: {removed}, "
          f"titles css: {'added' if MARK not in css else 'already there'}")

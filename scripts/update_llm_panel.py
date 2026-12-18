#!/usr/bin/env python3
"""解説 panel for subs2srs and core6k: explanation and contrast as separate parts, so
g shows the explanation, c the contrast, both keys both (the 解説 pill still opens all).
The panel now also appears on cards that only have a contrast.
Close the Browser / Cards windows first. Safe to run again."""
import json, re, urllib.request

PANEL = """<details id="llmDefinition" class="{{#llm-definition}}has-exp{{/llm-definition}} {{#llm-contrast}}has-con{{/llm-contrast}}">
  <summary>解説</summary>
  <div class="llm-body">
    {{#llm-definition}}
    <div class="llm-exp">
      {{#llm-definition-audio}}<span class="llm-audio">{{llm-definition-audio}}</span>{{/llm-definition-audio}}
      <div class="llm-text">{{llm-definition}}</div>
    </div>
    {{/llm-definition}}
    {{#llm-contrast}}<div class="llm-contrast">{{llm-contrast}}</div>{{/llm-contrast}}
  </div>
</details>"""
OLD = re.compile(r'\{\{#llm-definition\}\}\s*<details id="llmDefinition">.*?</details>\s*\{\{/llm-definition\}\}', re.S)
CSS = """

/* 解説 panel: explanation (g) and contrast (c) shown separately or together */
#llmDefinition:not(.has-exp):not(.has-con) { display: none; }
#llmDefinition .llm-body { display: block; }
#llmDefinition .llm-exp { display: flex; align-items: flex-start; gap: 12px; }
#llmDefinition.hide-exp .llm-exp,
#llmDefinition.hide-con .llm-contrast { display: none; }
#llmDefinition .llm-exp:has(.llm-audio) + .llm-contrast { margin-left: 38px; }
#llmDefinition .llm-contrast:first-child,
#llmDefinition.hide-exp .llm-contrast { margin: 0; padding-top: 0; border-top: none; }
"""


def a(action, **p):
    r = urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:8765", data=json.dumps({"action": action, "version": 6, "params": p}).encode()), timeout=60)
    res = json.loads(r.read())
    if res.get("error"):
        raise SystemExit(f"{action}: {res['error']}")
    return res["result"]


for m in ("subs2srs", "core6k"):
    tmpls = a("modelTemplates", modelName=m)
    changed = {}
    for name, sides in tmpls.items():
        back = sides["Back"]
        if 'class="llm-exp"' in back:
            continue
        found = OLD.findall(back)
        assert len(found) == 1, f"{m}/{name}: expected one 解説 block, found {len(found)}"
        changed[name] = {"Back": OLD.sub(lambda _: PANEL, back)}
    if changed:
        a("updateModelTemplates", model={"name": m, "templates": changed})
        print(f"{m}: template updated")
    else:
        print(f"{m}: template already updated")
    css = a("modelStyling", modelName=m)["css"]
    if "has-exp" in css:
        print(f"{m}: styling already updated")
    else:
        a("updateModelStyling", model={"name": m, "css": css + CSS})
        print(f"{m}: styling updated")

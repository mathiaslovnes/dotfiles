#!/usr/bin/env python3
"""解説 panel: only on notes with an explanation, g/c indicators in the pill,
× per contrast line (styles), old <br> contrasts converted to one line per element.
Close the Browser and any Cards window before running."""
import json, re, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

BLOCK = """{{#llm-definition}}
<details id="llmDefinition" class="has-exp {{#llm-contrast}}has-con{{/llm-contrast}}">
  <summary>解説<span class="llm-keys"><span class="k k-exp">g</span>{{#llm-contrast}}<span class="k k-con">c</span>{{/llm-contrast}}</span></summary>
  <div class="llm-body">
    <div class="llm-exp">
      {{#llm-definition-audio}}<span class="llm-audio">{{llm-definition-audio}}</span>{{/llm-definition-audio}}
      <div class="llm-text">{{llm-definition}}</div>
    </div>
    {{#llm-contrast}}<div class="llm-contrast">{{llm-contrast}}</div>{{/llm-contrast}}
  </div>
</details>
{{/llm-definition}}"""

MARK = "/* 解説 v2: g/c indicators, × per contrast line */"
CSS = MARK + """
/* what the panel holds and shows: a key is filled while its part is visible,
   outlined while hidden; c is missing when there is no contrast */
#llmDefinition .llm-keys { display: inline-flex; gap: 4px; margin: 0 0 0 4px; }
#llmDefinition .llm-keys .k {
  display: inline-flex; align-items: center; justify-content: center;
  box-sizing: border-box; min-width: 17px; height: 17px; margin: 0; padding: 0 4px;
  font: 600 11px/1 -apple-system, system-ui, sans-serif;
  border: 1px solid rgba(255, 255, 255, 0.28); border-radius: 4px;
  color: #8a94a2; background: transparent;
}
#llmDefinition[open]:not(.hide-exp) .k-exp,
#llmDefinition[open]:not(.hide-con) .k-con { background: #8ab4f8; border-color: #8ab4f8; color: #1d1f23; }
#llmDefinition:not(.has-con) .k-con { display: none; }

/* one contrast per line; × in front of each removes it (desktop review only) */
#llmDefinition .llm-cl { margin: 0; }
#llmDefinition .llm-cl:has(.llm-cl-x) { padding-left: 1.4em; text-indent: -1.4em; }
#llmDefinition .llm-cl-x {
  display: inline-block; width: 1.4em; margin: 0; text-indent: 0;
  color: #6f7885; opacity: 0.5; cursor: pointer; user-select: none;
}
#llmDefinition .llm-cl:hover .llm-cl-x { opacity: 0.9; }
#llmDefinition .llm-cl-x:hover { color: #f28b82; opacity: 1; }
"""

details = re.compile(r'(\{\{#llm-definition\}\}\s*)?<details id="llmDefinition".*?</details>(\s*\{\{/llm-definition\}\})?', re.S)

for model in ("subs2srs", "core6k"):
    tmpls = ac("modelTemplates", modelName=model)
    changed = {}
    for name, sides in tmpls.items():
        back, n = details.subn(lambda m: BLOCK, sides["Back"])
        if n:
            assert n == 1, f"{model}/{name}: {n} panels"
            changed[name] = {"Front": sides["Front"], "Back": back}
    if changed:
        ac("updateModelTemplates", model={"name": model, "templates": changed})
    css = ac("modelStyling", modelName=model)["css"]
    if MARK not in css:
        ac("updateModelStyling", model={"name": model, "css": css.rstrip() + "\n\n\n" + CSS})
    print(f"{model}: templates updated {list(changed)}, css {'already had it' if MARK in css else 'added'}")

# contrasts written as "line<br>line" -> one element per line
nids = ac("findNotes", query='"llm-contrast:_*"')
moved = 0
for info in ac("notesInfo", notes=nids):
    value = info["fields"]["llm-contrast"]["value"]
    if 'class="llm-cl"' in value:
        continue
    lines = [x for x in re.split(r"<br\s*/?>", value) if x.strip()]
    new = "".join(f'<div class="llm-cl">{x}</div>' for x in lines)
    ac("updateNoteFields", note={"id": info["noteId"], "fields": {"llm-contrast": new}})
    moved += 1
print(f"contrasts: {len(nids)} notes, {moved} converted to one line per element")

for model in ("subs2srs", "core6k"):
    for name, sides in ac("modelTemplates", modelName=model).items():
        b = sides["Back"]
        print(model, name, "wrapped:", "{{#llm-definition}}\n<details" in b, "keys:", "llm-keys" in b)

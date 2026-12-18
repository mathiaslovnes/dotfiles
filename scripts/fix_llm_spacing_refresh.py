#!/usr/bin/env python3
"""1. core6k: more space above the 解説 pill, less below (its layout around it differs from subs2srs)
2. both note types: no focus ring on the pill after clicking it
3. add-on: redraw the card in the reviewer after `g` generates an explanation"""
import json, os, urllib.request

ADDON = os.path.expanduser("~/Library/Application Support/Anki2/addons21/ai_language_explainer_claude")

def anki(action, **params):
    req = urllib.request.Request("http://127.0.0.1:8765",
        data=json.dumps({"action": action, "version": 6, "params": params}).encode())
    res = json.loads(urllib.request.urlopen(req, timeout=30).read())
    if res.get("error"):
        raise SystemExit(f"AnkiConnect {action}: {res['error']}")
    return res["result"]

FOCUS = "\n#llmDefinition summary:focus, #llmDefinition summary:focus-visible { outline: none; }\n"
for model in ("subs2srs", "core6k"):
    css = anki("modelStyling", modelName=model)["css"]
    new = css
    if model == "core6k":
        old = "#llmDefinition {\n  max-width: 640px;\n  margin: 12px auto 24px;\n}"
        assert new.count(old) == 1, f"{model}: margin rule not found as expected"
        new = new.replace(old, "#llmDefinition {\n  max-width: 640px;\n  margin: 24px auto 0;\n}")
    if "summary:focus" not in new:
        new += FOCUS
    if new != css:
        anki("updateModelStyling", model={"name": model, "css": new})
        print(f"styling updated: {model}")

p = os.path.join(ADDON, "alx", "reviewer.py")
s = open(p, encoding="utf-8").read()
old = "                        card.load()  # Refresh the card to show new content\n"
new = ("                        # redraw the card on screen so the new explanation shows up\n"
       "                        if mw.state == \"review\" and mw.reviewer.card and mw.reviewer.card.id == card.id:\n"
       "                            mw.reviewer._redraw_current_card()\n"
       "                        else:\n"
       "                            card.load()\n")
if "_redraw_current_card" in s:
    print("add-on: already patched")
else:
    assert s.count(old) == 1, "add-on: anchor not found"
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    print("add-on: reviewer redraw patched (restart Anki)")

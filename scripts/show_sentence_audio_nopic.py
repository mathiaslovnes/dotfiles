#!/usr/bin/env python3
"""subs2srs back: show the sentence audio button next to the word audio button on cards
without a picture (it was hidden there). Close the Browser and Cards windows first."""
import json, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

OLD = """    <span class="audio sentenceAudio-no-picture" style="display:none">
        {{sentenceAudio}}
    </span>"""
NEW = """    {{#sentenceAudio}}<span class="audio sentenceAudio-no-picture">
        {{sentenceAudio}}
    </span>{{/sentenceAudio}}"""
MARK = "/* sentence audio button on cards without a picture */"
CSS = MARK + "\n.audio-buttons-no-picture .sentenceAudio-no-picture { margin-left: 6px; }\n"

name = "Eminent V2.4 Improved"
t = ac("modelTemplates", modelName="subs2srs")[name]
if OLD in t["Back"]:
    assert t["Back"].count(OLD) == 1
    ac("updateModelTemplates", model={"name": "subs2srs", "templates": {name: {"Front": t["Front"], "Back": t["Back"].replace(OLD, NEW)}}})
    print("template: sentence audio button shown")
else:
    print("template: already done" if NEW in t["Back"] else "template: block not found, nothing changed")
css = ac("modelStyling", modelName="subs2srs")["css"]
if MARK not in css:
    ac("updateModelStyling", model={"name": "subs2srs", "css": css.rstrip() + "\n\n" + CSS})
    print("css: gap added")

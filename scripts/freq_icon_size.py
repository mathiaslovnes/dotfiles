#!/usr/bin/env python3
"""subs2srs: 頻 in the frequency badge as tall as the number (kanji are drawn 130% larger
by the myfont rule, so 0.75em lines it up with the digits)."""
import json, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

MARK = "/* 頻 as tall as the number */"
css = ac("modelStyling", modelName="subs2srs")["css"]
if MARK not in css:
    css = css.rstrip() + "\n\n" + MARK + "\n#freq .freq-ico { font-size: 0.75em; }\n"
    ac("updateModelStyling", model={"name": "subs2srs", "css": css})
    print("css: 頻 size set")
else:
    print("already there")

#!/usr/bin/env python3
"""解説 panel: also shown for a contrast without an explanation (pill reads just 使い分け);
contrast furigana sits above the word without touching it or spreading it apart, and only
over the kanji (existing contrasts converted). Close the Browser and Cards windows first."""
import html, json, re, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

BLOCK = """<details id="llmDefinition" class="{{#llm-definition}}has-exp{{/llm-definition}} {{#llm-contrast}}has-con{{/llm-contrast}}">
  <summary>{{#llm-definition}}<span class="t t-exp">解説</span>{{#llm-contrast}}<span class="t-sep">/</span>{{/llm-contrast}}{{/llm-definition}}{{#llm-contrast}}<span class="t t-con">使い分け</span>{{/llm-contrast}}</summary>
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
details = re.compile(r'(\{\{#llm-definition\}\}\s*)?<details id="llmDefinition".*?</details>(\s*\{\{/llm-definition\}\})?', re.S)

MARK = "/* 解説 v5: contrast furigana */"
CSS = MARK + """
/* furigana sits just above its kanji: it no longer runs into the kanji or spreads them apart */
#llmDefinition .llm-contrast ruby { position: relative; display: inline-block; text-indent: 0; }
#llmDefinition .llm-contrast rt {
  position: absolute; left: 50%; bottom: calc(50% + 1.15em); transform: translateX(-50%);
  font-size: 0.55em; line-height: 1; white-space: nowrap; text-indent: 0;
}
"""

def is_kana(s):
    return bool(s) and all("぀" <= c <= "ヿ" or c == "ー" for c in s)

def hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)

def ruby(word, reading):
    """Same as the add-on: furigana over the kanji only."""
    parts = re.findall(r"[ぁ-ゟァ-ヿー]+|[^ぁ-ゟァ-ヿー]+", word)
    m = re.fullmatch("".join(f"({re.escape(hira(p))})" if is_kana(p) else "(.+?)" for p in parts), hira(reading))
    if not m:
        return f"<ruby>{word}<rt>{reading}</rt></ruby>"
    return "".join(p if is_kana(p) else f"<ruby>{p}<rt>{reading[m.start(i + 1):m.end(i + 1)]}</rt></ruby>"
                   for i, p in enumerate(parts))

for model in ("subs2srs", "core6k"):
    changed = {}
    for name, sides in ac("modelTemplates", modelName=model).items():
        back, n = details.subn(lambda m: BLOCK, sides["Back"])
        if n and back != sides["Back"]:
            changed[name] = {"Front": sides["Front"], "Back": back}
    if changed:
        ac("updateModelTemplates", model={"name": model, "templates": changed})
    css = ac("modelStyling", modelName=model)["css"]
    if MARK not in css:
        ac("updateModelStyling", model={"name": model, "css": css.rstrip() + "\n\n" + CSS})
    print(f"{model}: panel updated in {list(changed)}, furigana css {'already there' if MARK in css else 'added'}")

done = 0
for info in ac("notesInfo", notes=ac("findNotes", query='"llm-contrast:_*"')):
    v = info["fields"]["llm-contrast"]["value"]
    new = re.sub(r"<ruby>([^<]+)<rt>([^<]+)</rt></ruby>", lambda m: ruby(m.group(1), m.group(2)), v)
    if new != v:
        ac("updateNoteFields", note={"id": info["noteId"], "fields": {"llm-contrast": new}})
        done += 1
print(f"contrasts with furigana moved onto the kanji: {done}")

#!/usr/bin/env python3
"""subs2srs:
- cards without a picture: word/sentence audio in one pill (語 ▷ | 文 ▷), lines joined to it,
  700px wide like a picture; the front gets the same pill with only 語
- frequency badge: 頻 instead of "freq", number with a thousands separator
Close the Browser and Cards windows first."""
import json, re, urllib.request

def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.load(urllib.request.urlopen(req))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

NAME = "Eminent V2.4 Improved"
BLOCK = re.compile(r'(<div class="audio-buttons-no-picture">\s*<div class="audio-divider-no-picture"></div>)'
                   r'(.*?)(<div class="audio-divider-no-picture"></div>\s*</div>)', re.S)
BACK_PILL = ('\n    <span class="audio-pill">'
             '{{#wordAudio}}<span class="audio wordAudio-no-picture"><span class="audio-lbl">語</span>{{wordAudio}}</span>{{/wordAudio}}'
             '{{#sentenceAudio}}<span class="audio sentenceAudio-no-picture"><span class="audio-lbl">文</span>{{sentenceAudio}}</span>{{/sentenceAudio}}'
             '</span>\n    ')
FRONT_PILL = ('\n    {{#wordAudio}}<span class="audio-pill"><span class="audio wordAudio-no-picture audio-front">'
              '<span class="audio-lbl">語</span>{{wordAudio}}</span></span>{{/wordAudio}}\n    ')

FREQ_OLD = 'freq <span id="freqNumber">{{freq-harmonic-mean}}</span>\n  </div>'
FREQ_NEW = ('<span class="freq-ico">頻</span><span id="freqNumber">{{freq-harmonic-mean}}</span>\n  </div>\n'
            '  <script>(function () {\n'
            '    var e = document.getElementById("freqNumber");\n'
            '    if (e && /^\\s*\\d+\\s*$/.test(e.textContent)) e.textContent = parseInt(e.textContent, 10).toLocaleString("en-US");\n'
            '  })();</script>')

OLD_CSS = "/* sentence audio button on cards without a picture */\n.audio-buttons-no-picture .sentenceAudio-no-picture { margin-left: 6px; }\n"
MARK = "/* audio pill + 頻 badge */"
CSS = MARK + """
/* cards without a picture: one pill (語 = word, 文 = sentence) joined to the lines, as wide as a picture */
.audio-buttons-no-picture { max-width: 700px; margin: 0 auto; }
.audio-buttons-no-picture .audio-divider-no-picture { flex: 1; width: auto; height: 1.5px; }
.audio-pill { display: flex; border: 1.5px solid #fff; border-radius: 6px; }
.audio-pill:not(:has(.audio)) { display: none; }
.audio-pill .audio { display: flex; align-items: center; gap: 3px; margin: 0; padding: 2px 6px 2px 10px; border: none; width: auto; }
.audio-pill .audio + .audio { border-left: 1px solid rgba(255, 255, 255, 0.45); }
.audio-pill .audio-lbl { font-size: 15px; color: #b9c0c8; }
.audio-pill .replay-button svg, .audio-pill .audio-front svg { display: block; width: 30px; height: 30px; transform: none; }

/* frequency badge: 頻 (頻度) in front of the number */
#freq .freq-ico { margin-right: 6px; color: #c9ced4; }
"""

t = ac("modelTemplates", modelName="subs2srs")[NAME]
front, back = t["Front"], t["Back"]
front, nf = BLOCK.subn(lambda m: m.group(1) + FRONT_PILL + m.group(3), front)
back, nb = BLOCK.subn(lambda m: m.group(1) + BACK_PILL + m.group(3), back)
assert nf == 1 and nb == 1, f"audio blocks found: front {nf}, back {nb}"
if FREQ_OLD in back:
    back = back.replace(FREQ_OLD, FREQ_NEW)
elif "freq-ico" not in back:
    raise SystemExit("freq badge not found; nothing changed")
ac("updateModelTemplates", model={"name": "subs2srs", "templates": {NAME: {"Front": front, "Back": back}}})
print("templates: audio pill (front and back), 頻 badge")

css = ac("modelStyling", modelName="subs2srs")["css"].replace(OLD_CSS, "")
if MARK not in css:
    css = css.rstrip() + "\n\n" + CSS
ac("updateModelStyling", model={"name": "subs2srs", "css": css})
print("css: updated")

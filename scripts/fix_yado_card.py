"""Fix the sentence-pitch of the 宿す card (note 1738751224767): the reading やど had come loose
and sat after 体内に as italic text, and 宿 had no furigana or pitch."""
import json, os, urllib.request


def ac(a, **p):
    r = json.load(urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:8765", json.dumps({"action": a, "version": 6, "params": p}).encode())))
    if r.get("error"):
        raise SystemExit("AnkiConnect: " + r["error"])
    return r["result"]


nid = 1738751224767
sp = ac("notesInfo", notes=[nid])[0]["fields"]["sentence-pitch"]["value"]
backup = os.path.expanduser("~/Documents/anki-script-output/removed/sentence-pitch-1738751224767-20261029.html")
if not os.path.exists(backup):
    open(backup, "w").write(sp)
fixes = [
    ('<span class="mo l">に<i>やど</i></span>', '<span class="mo l">に</span>'),
    ('<i><span class="u" data-o="1" style="--fc:3;--bc:1"><span class="rb"><span class="kifuku">宿</span></span></span>'
     '<span class="u"><span class="rt"></span><span class="rb"><span class="mo h">し</span></span></span></i>',
     '<i><span class="u ps"><span class="rt"><span class="mo l kifuku">や</span><span class="mo h up kifuku">ど</span></span>'
     '<span class="rb"><span class="kifuku">宿</span></span></span>'
     '<span class="u"><span class="rt"></span><span class="rb"><span class="mo h kifuku">し</span></span></span></i>'),
]
for old, new in fixes:
    if sp.count(old) != 1:
        raise SystemExit("already fixed or changed: " + old[:50])
    sp = sp.replace(old, new)
ac("updateNoteFields", note={"id": nid, "fields": {"sentence-pitch": sp}})
print("fixed")

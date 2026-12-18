"""Fix the sentence-pitch of the 彷徨う card (note 1727299520718): 彷徨 was read ほうこう (the noun)
instead of さま(よって), and the pitch was drawn for that. Correct: さまよ＼っていたんだ."""
import json, os, urllib.request


def ac(a, **p):
    r = json.load(urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:8765", json.dumps({"action": a, "version": 6, "params": p}).encode())))
    if r.get("error"):
        raise SystemExit("AnkiConnect: " + r["error"])
    return r["result"]


nid = 1727299520718
sp = ac("notesInfo", notes=[nid])[0]["fields"]["sentence-pitch"]["value"]
bk = os.path.expanduser("~/Documents/anki-script-output/removed/sentence-pitch-1727299520718-20261029.html")
if not os.path.exists(bk):
    open(bk, "w").write(sp)
old = ('<span class="u ps"><span class="rt"><span class="mo l heiban">ほ</span><span class="mo h up heiban">う</span>'
       '<span class="mo h heiban">こ</span><span class="mo h heiban">う</span></span><span class="rb"><span class="heiban">彷徨</span></span></span>'
       '<span class="u"><span class="rt"></span><span class="rb"><span class="mo h">よ</span></span></span>'
       '<span class="u"><span class="rt"></span><span class="rb"><span class="mo h">っ</span><span class="mo h">て</span></span></span>'
       '<span class="u"><span class="rt"></span><span class="rb"><span class="mo h kifuku">い</span><span class="mo h kifuku">た</span><span class="mo l dn">ん</span></span></span>')
new = ('<span class="u ps"><span class="rt"><span class="mo l kifuku">さ</span><span class="mo h up kifuku">ま</span></span>'
       '<span class="rb"><span class="kifuku">彷徨</span></span></span>'
       '<span class="u"><span class="rt"></span><span class="rb"><span class="mo h kifuku">よ</span></span></span>'
       '<span class="u"><span class="rt"></span><span class="rb"><span class="mo l dn">っ</span><span class="mo l">て</span></span></span>'
       '<span class="u"><span class="rt"></span><span class="rb"><span class="mo l">い</span><span class="mo l">た</span><span class="mo l">ん</span></span></span>')
if sp.count(old) != 1:
    raise SystemExit("already fixed or changed")
ac("updateNoteFields", note={"id": nid, "fields": {"sentence-pitch": sp.replace(old, new)}})
print("fixed")

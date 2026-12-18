#!/usr/bin/env python3
"""After generating an explanation (g) or contrast (c), open the panel on that part; the
other part stays visible only if it was visible before."""
import os, sys
os.chdir(os.path.expanduser(sys.argv[1]))

def edit(p, pairs):
    s = open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, f"{p}: expected 1 of {a[:60]!r}, found {s.count(a)}"
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)

edit("alx/panel.py", [
    ('''__all__ = ["panel"]''', '''_VISIBLE_JS = """(function (part) {
  var d = document.getElementById('llmDefinition');
  if (!d) return false;
  d._stale = 1;                     // the redraw replaces this element
  return d.open && !d.classList.contains('hide-' + part);
})(%s)"""

_REVEAL_JS = """(function (part, keepOther) {
  var tries = 0;
  (function go() {
    var d = document.getElementById('llmDefinition');
    if (!d || d._stale) { if (tries++ < 60) setTimeout(go, 50); return; }   // wait for the redraw
    if (!d._alx) {
      d._alx = 1;
      d.addEventListener('toggle', function () { if (!d.open) d.classList.remove('hide-exp', 'hide-con'); });
    }
    var other = part === 'exp' ? 'con' : 'exp';
    d.classList.remove('hide-' + part);
    d.classList.toggle('hide-' + other, !keepOther && d.classList.contains('has-' + other));
    d.open = true;
  })();
})(%s, %s);"""


def redraw_and_reveal(part: str) -> None:
    """Redraw the card after `part` ("exp"/"con") was generated and open the panel on it.
    The other part stays visible only if it was visible before."""
    if mw.state != "review" or not mw.reviewer.card:
        return
    if mw.reviewer.state != "answer":
        mw.reviewer._redraw_current_card()
        return
    other = "con" if part == "exp" else "exp"
    nid = mw.reviewer.card.nid

    def redraw(other_visible) -> None:
        if mw.state != "review" or not mw.reviewer.card or mw.reviewer.card.nid != nid:
            return
        mw.reviewer._redraw_current_card()
        mw.reviewer.web.eval(_REVEAL_JS % (json.dumps(part), json.dumps(bool(other_visible))))

    mw.reviewer.web.evalWithCallback(_VISIBLE_JS % json.dumps(other), redraw)


__all__ = ["panel", "redraw_and_reveal"]'''),
])

edit("alx/contrast.py", [
    ('''        if mw.state == "review" and mw.reviewer.card and mw.reviewer.card.nid == nid:
            mw.reviewer._redraw_current_card()
            from .panel import panel
            mw.progress.single_shot(300, lambda: panel("con", "show"))''',
     '''        if mw.state == "review" and mw.reviewer.card and mw.reviewer.card.nid == nid:
            from .panel import redraw_and_reveal
            redraw_and_reveal("con")'''),
])

edit("alx/reviewer.py", [
    ('''                        if mw.state == "review" and mw.reviewer.card and mw.reviewer.card.id == card.id:
                            mw.reviewer._redraw_current_card()''',
     '''                        if mw.state == "review" and mw.reviewer.card and mw.reviewer.card.id == card.id:
                            from .panel import redraw_and_reveal
                            redraw_and_reveal("exp")'''),
])
print("patched")

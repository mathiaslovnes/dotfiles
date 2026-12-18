#!/usr/bin/env python3
"""Answer-side-only keys, per-line remove buttons for the contrast."""
import os, sys
os.chdir(os.path.expanduser(sys.argv[1]))

def edit(p, pairs):
    s = open(p, encoding="utf-8").read()
    for a, b, n in pairs:
        assert s.count(a) == n, f"{p}: expected {n} of {a[:60]!r}, found {s.count(a)}"
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)

# ---- __init__.py: keys only on the answer side, Shift+G wrapped, new hooks ----
edit("__init__.py", [
    ('''    if mw.state != "review" or not mw.reviewer.card:
        return
    if _note_has(''',
     '''    if mw.state != "review" or not mw.reviewer.card or mw.reviewer.state != "answer":
        return
    if _note_has(''', 2),
    ('''def _contrast_regen_key() -> None:
    from .alx.contrast import start_contrast
    start_contrast()


def _explain_audio_key() -> None:
    """Cmd+R: show the explanation and play its audio."""
    from .alx.panel import panel
    panel("exp", "show")
    _card_key("explain")''',
     '''def _answer_side() -> bool:
    from aqt import mw
    return mw.state == "review" and bool(mw.reviewer.card) and mw.reviewer.state == "answer"


def _contrast_regen_key() -> None:
    if _answer_side():
        from .alx.contrast import start_contrast
        start_contrast()


def _regen_explanation_key() -> None:
    if _answer_side():
        process_current_card()


def _explain_audio_key() -> None:
    """Cmd+R: show the explanation and play its audio."""
    if _answer_side():
        from .alx.panel import panel
        panel("exp", "show")
        _card_key("explain")''', 1),
    ('        ("Shift+G", process_current_card),\n', '        ("Shift+G", _regen_explanation_key),\n', 1),
    ('''        anki_hooks.note_will_be_added.append(on_note_will_be_added)
''', '''        anki_hooks.note_will_be_added.append(on_note_will_be_added)
        from .alx.contrast import add_remove_buttons, on_js_message as contrast_js_message
        gui_hooks.webview_did_receive_js_message.append(contrast_js_message)
        gui_hooks.card_will_show.append(add_remove_buttons)
''', 1),
])

# ---- panel.py: never flip to the answer ----
edit("alx/panel.py", [
    ('''    if mw.state != "review" or not mw.reviewer.card:
        return
    js = _JS % (json.dumps(part), json.dumps(mode))
    if mw.reviewer.state == "question":
        mw.reviewer._showAnswer()
        mw.progress.single_shot(250, lambda: mw.reviewer.web.eval(js))
    else:
        mw.reviewer.web.eval(js)''',
     '''    if mw.state != "review" or not mw.reviewer.card or mw.reviewer.state != "answer":
        return
    mw.reviewer.web.eval(_JS % (json.dumps(part), json.dumps(mode)))''', 1),
])

# ---- contrast.py: one element per line, × to remove a line ----
edit("alx/contrast.py", [
    ('''        note[cf] = "<br>".join(lines)            # replaces an earlier contrast''',
     '''        note[cf] = "".join(f'<div class="llm-cl">{line}</div>' for line in lines)  # replaces an earlier one''', 1),
    ('''__all__ = ["start_contrast"]''', '''def _lines(value: str) -> list:
    found = re.findall(r'<div class="llm-cl">(.*?)</div>', value or "", re.S)
    if found:
        return found
    return [part for part in re.split(r"<br\\s*/?>", value or "") if part.strip()]   # older format


def remove_line(nid: int, index: int) -> None:
    try:
        note = mw.col.get_note(nid)
    except Exception:
        return
    cf = fcfg(note, "contrast_field") or DEFAULT_CONTRAST_FIELD
    if cf not in note:
        return
    lines = _lines(note[cf])
    if 0 <= index < len(lines):
        del lines[index]
        note[cf] = "".join(f'<div class="llm-cl">{line}</div>' for line in lines)
        mw.col.update_note(note)
        card = mw.reviewer.card if mw.state == "review" else None
        if card and card.nid == nid:
            card.note(reload=True)   # so c / g see the edited field without a redraw


def on_js_message(handled, message, context):
    """× on a contrast line sends alx_cdel:<note id>:<line index>."""
    if isinstance(message, str) and message.startswith("alx_cdel:"):
        try:
            _, nid, index = message.split(":")
            remove_line(int(nid), int(index))
        except Exception as e:
            debug_log(f"contrast: remove failed: {e}")
        return (True, None)
    return handled


_REMOVE_JS = """<script>
(function () {
  if (typeof pycmd !== 'function') return;
  var box = document.querySelector('#llmDefinition .llm-contrast');
  if (!box) return;
  box.querySelectorAll('.llm-cl').forEach(function (line) {
    if (line.querySelector('.llm-cl-x')) return;
    var x = document.createElement('span');
    x.className = 'llm-cl-x';
    x.textContent = '×';
    x.title = 'Remove this word from the contrast';
    x.addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      var index = Array.prototype.indexOf.call(box.querySelectorAll('.llm-cl'), line);
      pycmd('alx_cdel:%d:' + index);
      line.remove();
      if (!box.querySelector('.llm-cl')) {
        var d = document.getElementById('llmDefinition');
        box.remove();
        if (d) {
          d.classList.remove('has-con', 'hide-con');
          if (d.classList.contains('hide-exp')) d.open = false;
        }
      }
    });
    line.insertBefore(x, line.firstChild);
  });
})();
</script>"""


def add_remove_buttons(text: str, card, kind: str) -> str:
    """Desktop review, answer side: a × in front of every contrast line."""
    if kind == "reviewAnswer" and 'class="llm-cl"' in text:
        return text + _REMOVE_JS % card.nid
    return text


__all__ = ["start_contrast", "on_js_message", "add_remove_buttons"]''', 1),
])
print("patched")

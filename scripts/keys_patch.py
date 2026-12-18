#!/usr/bin/env python3
"""g / c / Cmd+R / Shift+C keys for the 解説 panel; contrast prompt and redraw fixes."""
import os, re, sys
os.chdir(os.path.expanduser(sys.argv[1]))

p = "__init__.py"; s = open(p, encoding="utf-8").read()
new_funcs = '''def _note_has(field_key: str, default: str = "") -> bool:
    from aqt import mw
    from .alx.profiles import fcfg, profile_for
    card = mw.reviewer.card if mw.state == "review" else None
    if not card:
        return False
    note = card.note()
    if profile_for(note.note_type()["name"]) is None:
        return False
    f = fcfg(note, field_key) or default
    return bool(f) and f in note and bool(note[f].strip())


def _g_key() -> None:
    """g: show/hide the explanation in the 解説 panel; generate it if there is none.
    Shift+G always opens the generate dialog (e.g. to regenerate)."""
    from aqt import mw
    if mw.state != "review" or not mw.reviewer.card:
        return
    if _note_has("explanation_field"):
        from .alx.panel import panel
        panel("exp")
    else:
        process_current_card()


def _c_key() -> None:
    """c: show/hide the contrast in the 解説 panel; make one (pick the words first) if
    there is none. Shift+C always makes a new one."""
    from aqt import mw
    if mw.state != "review" or not mw.reviewer.card:
        return
    if _note_has("contrast_field", "llm-contrast"):
        from .alx.panel import panel
        panel("con")
    else:
        from .alx.contrast import start_contrast
        start_contrast()


def _contrast_regen_key() -> None:
    from .alx.contrast import start_contrast
    start_contrast()


def _explain_audio_key() -> None:
    """Cmd+R: show the explanation and play its audio."""
    from .alx.panel import panel
    panel("exp", "show")
    _card_key("explain")


def _add_card_keys(state, shortcuts) -> None:'''
a = s.index("def _g_key() -> None:")
b = s.index("def _add_card_keys(state, shortcuts) -> None:")
s = s[:a] + new_funcs + s[b + len("def _add_card_keys(state, shortcuts) -> None:"):]
s, n = re.subn(r'\("Ctrl\+R", lambda: _card_key\("explain"\)\),[^\n]*',
               '("Ctrl+R", _explain_audio_key),  # Qt\'s Ctrl = Cmd on macOS', s)
assert n == 1, "Ctrl+R binding"
assert s.count('        ("c", _c_key),\n') == 1, "c binding"
s = s.replace('        ("c", _c_key),\n', '        ("c", _c_key),\n        ("Shift+C", _contrast_regen_key),\n')
open(p, "w", encoding="utf-8").write(s)

p = "alx/contrast.py"; s = open(p, encoding="utf-8").read()
line = '''    "- Exactly one line for 「{word}」 and one for every word listed above; do not skip any.\\n"\n'''
assert s.count(line) == 1, "skip rule"
s = s.replace(line, "")
old = '''            mw.reviewer._redraw_current_card()
            mw.progress.single_shot(300, lambda: mw.reviewer.web.eval(
                "var d = document.getElementById('llmDefinition'); if (d) d.open = true;"))'''
assert s.count(old) == 1, "contrast redraw"
s = s.replace(old, '''            mw.reviewer._redraw_current_card()
            from .panel import panel
            mw.progress.single_shot(300, lambda: panel("con", "show"))''')
open(p, "w", encoding="utf-8").write(s)
print("patched")

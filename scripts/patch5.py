#!/usr/bin/env python3
"""c works without an explanation; saves are undoable (undo after answering brings the
card back); furigana only over the kanji in contrast lines."""
import os, re, sys
os.chdir(os.path.expanduser(sys.argv[1]))

def edit(p, pairs):
    s = open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, f"{p}: expected 1 of {a[:60]!r}, found {s.count(a)}"
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)

edit("__init__.py", [
    ('''    if not _explanation_first():
        return
    if _note_has("contrast_field", "llm-contrast"):''', '''    if _note_has("contrast_field", "llm-contrast"):'''),
    ('''def _explanation_first() -> bool:
    """The contrast is shown inside the explanation's panel, so it needs an explanation."""
    if _note_has("explanation_field"):
        return True
    from aqt.utils import tooltip
    tooltip("No 解説 yet: press g first")
    return False


''', ''),
    ('''    if _answer_side() and _explanation_first():''', '''    if _answer_side():'''),
])

# note.flush() saves without an undo entry, which wipes Anki's undo history and review
# queue: undoing the next answer then doesn't bring that card back first.
for p in ("alx/processing.py", "alx/menu.py"):
    s = open(p, encoding="utf-8").read()
    s, n = re.subn(r"(?m)^(\s*)note\.flush\(\)\s*$", r"\1note.col.update_note(note)", s)
    assert n == 1, f"{p}: {n} flush calls"
    open(p, "w", encoding="utf-8").write(s)

edit("alx/contrast.py", [
    ('''def _ruby(word: str, reading: str) -> str:
    w = html.escape(word)
    if not reading or reading == word or _is_kana(word):
        return w
    return f"<ruby>{w}<rt>{html.escape(reading)}</rt></ruby>"''',
     '''def _hira(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def _ruby(word: str, reading: str) -> str:
    """Furigana over the kanji only: 取り除く + とりのぞく -> 取(と)り除(のぞ)く."""
    w = html.escape(word)
    if not reading or reading == word or _is_kana(word):
        return w
    parts = re.findall(r"[ぁ-ゟァ-ヿー]+|[^ぁ-ゟァ-ヿー]+", word)
    pattern = "".join(f"({re.escape(_hira(p))})" if _is_kana(p) else "(.+?)" for p in parts)
    m = re.fullmatch(pattern, _hira(reading))
    if not m:
        return f"<ruby>{w}<rt>{html.escape(reading)}</rt></ruby>"
    return "".join(html.escape(p) if _is_kana(p) else
                   f"<ruby>{html.escape(p)}<rt>{html.escape(reading[m.start(i + 1):m.end(i + 1)])}</rt></ruby>"
                   for i, p in enumerate(parts))'''),
])
print("patched")

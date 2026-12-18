#!/usr/bin/env python3
"""c / Shift+C need an explanation: the contrast lives inside the explanation's panel."""
import os, sys
os.chdir(os.path.expanduser(sys.argv[1]))
p = "__init__.py"
s = open(p, encoding="utf-8").read()
pairs = [
    ('''    if _note_has("contrast_field", "llm-contrast"):''',
     '''    if not _explanation_first():
        return
    if _note_has("contrast_field", "llm-contrast"):'''),
    ('''def _answer_side() -> bool:''',
     '''def _explanation_first() -> bool:
    """The contrast is shown inside the explanation's panel, so it needs an explanation."""
    if _note_has("explanation_field"):
        return True
    from aqt.utils import tooltip
    tooltip("No 解説 yet: press g first")
    return False


def _answer_side() -> bool:'''),
    ('''def _contrast_regen_key() -> None:
    if _answer_side():''', '''def _contrast_regen_key() -> None:
    if _answer_side() and _explanation_first():'''),
]
for a, b in pairs:
    assert s.count(a) == 1, f"expected 1 of {a[:50]!r}, found {s.count(a)}"
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
print("patched")

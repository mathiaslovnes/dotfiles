#!/usr/bin/env python3
"""Contrast picker: ask for same-meaning compounds (誹謗中傷 for 中傷); add your own words."""
import os, sys
os.chdir(os.path.expanduser(sys.argv[1]))
p = "alx/contrast.py"
s = open(p, encoding="utf-8").read()
pairs = [
    ('''from aqt.qt import (QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                    QVBoxLayout, QWidget)''',
     '''from aqt.qt import (QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                    QScrollArea, Qt, QVBoxLayout, QWidget)'''),
    ('''    "sentence: 「{sentence}」. Include words a learner could easily confuse with it. "
    "Dictionary form,''',
     '''    "sentence: 「{sentence}」. Include words a learner could easily confuse with it. "
    "Also include set phrases or compounds that contain 「{word}」 if they mean nearly the same thing "
    "(e.g. 誹謗中傷 for 中傷), but not ones that only contain it (e.g. not 中傷記事). "
    "Dictionary form,'''),
    ('''class PickDialog(QDialog):
    """Tick the words to contrast with. Found-in-deck ones start ticked."""

    def __init__(self, word, known, others):
        super().__init__(mw)
        self.setWindowTitle(f"Contrast 「{word}」 with…")
        self.boxes = []''',
     '''class _AddEdit(QLineEdit):
    """Enter adds the typed word instead of pressing Generate."""

    def __init__(self, on_enter):
        super().__init__()
        self._on_enter = on_enter

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._on_enter()
            e.accept()
            return
        super().keyPressEvent(e)


class PickDialog(QDialog):
    """Tick the words to contrast with. Found-in-deck ones start ticked.
    Words the list missed can be typed in below it."""

    def __init__(self, word, known, others, lookup=None):
        super().__init__(mw)
        self.setWindowTitle(f"Contrast 「{word}」 with…")
        self.word, self.lookup, self.readings = word, lookup, {}
        self.boxes = []'''),
    ('''                box = QCheckBox(_label(w, reading))
                box.setProperty("word", w)
                self.boxes.append(box)
                lay.addWidget(box)
        lay.addStretch()''',
     '''                box = QCheckBox(_label(w, reading))
                box.setProperty("word", w)
                self.boxes.append(box)
                lay.addWidget(box)
        self.added = QVBoxLayout()
        lay.addLayout(self.added)
        lay.addStretch()'''),
    ('''        outer.addWidget(scroll)
        buttons = QHBoxLayout()''',
     '''        outer.addWidget(scroll)
        add_row = QHBoxLayout()
        self.add_edit = _AddEdit(self._add)
        self.add_edit.setPlaceholderText("Add a word the list missed")
        add_btn = QPushButton("Add")
        add_btn.setAutoDefault(False)
        qconnect(add_btn.clicked, self._add)
        add_row.addWidget(self.add_edit)
        add_row.addWidget(add_btn)
        outer.addLayout(add_row)
        buttons = QHBoxLayout()'''),
    ('''    def chosen(self) -> list:''',
     '''    def _add(self) -> None:
        w = _clean(self.add_edit.text())
        self.add_edit.clear()
        if not w or w == self.word:
            return
        for b in self.boxes:
            if b.property("word") == w:
                b.setChecked(True)
                return
        reading = self.lookup(w) if self.lookup else ""
        if not self.readings:
            self.added.addWidget(QLabel("<b>Added</b>"))
        self.readings[w] = reading
        box = QCheckBox(_label(w, reading))
        box.setChecked(True)
        box.setProperty("word", w)
        self.boxes.append(box)
        self.added.addWidget(box)

    def chosen(self) -> list:'''),
    ('''        dlg = PickDialog(word, known, others[:6])
        if dlg.exec() and dlg.chosen():''',
     '''        def lookup(w):                           # reading from your card, if you have the word
            hits = [h for h in by_word.get(w, []) if h[0] != nid]
            return hits[0][3] if hits else ""

        dlg = PickDialog(word, known, others[:6], lookup)
        if dlg.exec() and dlg.chosen():
            for w, r in dlg.readings.items():
                readings.setdefault(w, r)'''),
    ('''        if not known and not others:
            tooltip("No near-synonyms found.")
            return
''', ''),
]
for a, b in pairs:
    assert s.count(a) == 1, f"expected 1 of {a[:60]!r}, found {s.count(a)}"
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
print("patched")

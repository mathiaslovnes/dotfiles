#!/usr/bin/env python3
"""Remove the part-of-speech label at the start of the definition, e.g. （名・他スル）, when the
word-classification field already says the same thing (〘名・他スル〙). Labels are compared
after the same notation clean-up as fill_word_class.py (brackets, サ変 -> スル, ダナ -> 形動ダ).
大辞林's （名）スル / （名）他スル / ［名］(スル) count as 〘名・スル〙 / 〘名・他スル〙, and a (ナリ) /
(タリ) right after the label (the classical form) is removed with it.

  - same label in both:              removed from the definition
  - one says less than the other     the more precise one is kept, removed from the definition
    (〘名・スル〙 vs 〘名・自スル〙, 〘他〙 vs 〘他下一〙, 〘動五〙 vs 〘他五〙)
  - word-classification empty:       moved there
  - different label:                 left alone (listed)
  - --upgrade: on Core6k cards whose label came from the conversion (〘名〙, 〘動〙, ...),
    the definition's label replaces it.
  - --prefer-definition: every card where the two labels differ gets the definition's label;
    the old word-classification is replaced entirely (｟…｠ notes too).
  - left alone in every case: definitions where the label is followed by a usage form like
    （副）━と━する, and classical labels like (ナリ) on their own.

  python3 dedupe_definition_pos.py              dry run
  python3 dedupe_definition_pos.py --apply      write  (add --upgrade / --prefer-definition)

Every change is logged to ~/Documents/anki-script-output/removed/definition-pos-<time>.json (note id: old
fields)."""
import importlib.util, json, os, re, sys, time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("fwc", os.path.join(HERE, "fill_word_class.py"))
fwc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fwc)
ac, clean, standard, OPEN, CLOSE, POS, JUNK = fwc.ac, fwc.clean, fwc.standard, fwc.OPEN, fwc.CLOSE, fwc.POS, fwc.JUNK

ROUGH = {"〘名〙", "〘動〙", "〘名・スル〙", "〘副〙", "〘形〙", "〘形動〙", "〘代名〙", "〘感動〙"}
# the definition says 〔自〕 but both are transitive (話を拗らせる, 身を清める): word-classification is kept
WC_WINS = {"拗らせる", "清める"}
SP = r"(?:\s|&nbsp;)*"
# a label at the very start of the definition (after tags/whitespace): 2 the label, 3 a スル after
# it (大辞林), 4 a (ナリ)/(タリ) after it, 5 ｟…｠ notes
LEAD = re.compile(rf"^((?:\s|&nbsp;|<[^>]+>)*)([〘{OPEN}][{POS}]+[〙{CLOSE}])"
                  rf"({SP}[(（]?(?:自他|自|他)?スル[)）]?(?![ァ-ヴー]))?"
                  rf"((?:\s|&nbsp;|<br\s*/?>)*[(（](?:ナリ|タリ)[)）])?"
                  rf"((?:{SP}｟[^｟｠]{{1,6}}｠)*)")
USAGE = re.compile(r"^(?:\s|&nbsp;|<br\s*/?>)*[━―]")    # （副）━と━する: leave these alone
LOG_DIR = os.path.expanduser("~/Documents/anki-script-output/removed")


def key(label):
    """What has to match: the label without its ｟…｠ notes, 形動 and 形動ダ counted as the same."""
    return re.sub(r"｟[^｟｠]*｠", "", label).replace("形動ダ", "形動")


def merged(wc, label):
    """wc plus any ｟…｠ note only the other label had (e.g. ｟古｠)."""
    return wc + "".join(n for n in re.findall(r"｟[^｟｠]*｠", label) if n not in wc)


def def_label(m, word):
    label = standard(clean(m.group(2)), word)
    suru = re.sub(r"[(（）)\s]|&nbsp;", "", m.group(3) or "")
    if suru and "スル" not in label:                     # （名）他スル -> 〘名・他スル〙
        label = label[:-1] + "・" + suru + "〙"
    return label + clean(m.group(5) or "")


def parts(label):
    return re.sub("[〘〙]", "", key(label)).split("・")


def split(part):
    """(transitivity, the rest): 他五 -> (他, 五); 動五 -> ("", 五); スル -> ("", スル)."""
    part = re.sub("^動", "", part)
    t = re.match("自他|自|他", part)
    t = t.group(0) if t else ""
    return t, part[len(t):]


def vaguer(a, b):
    """a says less than b and nothing different: 〘名・スル〙/〘名・自スル〙, 〘他〙/〘他下一〙, 〘動五〙/〘他五〙."""
    pa, pb = parts(a), parts(b)
    if len(pa) != len(pb) or pa == pb:
        return False
    for x, y in zip(pa, pb):
        if x == y:
            continue
        (tx, rx), (ty, ry) = split(x), split(y)
        if not (ty or re.search("[五一二変スル]", ry)):    # only verb parts can be vaguer
            return False
        if (tx and tx != ty) or (rx and rx != ry):
            return False
    return True


def without_label(d, m):
    rest = re.sub(r"^(?:\s|&nbsp;|<br\s*/?>)*", "", d[m.end():])
    new = m.group(1) + rest
    new = re.sub(r"^((?:\s|&nbsp;)*)<div>(?:\s|&nbsp;|<br\s*/?>)*</div>", r"\1", new)   # a now-empty first line
    return new


def main():
    apply, prefer = "--apply" in sys.argv, "--prefer-definition" in sys.argv
    upgrade = prefer or "--upgrade" in sys.argv
    notes = ac("notesInfo", notes=ac("findNotes", query="note:subs2srs"))
    core = set(ac("findNotes", query='"deck:*日本語*::Core6k"'))
    todo, why, examples, differ = [], Counter(), {}, []

    for n in notes:
        f = n["fields"]
        d, wc_raw = f["definition"]["value"], f["word-classification"]["value"]
        m = LEAD.match(d)
        if not m:
            continue
        word = clean(f["wordDictionaryForm"]["value"])
        if JUNK.match(m.group(2)) or USAGE.match(d[m.end():]):
            why["left alone: usage form (━と━する) or classical label"] += 1
            continue
        label = def_label(m, word)
        wc = standard(clean(wc_raw), word) if clean(wc_raw) else ""
        new_wc, reason = None, None
        if not wc:
            new_wc, reason = label, "word-classification empty: label moved there"
        elif key(label) == key(wc):
            new_wc, reason = merged(wc, label), "same label: removed from the definition"
        elif vaguer(label, wc):
            new_wc, reason = merged(wc, label), "word-classification more precise: kept, removed from the definition"
        elif vaguer(wc, label):
            new_wc, reason = merged(label, wc), "definition more precise: moved to word-classification"
        elif word in WC_WINS:
            new_wc, reason = wc, "definition's label is wrong: removed, word-classification kept"
        elif n["noteId"] in core and wc in ROUGH:
            reason = "Core6k label from the conversion -> definition's (--upgrade)"
            new_wc = label if upgrade else None
        else:
            reason = "different label -> definition's (--prefer-definition)"
            new_wc = label if prefer else None
        why[reason] += 1
        if new_wc is None:
            differ.append(f"{word} {wc} → {label}")
            continue
        if new_wc == wc and clean(wc_raw) == wc:
            new_wc = wc_raw                                   # unchanged: keep the field as it was
        todo.append((n["noteId"], word, wc_raw, d, new_wc, without_label(d, m)))
        examples.setdefault(reason, []).append(todo[-1])

    print("\n".join(f"  {v:4}  {k}" for k, v in why.most_common()))
    for reason, items in examples.items():
        print(f"\n{reason}:")
        for nid, word, wc_old, d_old, wc_new, d_new in items[:: max(1, len(items) // 3)][:3]:
            print(f"  {word}  {clean(wc_old) or '∅'} -> {clean(wc_new)}\n    before: {d_old[:90]!r}\n    after:  {d_new[:90]!r}")
    if differ:
        print(f"\nnot changed without the flag ({len(differ)}), word-classification → definition's label:")
        print("  " + "\n  ".join(differ))
    if not apply:
        print("\ndry run: nothing written. Run again with --apply to write.")
        return
    os.makedirs(LOG_DIR, exist_ok=True)
    log = os.path.join(LOG_DIR, f"definition-pos-{time.strftime('%Y%m%d-%H%M%S')}.json")
    json.dump({str(nid): {"definition": d_old, "word-classification": wc_old} for nid, _, wc_old, d_old, _, _ in todo},
              open(log, "w"), ensure_ascii=False)
    for i in range(0, len(todo), 200):
        ac("multi", actions=[{"action": "updateNoteFields", "params": {"note": {"id": nid, "fields": {
            "definition": d_new, "word-classification": wc_new}}}} for nid, _, _, _, wc_new, d_new in todo[i:i + 200]])
    print(f"\nwrote {len(todo)} notes. Log (to undo): {log}")


if __name__ == "__main__":
    main()

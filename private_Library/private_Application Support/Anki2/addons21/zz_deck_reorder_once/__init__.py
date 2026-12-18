"""Deck order keeper (written by Claude, 2026-12-01), profile 'user 1' only.

prefixes.json maps deck id -> invisible sort prefix (Anki sorts deck names by code point).
Every few seconds, any listed deck whose name lost its prefix (e.g. renamed in Anki) gets it back,
so you can rename decks freely and the order stays.
pending.json (optional) maps deck id -> new visible name; applied once, then moved to applied_*.json.
Only renames decks; deck IDs stay the same, so presets, limits and history are untouched."""
import json, os, time, traceback
from aqt import mw, gui_hooks
from aqt.qt import QTimer

HERE = os.path.dirname(__file__)
LOG = os.path.join(HERE, 'log.txt')
PREFIXES = os.path.join(HERE, 'prefixes.json')
PENDING = os.path.join(HERE, 'pending.json')
MODELS_PENDING = os.path.join(HERE, 'models_pending.json')   # {old note type name: new name}, applied once
REPOSITION = os.path.join(HERE, 'reposition.json')
MODELS_REMOVE = os.path.join(HERE, 'models_remove.json')     # {name: id}, removed only if it has no notes           # {"card_ids": [...], "start": n}, applied once
_timer = None


def log(msg):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + msg + '\n')


def _invisible(c):
    return c in '​‌‍⁠' or 0xE0000 <= ord(c) <= 0xE007F


def _split(name):
    parent, _, leaf = name.rpartition('::')
    i = 0
    while i < len(leaf) and _invisible(leaf[i]):
        i += 1
    return parent, leaf[:i], leaf[i:]


def _load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def check():
    if not mw.col or mw.pm.name != 'user 1':
        return
    try:
        dm = mw.col.decks
        prefixes = _load(PREFIXES)
        pending = _load(PENDING)
        changed = False
        for sdid in set(prefixes) | set(pending):
            deck = dm.get(int(sdid), default=False)
            if not deck:
                continue
            parent, cur_prefix, visible = _split(deck['name'])
            want_prefix = prefixes.get(sdid, cur_prefix)
            want_visible = pending.get(sdid, visible)
            new = (parent + '::' if parent else '') + want_prefix + want_visible
            if new != deck['name']:
                old = deck['name']
                dm.rename(deck, new)
                log(f'{old!r} -> {new!r}')
                changed = True
        if pending:
            os.rename(PENDING, os.path.join(HERE, f'applied_{int(time.time())}.json'))
        if changed and mw.state == 'deckBrowser':
            mw.deckBrowser.refresh()
    except Exception:
        log(traceback.format_exc())


def one_shots():
    if not mw.col or mw.pm.name != 'user 1':
        return
    try:
        mp = _load(MODELS_PENDING)
        for old, new in mp.items():
            m = mw.col.models.by_name(old)
            if m:
                m['name'] = new
                mw.col.models.update_dict(m)
                log(f'note type {old!r} -> {new!r}')
        if mp:
            os.rename(MODELS_PENDING, os.path.join(HERE, f'applied_models_{int(time.time())}.json'))
        mr = _load(MODELS_REMOVE)
        for name, mid in mr.items():
            m = mw.col.models.get(int(mid))
            if not m:
                continue
            if mw.col.models.use_count(m):
                log(f'note type {name!r} has notes, NOT removed')
                continue
            mw.col.models.remove(int(mid))
            log(f'removed empty note type {name!r}')
        if mr:
            os.rename(MODELS_REMOVE, os.path.join(HERE, f'applied_remove_{int(time.time())}.json'))
        rp = _load(REPOSITION)
        if rp:
            ids = [int(c) for c in rp['card_ids']]
            for i, cid in enumerate(ids):  # one at a time keeps the given order exactly
                mw.col.sched.reposition_new_cards(card_ids=[cid], starting_from=rp['start'] + i, step_size=1,
                                                  randomize=False, shift_existing=False)
            log(f'repositioned {len(ids)} new cards from {rp["start"]}')
            os.rename(REPOSITION, os.path.join(HERE, f'applied_reposition_{int(time.time())}.json'))
    except Exception:
        log(traceback.format_exc())


def start():
    global _timer
    one_shots()
    check()
    if _timer is None:
        _timer = QTimer(mw)
        _timer.timeout.connect(check)
        _timer.start(5000)


gui_hooks.profile_did_open.append(start)

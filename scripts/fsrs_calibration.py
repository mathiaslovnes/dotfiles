"""Replay FSRS-6 over the review history with the preset's parameters and compare the predicted
recall with what actually happened, grouped by the card's difficulty at the time of the review.
Read-only. Usage: fsrs_calibration.py"""
import collections, datetime as dt, math, os, sqlite3, time

DB = os.path.expanduser("~/Library/Application Support/Anki2/user 1/collection.anki2")
w = [0.7057, 3.5710, 11.0191, 28.7738, 6.8523, 0.4473, 2.4652, 0.0019, 0.8964, 0.0000, 0.5156,
     1.3368, 0.1319, 0.6984, 1.7171, 0.6014, 1.8375, 0.4578, 0.1413, 0.1286, 0.3230]
decay = -w[20]
factor = 0.9 ** (1 / decay) - 1
CUT = int(dt.datetime(2024, 1, 1).timestamp() * 1000)
clamp = lambda d: min(max(d, 1.0), 10.0)
d0 = lambda g: w[4] - math.exp(w[5] * (g - 1)) + 1
recall = lambda t, s: (1 + factor * t / s) ** decay


def next_d(d, g):
    d = d + (-w[6] * (g - 3)) * (10 - d) / 9
    return clamp(w[7] * d0(4) + (1 - w[7]) * d)


def day(ms):  # Anki day, rolling over at 04:00 local time
    return (dt.datetime.fromtimestamp(ms / 1000) - dt.timedelta(hours=4)).date()


for _ in range(10):
    try:
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=10)
        con.execute("select 1 from revlog limit 1")
        break
    except sqlite3.OperationalError:
        time.sleep(1)

hist = collections.defaultdict(list)
for cid, rid, ease, typ in con.execute(
        "select cid, id, ease, type from revlog where type in (0,1,2,3) and ease between 1 and 4 order by id"):
    hist[cid].append((rid, ease))

obs = []  # (difficulty before, predicted recall, passed, passes in a row before)
for cid, h in hist.items():
    if h[0][0] < CUT:
        continue  # same rule as "ignore reviews before 2024-01-01"
    s = d = None
    prev = None
    streak = 0
    for rid, g in h:
        if s is None:
            s, d = w[g - 1], clamp(d0(g))
        else:
            t = (day(rid) - day(prev)).days
            if t == 0:
                sinc = math.exp(w[17] * (g - 3 + w[18])) * s ** (-w[19])
                if g >= 3:
                    sinc = max(sinc, 1.0)
                s *= sinc
            else:
                r = recall(t, s)
                obs.append((d, r, g > 1, streak))
                if g == 1:
                    sf = w[11] * d ** (-w[12]) * ((s + 1) ** w[13] - 1) * math.exp(w[14] * (1 - r))
                    s = min(sf, s / math.exp(w[17] * w[18]))
                else:
                    mult = w[15] if g == 2 else (w[16] if g == 4 else 1.0)
                    s *= 1 + math.exp(w[8]) * (11 - d) * s ** (-w[9]) * (math.exp(w[10] * (1 - r)) - 1) * mult
                streak = streak + 1 if g > 1 else 0
            d = next_d(d, g)
        prev = rid


def show(title, key, groups):
    print(title)
    for name in groups:
        sel = [o for o in obs if key(o) == name]
        if sel:
            pred = sum(o[1] for o in sel) / len(sel)
            act = sum(o[2] for o in sel) / len(sel)
            print(f"  {name:<14} reviews {len(sel):>7,}   predicted {pred:6.1%}   actual {act:6.1%}")


def dbin(o):
    p = (o[0] - 1) / 9
    return "<50%" if p < .5 else "50-80%" if p < .8 else "80-90%" if p < .9 else "90-97%" if p < .97 else ">=97%"


show("By difficulty at the time of the review:", dbin, ["<50%", "50-80%", "80-90%", "90-97%", ">=97%"])
hi = lambda o: (o[0] - 1) / 9 >= .97
show("Cards at >=97% difficulty, by passes in a row before the review:",
     lambda o: (">=97%, streak " + ("0-1" if o[3] <= 1 else "2-4" if o[3] <= 4 else "5+")) if hi(o) else None,
     [">=97%, streak 0-1", ">=97%, streak 2-4", ">=97%, streak 5+"])

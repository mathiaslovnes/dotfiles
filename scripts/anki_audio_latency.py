"""Time from "play" to sound starting in Anki's audio player (its hidden mpv), muted.
Usage: anki_audio_latency.py [label] [gap seconds] [runs]"""
import glob, json, os, socket, subprocess, sys, time

label = sys.argv[1] if len(sys.argv) > 1 else ""
gap = float(sys.argv[2]) if len(sys.argv) > 2 else 4
runs = int(sys.argv[3]) if len(sys.argv) > 3 else 2
args = subprocess.run("ps -o args= -p $(pgrep -f anki_audio/mpv | head -1)", shell=True,
                      capture_output=True, text=True).stdout
sock = args.split("input-ipc-server=")[1].split()[0]
M = os.path.expanduser("~/Library/Application Support/Anki2/user 1/collection.media")
f = sorted(glob.glob(M + "/yomitan_audio_*.mp3"), key=os.path.getmtime)[-1]
s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(10)
buf = b""
def send(c, rid=0): s.sendall((json.dumps({"command": c, "request_id": rid}) + "\n").encode())
def wait(pred):
    global buf
    while True:
        while b"\n" not in buf: buf += s.recv(65536)
        line, buf = buf.split(b"\n", 1)
        ev = json.loads(line)
        if pred(ev): return ev
send(["get_property", "volume"], 1); vol = wait(lambda e: e.get("request_id") == 1)["data"]
send(["set_property", "volume", 0], 2); wait(lambda e: e.get("request_id") == 2)
out = []
try:
    for _ in range(runs):
        time.sleep(gap)
        t0 = time.perf_counter(); send(["loadfile", f])
        wait(lambda e: e.get("event") == "playback-restart")
        out.append(round((time.perf_counter() - t0) * 1000))
        wait(lambda e: e.get("event") == "idle")
finally:
    send(["set_property", "volume", vol], 3); wait(lambda e: e.get("request_id") == 3)
print(label, out, "ms")

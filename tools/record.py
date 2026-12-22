"""Record WLED effects from a real strip, for the previews (step 1 of 2; step 2 is pack.py). Needs Python 3 and numpy.

The strip runs at brightness 1 of 255 meanwhile: its live view reports full colors anyway. About 10 seconds per effect.
WLED's Rainbow palette makes every hue one place in the palette; the main color is a pale red nothing else uses.
Only the first segment is used. It should cover the whole strip.
Raw frames go to <out>/<effect id>.npz. Finished ones are skipped, so a stopped run can go on. The strip's own state is saved
in <out>/before.json and put back, unless someone changed the strip meanwhile: then it stops and leaves it alone.

Usage: python record.py <WLED address> <out> <job>...
  job = effect id, or id:seconds=60 for effects where something happens rarely, or id:sx=150 for another setting
  --pretend-music as the first job: WLED's microphone is off meanwhile, so effects that react to sound follow its built-in
  pretend music instead of a quiet room."""
import base64, json, os, socket, struct, sys, time, urllib.request
import numpy as np
SECONDS, SETTLE, RAINBOW, MAIN = 8.2, 1.3, 11, [255, 110, 110, 0]
IP = sys.argv[1] if len(sys.argv) > 3 else sys.exit(__doc__)
HOST, PORT = (IP.split(":") + ["80"])[:2]
KEEP = ("fx", "sx", "ix", "pal", "c1", "c2", "c3", "o1", "o2", "o3", "col")

def api(path, body=None, tries=4):
    for n in range(tries):
        try:
            request = urllib.request.Request(f"http://{IP}{path}", json.dumps(body).encode() if body else None,
                                             {"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(request, timeout=8))
        except (OSError, ValueError):
            if n == tries - 1: raise
            time.sleep(1.5)

class Live:
    """WLED's live view over its websocket: frames of 300 x RGB."""
    def __init__(self):
        self.s = socket.create_connection((HOST, int(PORT)), 8)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET /ws HTTP/1.1\r\nHost: {IP}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.buf = b""
        while b"\r\n\r\n" not in self.buf: self.buf += self.more(4096)
        self.buf = self.buf.split(b"\r\n\r\n", 1)[1]
        self.send({"lv": True})
    def more(self, n):
        data = self.s.recv(n)
        if not data: raise OSError("live view closed")
        return data
    def send(self, body):
        p, m = json.dumps(body).encode(), os.urandom(4)
        self.s.sendall(bytes([0x81, 0x80 | len(p)]) + m + bytes(b ^ m[i % 4] for i, b in enumerate(p)))
    def need(self, n):
        while len(self.buf) < n: self.buf += self.more(65536)
    def frames(self, seconds):
        out, end = [], time.time() + seconds
        while time.time() < end:
            self.need(2); size, at = self.buf[1] & 127, 2
            if size == 126: self.need(4); size, at = struct.unpack(">H", self.buf[2:4])[0], 4
            self.need(at + size)
            op, data, self.buf = self.buf[0] & 15, self.buf[at:at + size], self.buf[at + size:]
            if op == 2 and data[:2] == b"L\x01": out.append((time.time(), data[2:]))
        return out
    def close(self):
        try: self.send({"lv": False}); self.s.close()
        except OSError: pass

if __name__ == "__main__":
    out, jobs = sys.argv[2], sys.argv[3:]
    music = "--pretend-music" in jobs and api("/json/state").get("AudioReactive", {}).get("on")  # nothing to do if it is off
    jobs = [j for j in jobs if j != "--pretend-music"]
    os.makedirs(out, exist_ok=True)
    names = api("/json/effects")
    before = api("/json/state")
    if not before["on"] or api("/json/info")["live"]: sys.exit("The strip is off or shows a live stream. Turn it on first.")
    if before["bri"] != 1: json.dump(before, open(os.path.join(out, "before.json"), "w"))
    else: before = json.load(open(os.path.join(out, "before.json")))  # a run that broke off
    ours, live, done = None, None, 0
    def still_ours(state): return state["on"] and state["bri"] == 1 and (state["seg"][0]["fx"], state["seg"][0]["pal"]) == ours
    try:
        if music: api("/json/state", {"AudioReactive": {"enabled": False}})
        for job in jobs:
            i, _, extra = job.partition(":")
            i, extra = int(i), {k: int(v) for k, v in (e.split("=") for e in extra.split(",") if e)}
            seconds = extra.pop("seconds", SECONDS)
            extra = {k: bool(v) if k[0] == "o" else v for k, v in extra.items()}  # WLED ignores 0/1 for a switch
            path = os.path.join(out, "_".join([str(i), *(f"{k}={int(v)}" for k, v in extra.items())]) + ".npz")
            if os.path.exists(path): continue
            if ours and not still_ours(api("/json/state")): print("someone changed the strip: stopped before", job); break
            for attempt in (1, 2, 3):
                try:
                    if not live: live = Live()
                    api("/json/state", {"tt": 0, "bri": 1, "udpn": {"nn": True}, "seg": {"id": 0, "fx": i, "fxdef": True, "pal": RAINBOW,
                                                                                      "col": [MAIN, [0] * 4, [0] * 4]}})
                    if extra: api("/json/state", {"tt": 0, "udpn": {"nn": True}, "seg": {"id": 0, **extra}})
                    ours = (i, RAINBOW)
                    live.frames(SETTLE)
                    got = live.frames(seconds)
                    break
                except OSError as error:
                    print(job, "retry", error); live = None; got = []; time.sleep(3)
            if len(got) < 100: print(job, "only", len(got), "frames: skipped"); continue
            if not still_ours(api("/json/state")): print("someone changed the strip: stopped at", job); break
            np.savez_compressed(path, t=np.array([g[0] for g in got]) - got[0][0],
                                rgb=np.frombuffer(b"".join(g[1] for g in got), np.uint8).reshape(len(got), -1, 3)[:, np.arange(300) * (len(got[0][1]) // 3) // 300])  # always 300 LEDs
            done += 1
            print(job, names[i], len(got), flush=True)
    finally:
        if live: live.close()
        if music:
            api("/json/state", {"AudioReactive": {"enabled": True}})
            print("microphone on again", api("/json/state")["AudioReactive"])
        if ours is None or still_ours(api("/json/state")):
            seg = before["seg"][0]
            api("/json/state", {"tt": 0, "bri": before["bri"], "udpn": {"nn": True}, "seg": {"id": 0, **{k: seg[k] for k in KEEP}}})
            now = api("/json/state")
            print("done", done, "restored", now["bri"] == before["bri"] and all(now["seg"][0][k] == seg[k] for k in KEEP))
        else: print("done", done, "not restored: the strip was changed meanwhile")

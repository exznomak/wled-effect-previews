"""Pack the raw recordings of record.py for the previews (step 2 of 2). Needs Python 3 and numpy.

Each LED becomes a code and a brightness. Code 0-252 = place in the gradient (every other one), 254 = the main
color, 255 = white. Effects with their own colors get a table of 192 colors in the file instead.
File: deflate of [frames u16, ms u16, own colors u8, pace x 10 u8], [192 x rgb if own], codes, levels / 8; the codes and levels
hold the change from the frame before. "pace" = how much faster the small picture plays (slow effects are hard to notice).
Usage: python pack.py <raw folder> <out folder, such as ../previews>"""
import glob, json, os, re, struct, sys, zlib
import numpy as np
raw, out = sys.argv[1:3]
page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "previews.htm"), encoding="utf-8").read()
effects, palettes = (json.loads(re.search(rf"const {n} = (\[.*?\]);", page, re.S)[1]) for n in ("effects", "PALETTES"))
effects = {e["id"]: e for e in effects}
pal = [p[2] for p in palettes if p[0] == 11][0]
rainbow = np.array([[pal[i >> 4][c + 1] + (pal[(i >> 4) + 1 & 15][c + 1] - pal[i >> 4][c + 1]) * (i & 15) / 16 for c in range(3)] for i in range(256)])
refs = np.vstack([rainbow[:254:2], [[255, 110, 110]], [[255, 255, 255]]])
codes = np.array([*range(0, 254, 2), 254, 255])
tops, dirs = refs.max(1), refs / refs.max(1, keepdims=True)

ADDS = {38, 63, 89, 101, 204, 205, 211, 213, 214}  # add colors up: the rainbow turns white, most palettes do not

def liveliest(rgb, ms, want=8200):
    """The part of a long recording with most light and change; a normal one stays whole."""
    n = round(want / ms * len(rgb))
    if len(rgb) < n * 1.2: return rgb, ms
    small = rgb[:, ::3].max(2).astype(int)
    worth = small.mean(1); worth[1:] += np.abs(np.diff(small, axis=0)).mean(1)
    start = int(np.convolve(worth, np.ones(n), "valid").argmax())
    return rgb[start:start + n], want

def pack(i, rgb, ms):
    q, back = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
    q, count = q.astype(float), np.bincount(back.ravel())
    top = q.max(1); d = q / np.maximum(top, 1)[:, None]
    own, table = effects[i].get("colors") == "own", b""
    if own:
        face = q.argmax(1); a, b = (np.round(d[np.arange(len(q)), (face + k) % 3] * 7) for k in (1, 2))
        code, level = (face * 64 + a * 8 + b).astype(int), top
        t = np.zeros((192, 3))
        for n in range(192): t[n, n // 64] = 1; t[n, (n // 64 + 1) % 3] = (n >> 3 & 7) / 7; t[n, (n // 64 + 2) % 3] = (n & 7) / 7
        near, table = t[code], np.round(t * 255).astype(np.uint8).tobytes()
    else:
        use = dirs[:127] if i in ADDS else dirs
        k = np.concatenate([((d[n:n + 4000, None] - use[None]) ** 2).sum(2).argmin(1) for n in range(0, len(q), 4000)])
        code, level, near = codes[k], np.minimum(255, 255 * top / tops[k]), dirs[k]
    code[top < 6] = 0
    off = float((np.abs(d - near).mean(1) * top * count).sum() / max(1, (top * count).sum()) * 100)  # color error, %
    code, level = (x[back.ravel()].reshape(rgb.shape[:2]) for x in (code, np.minimum(31, np.round(level / 8.23)).astype(int)))
    if 0 < level.max() < 22: level = np.round(level * 26 / level.max()).astype(int)  # too dim to see in a small picture
    lit = (rgb.astype(float) / 255) ** 2.8
    soft = np.stack([lit[:, n:n + 6].mean(1) for n in range(0, 300, 6)], 1) ** (1 / 2.2) * 255  # about what the picture shows
    step = max(1, round(500 / ms * len(rgb)))
    move, bright = float(np.abs(soft[step:] - soft[:-step]).max(2).mean()), float(soft.max(2).mean())
    pace = 1 if move < .15 or effects[i]["group"] == "flash" else float(np.clip(round(9 / move * 2) / 2, 1, 4))
    change = lambda x: (np.diff(x.astype(int), axis=0, prepend=0) & 255).astype(np.uint8).tobytes()
    data = zlib.compress(struct.pack("<HHBB", len(rgb), round(ms), own, round(pace * 10)) + table + change(code) + change(level), 9)
    open(os.path.join(out, f"{i}.bin"), "wb").write(data)
    return len(data), off, move, bright, pace

os.makedirs(out, exist_ok=True); total = 0
for path in sorted(glob.glob(os.path.join(raw, "*.npz")), key=lambda p: (len(p), p)):
    name = os.path.basename(path)[:-4]
    if not name.isdigit() or not os.path.getsize(path): continue
    f = np.load(path); i = int(name)
    size, off, move, bright, pace = pack(i, *liveliest(f["rgb"], float(f["t"][-1]) * 1000 * len(f["t"]) / (len(f["t"]) - 1))); total += size
    print(f"{i:4} {effects[i]['name'][:20]:20} {effects[i]['group']:9} {size / 1024:6.1f} KB  color off {off:4.1f}%  moves {move:5.1f}  light {bright:5.1f}  pace {pace}")
print("total KB", total // 1024)

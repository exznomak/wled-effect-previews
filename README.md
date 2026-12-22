# WLED effect previews

See what a [WLED](https://github.com/wled/WLED) effect looks like before you use it: moving previews of 161 effects, in the colors of your own palette. Tap one and it runs on your lights.

**[Open the demo](https://exznomak.github.io/wled-effect-previews/)** (no WLED needed)

![The list of effects with their previews](screenshot.png)

- Press and hold a preview to enlarge it at its real speed.
- Shows a straight strip, or a strip around a TV with its glow on the wall.
- Filter by how much of the palette an effect really shows.

## Use it with your WLED

1. Download [previews.htm](https://exznomak.github.io/wled-effect-previews/previews.htm) (right-click, save as). It is one file of about 60 KB.
2. Open `http://your-wled-address/edit` and upload it there. Keep the name `previews.htm`. **Do not name it `index.htm`:** that would hide WLED's own page.
3. Open `http://your-wled-address/previews.htm`.

It shows the palette that is on your lights now. Tapping an effect starts it with its default settings on all selected segments. If you pick another palette under "Colors", that is set too.

You can also just open the file on a computer and type your WLED's address.

Nothing in WLED itself is changed. To remove it, delete `previews.htm` in the same editor. The recordings (2 MB) are too big for many controllers, so the page loads them from GitHub: the device you view it on needs internet access.

## Good to know

- Recorded from WLED 16.0.1 on a strip of 300 LEDs. On a shorter or longer strip, patterns look wider or narrower.
- Previews show each effect at its default settings, not your own slider positions.
- Slow effects play faster in the list so you can notice them. Flashing effects stand still there and play slowed down when enlarged.
- Effects that react to sound follow WLED's built-in pretend music.
- Nine effects that add colors together (such as Pacifica and Aurora) are close, not exact.
- 1D effects only. No matrix (2D) effects.
- Needs a browser from 2023 or later.

## How it works

Six effects (Palette, Flow, Blends, Twinkleup, Twinklefox, Candle Multi) run WLED's own formulas in the browser. The other 155 are recordings from a real strip, read from WLED's live view while it showed the Rainbow palette. In that palette each hue stands for one place, so every LED can be stored as "place in the palette + brightness" and drawn in any other palette later. That also keeps them small, about 13 KB each.

To record your own (Python 3 with numpy; the strip is dimmed meanwhile and put back afterwards):

```
python tools/record.py 192.168.1.50 raw 9 67 110
python tools/pack.py raw previews
```

To try the page with your own recordings, serve the folder (`python -m http.server`) and open `http://localhost:8000/previews.htm?local`.

## License

[EUPL-1.2](LICENSE), like WLED, because the formulas and palettes come from it. This is a separate project, not part of WLED. It was written with the help of AI (Claude) and checked against a real strip.

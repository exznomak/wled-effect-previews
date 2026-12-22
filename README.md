# WLED effect previews

WLED has a ton of effects, and names like "Phased Noise" or "Washing Machine" don't tell you much. I got tired of tapping through them one by one to find something nice for the strip behind my TV, so this is a page that shows all of them moving, in your own colors.

**[Try the demo](https://exznomak.github.io/wled-effect-previews/)** (you don't need a WLED for that)

![Effect list with previews](screenshot.png)

Tap an effect to run it on your lights. Press and hold to see it bigger.

## Putting it on your WLED

1. Download [previews.htm](https://exznomak.github.io/wled-effect-previews/previews.htm). Right-click the link and choose "Save link as".
2. Go to `http://YOUR-WLED-IP/edit` and upload the file.
3. Open `http://YOUR-WLED-IP/previews.htm` and bookmark it.

That's it. No flashing, and nothing in WLED gets changed. If you don't like it, delete the file in that same editor.

Please don't rename it to `index.htm`, because then it opens instead of the normal WLED page.

Don't want to upload anything? Open the file on your computer and type in your WLED's IP.

## Things you might run into

**The previews are empty.** The recordings are about 2 MB, which is too much for a lot of boards, so the page loads them from GitHub. The phone or computer you're using needs internet. If it has internet, try a newer browser (anything from 2023 on should be fine).

**It doesn't look the same on my strip.** I recorded everything on 300 LEDs with the default settings of each effect. If your strip is shorter or longer, the patterns will look wider or narrower.

**My sliders got reset.** Tapping an effect starts it with its default settings, so it matches the preview. Your palette stays, unless you pick a different one under "Colors".

**An effect is slower than in the list.** I sped up the really slow ones a little, otherwise they look frozen. Hold the preview to see the real speed.

**The sound effects don't match my music.** They can't. Those were recorded with the fake music WLED has built in.

**Where are the 2D effects?** Not included. I only have a strip.

A few effects that mix colors (Pacifica, Aurora and some of the PS ones) are close but not perfect.

## How it works

I set the strip to the Rainbow palette and recorded what WLED's live view sends out. In that palette every color is one exact spot, so I can tell which part of the palette each LED was showing and swap in any other palette later. That's why the previews follow your colors.

Six effects (Palette, Flow, Blends, Twinkleup, Twinklefox and Candle Multi) aren't recordings. They run WLED's own math in the browser.

## Recording your own

You need Python 3 and numpy. Your strip goes very dim while it records and goes back to normal after.

```
python tools/record.py 192.168.1.50 raw 9 67 110
python tools/pack.py raw previews
```

The numbers are effect IDs. To see your own recordings, run `python -m http.server` in this folder and open `http://localhost:8000/previews.htm?local`.

## Found a problem?

[Open an issue](https://github.com/exznomak/wled-effect-previews/issues) and tell me your WLED version, your board and what you saw. So far it's only been recorded and tested with 16.0.1, so reports from other versions really help.

## Credits

All the effects and palettes come from [WLED](https://github.com/wled/WLED) and the people who make it. This is just a side project and isn't connected to them. I had help from AI (Claude) with the code.

License is [EUPL-1.2](LICENSE), same as WLED.

# Living ASCII Portrait

Give it a photo and it turns into glowing text characters that feel
alive. The portrait blinks, its eyes follow your cursor, it breathes
softly, the hair moves like there is a light wind, and moving or
clicking sends little ripples through the characters. It all starts
with a slow cinematic fade-in.

Your photo never leaves your computer. There is no upload, no account
and no tracking in either version.

![Demo portrait in the Python version](assets/screenshot.png)

*Screenshot: the built-in demo portrait in the Python version. Your own
photo will look sharper — the demo is just there so you can try the
controls before adding anything.*

There are two versions of the same idea. Pick whichever suits you:

| Version | What you need | Where it is |
| --- | --- | --- |
| Web (single file) | Any modern browser, nothing to install | `index.html` in this folder |
| Python | Python 3.10+, pygame and Pillow | `python/` folder |

## Web version — run it

Just open `index.html`. That is the whole app, one plain HTML file
with CSS and JavaScript inside. No install, no build step, no server,
and it works offline.

- **Windows:** double-click `index.html`, or right-click it and choose
  Open with → your browser.
- **Kali / Linux:** `xdg-open index.html`, or open it from your file
  manager.

Then choose a photo or drag and drop one onto the page. A demo
portrait is already showing, so you can play with it first.

## Python version — install and run

You need Python 3.10 or newer. Only two libraries: `pygame` and
`Pillow`. No OpenCV.

**Windows** — open PowerShell inside the `python` folder:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

With your own photo:

```powershell
python main.py C:\Users\You\Pictures\me.jpg
```

**Kali Linux:**

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

With your own photo:

```bash
python3 main.py ~/Pictures/me.jpg
```

More detail and the full controls table are in
[`python/README.md`](python/README.md).

## Set it up for your photo

The animation needs to know where the face is, and you tell it with
three clicks:

1. Turn the guides on (**Show guides** on the web, `G` in Python).
2. Click the **left eye**, then the **right eye**, then the **chin**.
3. Fine-tune with the sliders — face, eyes, hair, body and hands each
   have their own control, so you can calm one part down or make
   another move more.

A front-facing portrait with the face fairly large in the frame works
best.

## What it does

- Blinking, and eyes that follow your cursor or mouse
- Soft breathing in the body, hair moving like wind, hands swaying
- Small ripples when you move, a stronger wave when you click
- Cinematic diagonal fade-in reveal, with a replay button
- Sliders to fine-tune face, eyes, hair, body and hands for a
  specific photo (the web version also has detail, glow, contrast,
  wind, breathing and ripple sliders)
- Save the current frame as a PNG image
- Dark and light looks

## Honest limits

- The face regions are **guide-based, not AI/ML face detection**.
  Blinking, gaze, hair wind and breathing are placed from your
  eye and chin clicks, so taking ten seconds to set the guides
  makes a real difference. A side profile or a group photo will
  animate less convincingly than a front portrait.
- Hands are approximated as the lower side regions below the chin.
  The hands slider controls how much they sway.
- Very dark or very busy backgrounds produce fewer characters.
  On the web version, raising Contrast or Detail helps.
- Saved frames are screen resolution, not print resolution — the
  Python version saves at its window size, 1180×760.
- The Python window has been smoke-tested headlessly; how it feels
  with a real mouse and your system fonts is down to your machine.

## How it works

The photo is sampled into a grid. Each cell becomes a character from
a brightness ramp, tinted with the colour sampled from that spot and
given a soft glow. Every frame, cells are nudged by region: eyelids
close on a blink timer, pupil glints track the cursor, breathing and
hair wind are gentle sine waves, and pointer ripples expand outward
and fade. The reveal is a diagonal wave that lets characters fade
in across the portrait.

## Files

- `index.html` — the whole web app in one file
- `python/main.py` — the whole Python app in one file
- `python/requirements.txt` — pygame + Pillow
- `python/README.md` — Python install steps and controls
- `assets/screenshot.png` — demo portrait screenshot (Python version)

## License

MIT — see [LICENSE](LICENSE). Use it, change it, share it.

Made by Malik Ahsan Riaz.

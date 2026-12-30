# Living ASCII Portrait — Python version

Turn a photo into a glowing ASCII portrait that feels alive: it blinks,
its eyes follow your mouse, it breathes softly, hair moves like wind,
and clicks send little ripples through the characters. A cinematic
fade-in reveal plays when the portrait loads.

Your photo stays on your computer. There is no upload and no network
code in this app.

## What you need

- Python 3.10 or newer
- Two libraries: `pygame` and `Pillow` (no OpenCV needed)

## Install and run — Windows

Open PowerShell in this folder, then:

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

## Install and run — Kali Linux

```bash
cd living-ascii-portrait-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

With your own photo:

```bash
python3 main.py ~/Pictures/me.jpg
```

No photo handy? Just run it without one — a built-in demo portrait
shows so you can try every control first.

## Controls

| Action | How |
| --- | --- |
| Open a photo | `O` key or **Open photo** button |
| Eyes follow you | Move the mouse |
| Ripple | Move gently, or click the portrait for a stronger one |
| Set up face guides | `G`, then click left eye, right eye, chin |
| Fine-tune face / eyes / hair / body / hands | Drag the sliders, or press `1`–`5` then Left/Right arrows |
| Save current frame as PNG | `S` key or **Save PNG** button |
| Replay the fade-in reveal | `R` key or **Replay** button |
| Dark / light look | `T` key or **Dark/Light** button |
| Quit | `Q` or `Esc` |

Tip: for the best result use a front-facing portrait with the face
fairly large in the frame, then set the three guide points. The
sliders let you calm down or exaggerate each region for that photo.

## Honest limits

- Face regions come from the guide points you click, not from AI face
  detection. A side-profile or group photo will animate less
  convincingly than a front portrait.
- Blinking and gaze are drawn into the ASCII cells around the eye
  guides; they read best at the default window size.
- Saved PNGs are the window size (1180×760), not print resolution.

## Files

- `main.py` — the whole app, one file
- `requirements.txt` — pygame + Pillow

Made by Malik Ahsan Riaz.

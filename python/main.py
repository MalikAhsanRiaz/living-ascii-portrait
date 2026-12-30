#!/usr/bin/env python3
"""
Living ASCII Portrait (Python version)
======================================
Turn a photo into a glowing, living ASCII portrait on your own computer.
Your photo never leaves your machine: there is no upload and no network code.

Run:
    python main.py                 # procedural demo portrait
    python main.py photo.jpg       # your photo
    python main.py --smoke-test    # headless logic check (no window)

Keys:  O open photo | G guides | S save PNG | R replay reveal | T dark/light
       1-5 select slider, Left/Right adjust | Q / Esc quit
Mouse: move = eyes follow + gentle ripple | click = stronger ripple
       In guide mode, click left eye, right eye, then chin.
"""

import argparse
import math
import os
import random
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from PIL import Image, ImageDraw, ImageEnhance, ImageOps

# ---------------------------------------------------------------- constants
RAMP = " .:-=+*#%@"          # dark -> bright
COLS = 104                   # ASCII columns
WIN_W, WIN_H = 1180, 760
PANEL_W = 250
CANVAS_W = WIN_W - PANEL_W

DARK = {"bg": (5, 8, 14), "panel": (13, 18, 28), "ink": (220, 235, 255),
        "dim": (130, 150, 175), "accent": (255, 64, 64), "glow": (90, 200, 255)}
LIGHT = {"bg": (242, 240, 235), "panel": (228, 224, 214), "ink": (30, 32, 40),
         "dim": (105, 108, 118), "accent": (200, 30, 40), "glow": (30, 90, 160)}

SLIDERS = [  # name, label, min, max, default
    ("face",  "Face glow",   0.0, 2.0, 1.0),
    ("eyes",  "Eyes",        0.0, 2.0, 1.0),
    ("hair",  "Hair wind",   0.0, 2.0, 1.0),
    ("body",  "Body breath", 0.0, 2.0, 1.0),
    ("hands", "Hands sway",  0.0, 2.0, 1.0),
]


# ------------------------------------------------------------------- images
def demo_portrait(w=520, h=640):
    """Procedural portrait so the app works before you pick a photo."""
    img = Image.new("RGB", (w, h), (18, 22, 34))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(h):  # soft backdrop gradient
        d.line([(0, y), (w, y)], fill=(18 + y // 18, 22 + y // 22, 34 + y // 14))
    cx = w // 2
    # shoulders / body
    d.ellipse([cx - 190, h - 250, cx + 190, h + 160], fill=(72, 84, 118))
    d.polygon([(cx - 60, h - 210), (cx + 60, h - 210), (cx, h - 60)], fill=(210, 210, 215))
    # neck + face
    d.rectangle([cx - 34, 330, cx + 34, 430], fill=(198, 150, 118))
    d.ellipse([cx - 108, 92, cx + 108, 392], fill=(226, 178, 140))
    d.ellipse([cx - 70, 130, cx + 40, 330], fill=(240, 198, 162))
    # hair
    d.pieslice([cx - 118, 58, cx + 118, 300], 180, 360, fill=(88, 62, 48))
    d.rectangle([cx - 118, 150, cx - 92, 330], fill=(88, 62, 48))
    d.rectangle([cx + 92, 150, cx + 118, 330], fill=(88, 62, 48))
    # brows, eyes, nose, mouth, beard hint
    for s in (-1, 1):
        ex = cx + s * 46
        d.line([(ex - 26, 196), (ex + 26, 190)], fill=(30, 22, 18), width=7)
        d.ellipse([ex - 20, 208, ex + 20, 230], fill=(245, 245, 245))
        d.ellipse([ex - 8, 211, ex + 8, 227], fill=(35, 25, 20))
    d.line([(cx, 232), (cx - 7, 278), (cx + 9, 282)], fill=(190, 140, 105), width=5)
    d.arc([cx - 34, 292, cx + 34, 336], 15, 165, fill=(150, 80, 70), width=6)
    d.arc([cx - 96, 250, cx + 96, 400], 20, 160, fill=(40, 30, 26), width=16)
    # hands hint at lower corners
    for s in (-1, 1):
        hx = cx + s * 168
        d.ellipse([hx - 34, h - 120, hx + 34, h - 30], fill=(216, 166, 130))
    return img


def load_photo(path):
    img = Image.open(path)
    img = ImageOps.exif_transpose(img).convert("RGB")
    return img


def to_grid(img, cols=COLS):
    """Sample the photo into (char, brightness, rgb) cells. Pure logic."""
    w, h = img.size
    rows = max(20, int(cols * (h / w) * 0.52))  # chars are taller than wide
    small = ImageEnhance.Contrast(img.resize((cols, rows))).enhance(1.12)
    px = small.load()
    cells = []
    for y in range(rows):
        row = []
        for x in range(cols):
            r, g, b = px[x, y]
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            idx = min(len(RAMP) - 1, int(lum * len(RAMP)))
            row.append((RAMP[idx], lum, (r, g, b)))
        cells.append(row)
    return cells


# ------------------------------------------------------------------ regions
class Guides:
    """Eye/chin anchor points in normalised 0..1 image coordinates."""

    def __init__(self):
        self.left_eye = (0.41, 0.34)
        self.right_eye = (0.59, 0.34)
        self.chin = (0.50, 0.60)
        self.step = 0  # next click target while guide mode is on

    def click(self, nx, ny):
        names = ["left_eye", "right_eye", "chin"]
        setattr(self, names[self.step % 3], (nx, ny))
        self.step += 1
        return names[(self.step - 1) % 3]

    @property
    def face_cx(self):
        return (self.left_eye[0] + self.right_eye[0]) / 2

    @property
    def eye_y(self):
        return (self.left_eye[1] + self.right_eye[1]) / 2

    @property
    def face_w(self):
        return max(0.08, abs(self.right_eye[0] - self.left_eye[0]) * 2.4)


def region_weights(nx, ny, g):
    """How strongly each animated region owns a point. Pure logic."""
    def fall(d, radius):
        return max(0.0, 1.0 - d / radius) ** 1.5

    eye_d = min(math.hypot(nx - g.left_eye[0], (ny - g.left_eye[1]) * 1.4),
                math.hypot(nx - g.right_eye[0], (ny - g.right_eye[1]) * 1.4))
    face_d = math.hypot((nx - g.face_cx) / (g.face_w * 0.62),
                        (ny - (g.eye_y + g.chin[1]) / 2) / max(0.08, (g.chin[1] - g.eye_y) * 0.95))
    hair = fall(abs(nx - g.face_cx), g.face_w * 0.85) * fall(max(0.0, ny - (g.eye_y - 0.10)), 0.30) \
        if ny < g.eye_y + 0.04 else 0.0
    body = fall(max(0.0, g.chin[1] + 0.06 - ny), 0.45) if ny > g.chin[1] else 0.0
    hand_d = min(math.hypot(nx - 0.14, ny - 0.90), math.hypot(nx - 0.86, ny - 0.90))
    return {
        "eyes": fall(eye_d, 0.075),
        "face": fall(face_d, 1.45),
        "hair": hair,
        "body": body,
        "hands": fall(hand_d, 0.20),
    }


def blink_amount(t):
    """0 = eyes open, 1 = fully closed. Pure logic."""
    cycle = t % 4.3
    if cycle < 3.95:
        return 0.0
    p = (cycle - 3.95) / 0.35
    return math.sin(min(1.0, p) * math.pi)


class Ripple:
    def __init__(self, nx, ny, strength, born):
        self.nx, self.ny, self.strength, self.born = nx, ny, strength, born

    def offset(self, nx, ny, t):
        age = t - self.born
        if age < 0 or age > 1.6:
            return 0.0, 0.0
        d = math.hypot(nx - self.nx, (ny - self.ny) * 1.3)
        wave = math.sin(d * 42 - age * 14) * math.exp(-d * 5.5) * math.exp(-age * 2.2)
        return wave * self.strength, wave * self.strength * 0.6


# ---------------------------------------------------------------------- app
class App:
    def __init__(self, photo_path=None):
        import pygame
        self.pg = pygame
        pygame.init()
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Living ASCII Portrait")
        self.font = pygame.font.SysFont("consolas,dejavusansmono,monospace", 13)
        self.ui = pygame.font.SysFont("arial,dejavusans", 15)
        self.ui_small = pygame.font.SysFont("arial,dejavusans", 12)
        self.theme = DARK
        self.dark = True
        self.guides = Guides()
        self.guide_mode = False
        self.values = {name: default for name, _l, _a, _b, default in SLIDERS}
        self.selected = 0
        self.ripples = []
        self.mouse = (CANVAS_W / 2, WIN_H / 2)
        self.reveal_start = time.time()
        self.dragging = None
        self.status = "Demo portrait. Press O to open your photo."
        self.set_image(load_photo(photo_path) if photo_path else demo_portrait())
        if photo_path:
            self.status = os.path.basename(photo_path)

    def set_image(self, img):
        self.cells = to_grid(img)
        self.rows = len(self.cells)
        self.cell_w = CANVAS_W / COLS
        self.cell_h = WIN_H / self.rows
        self.reveal_start = time.time()

    # -------------------------------------------------------------- actions
    def open_photo(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk(); root.withdraw()
            path = filedialog.askopenfilename(
                title="Choose a photo (it stays on your computer)",
                filetypes=[("Images", "*.jpg *.jpeg *.png *.webp *.bmp")])
            root.destroy()
        except Exception:
            path = ""
            self.status = "File dialog unavailable. Run: python main.py photo.jpg"
        if path:
            try:
                self.set_image(load_photo(path))
                self.status = os.path.basename(path) + " - press G, click eyes + chin"
            except Exception as exc:
                self.status = f"Could not open photo: {exc}"

    def save_frame(self):
        name = time.strftime("ascii-portrait-%Y%m%d-%H%M%S.png")
        self.pg.image.save(self.screen, name)
        self.status = f"Saved {name}"

    # --------------------------------------------------------------- render
    def draw(self, t):
        pg, th = self.pg, self.theme
        self.screen.fill(th["bg"])
        reveal = min(1.0, (t - self.reveal_start) / 2.2)
        blink = blink_amount(t)
        breath = math.sin(t * 1.35)
        mx, my = self.mouse
        # pupil gaze direction, normalised
        gaze_x = max(-1.0, min(1.0, (mx / CANVAS_W - 0.5) * 2))
        gaze_y = max(-1.0, min(1.0, (my / WIN_H - 0.42) * 2))
        self.ripples = [r for r in self.ripples if t - r.born < 1.6]

        for gy, row in enumerate(self.cells):
            ny = gy / max(1, self.rows - 1)
            for gx, (ch, lum, rgb) in enumerate(row):
                if ch == " ":
                    continue
                nx = gx / (COLS - 1)
                # cinematic reveal: diagonal wave with soft edge
                edge = reveal * 1.5 - (nx * 0.55 + ny * 0.45)
                if edge <= 0:
                    continue
                alpha = min(1.0, edge * 4)
                w = region_weights(nx, ny, self.guides)
                v = self.values

                dx = dy = 0.0
                # breathing: whole portrait swells gently, body most
                dy += breath * (1.1 * v["body"] * w["body"] + 0.35)
                dx += math.sin(t * 1.35 + ny * 2.0) * 0.5 * v["body"] * w["body"]
                # hair in the wind
                dx += math.sin(t * 2.6 + ny * 14 + nx * 5) * 3.2 * v["hair"] * w["hair"]
                dy += math.cos(t * 2.1 + nx * 9) * 1.1 * v["hair"] * w["hair"]
                # hands sway
                dx += math.sin(t * 1.8 + (0 if nx < 0.5 else 2.4)) * 2.0 * v["hands"] * w["hands"]
                # ripples
                for r in self.ripples:
                    rx, ry = r.offset(nx, ny, t)
                    dx += rx * 7; dy += ry * 7

                # blinking + gaze inside the eye regions
                draw_ch = ch
                glow = 0.55 + 0.45 * lum
                if w["eyes"] > 0.25:
                    if blink > 0.55:
                        draw_ch = "-"
                        glow *= 1.0 - 0.6 * blink * v["eyes"]
                    else:
                        # pupil: darkest cells drift toward the cursor
                        px = nx + gaze_x * 0.012 * v["eyes"]
                        py = ny + gaze_y * 0.010 * v["eyes"]
                        near_pupil = min(
                            math.hypot(px - self.guides.left_eye[0], (py - self.guides.left_eye[1]) * 1.4),
                            math.hypot(px - self.guides.right_eye[0], (py - self.guides.right_eye[1]) * 1.4))
                        if near_pupil < 0.020:
                            draw_ch = "@"
                            glow = 1.25
                glow *= 0.75 + 0.45 * v["face"] * w["face"]

                if self.dark:
                    base = tuple(min(255, int(c * 0.55 + g * 0.75)) for c, g in zip(rgb, th["glow"]))
                else:
                    base = tuple(int(c * 0.72) for c in rgb)
                col = tuple(max(0, min(255, int(c * glow * alpha))) for c in base) \
                    if self.dark else tuple(
                        int(th["bg"][i] + (base[i] - th["bg"][i]) * min(1.0, glow) * alpha)
                        for i in range(3))
                surf = self.font.render(draw_ch, True, col)
                self.screen.blit(surf, (gx * self.cell_w + dx, gy * self.cell_h + dy))

        if self.guide_mode:
            self.draw_guides()
        self.draw_panel()

    def draw_guides(self):
        pg, th = self.pg, self.theme
        pts = [("L eye", self.guides.left_eye), ("R eye", self.guides.right_eye),
               ("Chin", self.guides.chin)]
        for i, (label, (nx, ny)) in enumerate(pts):
            x, y = nx * CANVAS_W, ny * WIN_H
            col = th["accent"] if i == self.guides.step % 3 else th["glow"]
            pg.draw.circle(self.screen, col, (int(x), int(y)), 9, 2)
            pg.draw.line(self.screen, col, (x - 14, y), (x + 14, y), 1)
            pg.draw.line(self.screen, col, (x, y - 14), (x, y + 14), 1)
            self.screen.blit(self.ui_small.render(label, True, col), (x + 12, y - 8))

    def slider_rect(self, i):
        return self.pg.Rect(CANVAS_W + 18, 150 + i * 58, PANEL_W - 36, 6)

    def buttons(self):
        labels = [("Open photo (O)", "open"), ("Guides (G)", "guides"),
                  ("Save PNG (S)", "save"), ("Replay (R)", "replay"),
                  ("Dark/Light (T)", "theme")]
        out = []
        for i, (label, action) in enumerate(labels):
            out.append((self.pg.Rect(CANVAS_W + 18, 452 + i * 44, PANEL_W - 36, 34),
                        label, action))
        return out

    def draw_panel(self):
        pg, th = self.pg, self.theme
        pg.draw.rect(self.screen, th["panel"], (CANVAS_W, 0, PANEL_W, WIN_H))
        title = self.ui.render("Living ASCII Portrait", True, th["ink"])
        self.screen.blit(title, (CANVAS_W + 18, 18))
        sub = self.ui_small.render("Photo stays on your computer", True, th["dim"])
        self.screen.blit(sub, (CANVAS_W + 18, 42))
        hint = "Click: L eye, R eye, chin" if self.guide_mode else "Move mouse - eyes follow"
        self.screen.blit(self.ui_small.render(hint, True, th["accent"]), (CANVAS_W + 18, 66))

        for i, (name, label, lo, hi, _d) in enumerate(SLIDERS):
            y = 150 + i * 58
            mark = "> " if i == self.selected else "  "
            txt = self.ui_small.render(f"{mark}{i+1} {label}: {self.values[name]:.2f}",
                                       True, th["ink"])
            self.screen.blit(txt, (CANVAS_W + 18, y - 22))
            rect = self.slider_rect(i)
            pg.draw.rect(self.screen, th["dim"], rect, border_radius=3)
            frac = (self.values[name] - lo) / (hi - lo)
            knob_x = int(rect.x + frac * rect.w)
            pg.draw.circle(self.screen, th["accent"], (knob_x, rect.y + 3), 8)

        for rect, label, _a in self.buttons():
            pg.draw.rect(self.screen, th["bg"], rect, border_radius=8)
            pg.draw.rect(self.screen, th["dim"], rect, 1, border_radius=8)
            self.screen.blit(self.ui_small.render(label, True, th["ink"]),
                             (rect.x + 12, rect.y + 9))
        # status, wrapped simply
        words, lines, cur = self.status.split(), [], ""
        for word in words:
            if len(cur) + len(word) > 34:
                lines.append(cur); cur = word
            else:
                cur = f"{cur} {word}".strip()
        lines.append(cur)
        for i, line in enumerate(lines[:3]):
            self.screen.blit(self.ui_small.render(line, True, th["dim"]),
                             (CANVAS_W + 18, WIN_H - 58 + i * 16))

    # ----------------------------------------------------------------- loop
    def do_action(self, action):
        if action == "open":
            self.open_photo()
        elif action == "guides":
            self.guide_mode = not self.guide_mode
            self.guides.step = 0
            self.status = "Guide mode: click left eye, right eye, chin" if self.guide_mode \
                else "Guides off"
        elif action == "save":
            self.save_frame()
        elif action == "replay":
            self.reveal_start = time.time()
        elif action == "theme":
            self.dark = not self.dark
            self.theme = DARK if self.dark else LIGHT

    def run(self):
        pg = self.pg
        clock = pg.time.Clock()
        last_ripple = 0.0
        while True:
            t = time.time()
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return
                if event.type == pg.KEYDOWN:
                    if event.key in (pg.K_q, pg.K_ESCAPE):
                        return
                    keymap = {pg.K_o: "open", pg.K_g: "guides", pg.K_s: "save",
                              pg.K_r: "replay", pg.K_t: "theme"}
                    if event.key in keymap:
                        self.do_action(keymap[event.key])
                    elif pg.K_1 <= event.key <= pg.K_5:
                        self.selected = event.key - pg.K_1
                    elif event.key in (pg.K_LEFT, pg.K_RIGHT):
                        name, _l, lo, hi, _d = SLIDERS[self.selected]
                        step = 0.08 if event.key == pg.K_RIGHT else -0.08
                        self.values[name] = max(lo, min(hi, self.values[name] + step))
                if event.type == pg.MOUSEMOTION:
                    self.mouse = event.pos
                    if event.pos[0] < CANVAS_W and t - last_ripple > 0.22:
                        last_ripple = t
                        self.ripples.append(Ripple(event.pos[0] / CANVAS_W,
                                                    event.pos[1] / WIN_H, 0.35, t))
                    if self.dragging is not None:
                        name, _l, lo, hi, _d = SLIDERS[self.dragging]
                        rect = self.slider_rect(self.dragging)
                        frac = max(0.0, min(1.0, (event.pos[0] - rect.x) / rect.w))
                        self.values[name] = lo + frac * (hi - lo)
                if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                    x, y = event.pos
                    if x < CANVAS_W:
                        if self.guide_mode:
                            hit = self.guides.click(x / CANVAS_W, y / WIN_H)
                            self.status = f"Set {hit.replace('_', ' ')}"
                            if self.guides.step % 3 == 0:
                                self.guide_mode = False
                                self.status = "Guides set. Portrait tuned to your photo."
                        else:
                            self.ripples.append(Ripple(x / CANVAS_W, y / WIN_H, 1.0, t))
                    else:
                        for i in range(len(SLIDERS)):
                            if self.slider_rect(i).inflate(0, 18).collidepoint(x, y):
                                self.dragging = self.selected = i
                        for rect, _label, action in self.buttons():
                            if rect.collidepoint(x, y):
                                self.do_action(action)
                if event.type == pg.MOUSEBUTTONUP:
                    self.dragging = None
            self.draw(t)
            pg.display.flip()
            clock.tick(60)


# -------------------------------------------------------------------- smoke
def smoke_test():
    """Headless check of the logic + a few rendered frames (SDL dummy)."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    cells = to_grid(demo_portrait())
    assert len(cells) > 20 and len(cells[0]) == COLS, "grid shape"
    assert all(len(ch) == 1 for row in cells for ch, _l, _c in row)
    g = Guides()
    assert g.click(0.40, 0.33) == "left_eye"
    assert g.click(0.60, 0.33) == "right_eye"
    assert g.click(0.50, 0.61) == "chin"
    w = region_weights(0.40, 0.33, g)
    assert w["eyes"] > 0.8 and w["face"] > 0.35, w
    assert region_weights(0.50, 0.47, g)["face"] > 0.8
    assert region_weights(0.50, 0.10, g)["hair"] > 0
    assert region_weights(0.50, 0.92, g)["body"] > 0
    assert 0.0 <= blink_amount(4.12) <= 1.0 and blink_amount(1.0) == 0.0
    r = Ripple(0.5, 0.5, 1.0, 100.0)
    assert r.offset(0.5, 0.5, 100.2) != (0.0, 0.0)
    assert r.offset(0.5, 0.5, 103.0) == (0.0, 0.0)
    app = App()
    for i in range(12):  # render frames incl. reveal, blink, ripple, light theme
        app.ripples.append(Ripple(0.5, 0.4, 1.0, time.time()))
        if i == 6:
            app.do_action("theme"); app.do_action("guides")
        app.draw(time.time() + i * 0.4)
    print(f"SMOKE OK grid={len(cells)}x{COLS} frames=12 regions/blink/ripple/guides ok")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Living ASCII Portrait")
    parser.add_argument("photo", nargs="?", help="photo to convert (optional)")
    parser.add_argument("--smoke-test", action="store_true",
                        help="headless logic check, no window")
    args = parser.parse_args(argv)
    if args.smoke_test:
        return smoke_test()
    if args.photo and not os.path.isfile(args.photo):
        print(f"Photo not found: {args.photo}")
        return 2
    App(args.photo).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())

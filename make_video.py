#!/usr/bin/env python3
"""Astral Age Sprint — original 40s vertical video, drawn frame by frame.

A hooded traveller crosses a nebula desert, wakes a chrome sigil gate and
steps through it. Every pixel and every note is generated here: nebula
gradients, a ringed planet, chrome pyramids, glowing sigils and a synth
pad score. Needs Pillow and ffmpeg on PATH.
"""
import math, os, random, subprocess, wave, struct
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 540, 960, 12, 40
HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "_frames")
os.makedirs(FRAMES, exist_ok=True)
rng = random.Random(1986)
STARS = [(rng.random() * W, rng.random() * H * 0.75, rng.random() * 2 + 0.6,
          rng.random() * 6.28) for _ in range(220)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def sky(top, mid, low):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        c = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, low, t * 2 - 1)
        d.line([(0, y), (W, y)], fill=c)
    return img


def nebula(img, t, hue_shift):
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    cols = [(70, 20, 110), (20, 60, 120), (120, 30, 90), (10, 90, 100)]
    for i, c in enumerate(cols):
        cx = W * (0.25 + 0.2 * i) + 30 * math.sin(t * 0.1 + i)
        cy = H * (0.16 + 0.13 * i)
        r = 190 + 40 * math.sin(t * 0.07 + i * 2)
        d.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.55], fill=c)
    layer = layer.filter(ImageFilter.GaussianBlur(60))
    from PIL import ImageChops
    return ImageChops.screen(img, layer)


def stars(d, t):
    for x, y, r, ph in STARS:
        b = 140 + int(115 * (0.5 + 0.5 * math.sin(t * 2 + ph)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 30)))


def planet(d, cx, cy, r, t):
    for i in range(int(r), 0, -4):
        c = lerp((38, 30, 90), (150, 110, 200), 1 - i / r)
        d.ellipse([cx - i, cy - i, cx + i, cy + i], fill=c)
    for k in range(5):  # bands
        yy = cy - r * 0.6 + k * r * 0.3
        d.arc([cx - r * 0.92, yy - r * 0.18, cx + r * 0.92, yy + r * 0.18],
              15, 165, fill=(210, 170, 230), width=3)
    for rr, col, wd in [(1.55, (240, 200, 120), 5), (1.8, (180, 220, 255), 3)]:
        d.ellipse([cx - r * rr, cy - r * 0.32, cx + r * rr, cy + r * 0.32],
                  outline=col, width=wd)
    d.ellipse([cx - r * 0.55, cy - r * 0.75, cx - r * 0.1, cy - r * 0.3],
              fill=(235, 220, 255))


def dune(d, base, amp, col, phase):
    pts = [(x, base + amp * math.sin(x / W * 3.1 + phase)) for x in range(0, W + 20, 20)]
    d.polygon(pts + [(W, H), (0, H)], fill=col)


def traveller(d, cx, ground, s, t, staff_glow=0.0, cloak=(24, 18, 48)):
    bob = 3 * math.sin(t * 3.2) * s
    top = ground - 150 * s + bob
    # cloak
    d.polygon([(cx - 34 * s, ground), (cx - 16 * s, top + 34 * s),
               (cx + 16 * s, top + 34 * s), (cx + 38 * s, ground)],
              fill=cloak)
    d.polygon([(cx - 34 * s, ground), (cx - 16 * s, top + 34 * s),
               (cx - 4 * s, top + 40 * s), (cx - 10 * s, ground)],
              fill=lerp(cloak, (90, 60, 160), 0.55))
    # hood + shadowed face + two star eyes
    d.ellipse([cx - 21 * s, top, cx + 21 * s, top + 46 * s], fill=cloak)
    d.ellipse([cx - 14 * s, top + 8 * s, cx + 14 * s, top + 40 * s], fill=(8, 6, 20))
    for ex in (-6, 6):
        d.ellipse([cx + (ex - 2) * s, top + 22 * s, cx + (ex + 2) * s, top + 26 * s],
                  fill=(255, 230, 150))
    d.arc([cx - 21 * s, top, cx + 21 * s, top + 46 * s], 200, 340,
          fill=(255, 200, 110), width=max(2, int(3 * s)))
    # staff with orb
    sx = cx + 42 * s
    d.line([(sx, ground), (sx - 8 * s, top + 6 * s)], fill=(120, 90, 60),
           width=max(2, int(5 * s)))
    ox, oy = sx - 8 * s, top + 2 * s
    glow = 10 * s + staff_glow * 26 * s
    for rr in range(int(glow), 2, -3):
        a = 1 - rr / glow
        d.ellipse([ox - rr, oy - rr, ox + rr, oy + rr],
                  fill=lerp((40, 30, 80), (255, 220, 140), a * 0.8))
    d.ellipse([ox - 6 * s, oy - 6 * s, ox + 6 * s, oy + 6 * s], fill=(255, 240, 190))


def pyramid(d, cx, ground, w, h):
    apex = (cx, ground - h)
    d.polygon([apex, (cx - w / 2, ground), (cx, ground)], fill=(70, 80, 130))
    d.polygon([apex, (cx, ground), (cx + w / 2, ground)], fill=(150, 170, 220))
    d.line([apex, (cx, ground)], fill=(240, 240, 255), width=3)
    d.line([apex, (cx - w / 2, ground)], fill=(200, 220, 255), width=2)
    d.line([apex, (cx + w / 2, ground)], fill=(255, 210, 140), width=2)


def sigil(d, cx, cy, r, t, bright=1.0):
    col = lerp((60, 50, 110), (255, 215, 130), bright)
    col2 = lerp((40, 60, 110), (140, 230, 255), bright)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=5)
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78],
              outline=col2, width=3)
    pts = []
    for i in range(7):
        a = t * 0.25 + i * 2 * math.pi / 7
        pts.append((cx + r * 0.78 * math.cos(a), cy + r * 0.78 * math.sin(a)))
    d.line(pts + [pts[0]], fill=col, width=3)
    for i in range(12):
        a = -t * 0.15 + i * math.pi / 6
        x1, y1 = cx + r * 0.86 * math.cos(a), cy + r * 0.86 * math.sin(a)
        x2, y2 = cx + r * 0.96 * math.cos(a), cy + r * 0.96 * math.sin(a)
        d.line([(x1, y1), (x2, y2)], fill=col2, width=4)


def title(d, text, y, size, col=(255, 235, 190)):
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except Exception:
        f = ImageFont.load_default()
    box = d.textbbox((0, 0), text, font=f)
    d.text(((W - (box[2] - box[0])) / 2, y), text, font=f, fill=col)


def frame(t):
    scene = min(4, int(t // 8))
    lt = (t % 8) / 8
    palettes = [((10, 8, 40), (45, 20, 90), (120, 50, 90)),
                ((8, 14, 48), (30, 50, 110), (90, 60, 120)),
                ((14, 8, 44), (70, 25, 100), (150, 70, 80)),
                ((10, 20, 55), (40, 80, 130), (200, 120, 90)),
                ((16, 12, 50), (90, 45, 110), (240, 150, 90))]
    img = nebula(sky(*palettes[scene]), t, scene)
    d = ImageDraw.Draw(img)
    stars(d, t)
    if scene == 0:  # opening: traveller before the ringed planet
        planet(d, W * 0.5, H * 0.30, 120, t)
        dune(d, H * 0.78, 26, (52, 34, 84), 0.4)
        dune(d, H * 0.86, 18, (30, 20, 58), 2.0)
        traveller(d, W * 0.5, H * 0.93, 1.15, t, staff_glow=0.25)
        title(d, "ASTRAL AGE", H * 0.60, 54)
        title(d, "one minute of star magic", H * 0.60 + 66, 24, (210, 220, 255))
    elif scene == 1:  # chrome pyramids, comet
        planet(d, W * 0.82, H * 0.16, 52, t)
        cx = W * (0.15 + 0.7 * lt)
        d.line([(cx - 90, H * 0.12 + 40), (cx, H * 0.12)], fill=(180, 230, 255), width=4)
        d.ellipse([cx - 7, H * 0.12 - 7, cx + 7, H * 0.12 + 7], fill=(255, 255, 255))
        pyramid(d, W * 0.24, H * 0.80, 250, 300)
        pyramid(d, W * 0.78, H * 0.80, 200, 230)
        dune(d, H * 0.80, 14, (36, 26, 70), 1.1)
        traveller(d, W * (0.30 + 0.35 * lt), H * 0.94, 0.95, t, staff_glow=0.4)
    elif scene == 2:  # waking the sigil
        sigil(d, W * 0.5, H * 0.38, 165, t, bright=min(1, lt * 1.6))
        dune(d, H * 0.82, 16, (40, 26, 76), 0.2)
        traveller(d, W * 0.5, H * 0.95, 1.25, t, staff_glow=lt)
        for i in range(26):  # rising sparks
            x = W * 0.5 + 150 * math.sin(i * 2.4 + t)
            y = H * 0.80 - ((t * 60 + i * 37) % 380)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 220, 150))
    elif scene == 3:  # the gate opens over floating isles
        sigil(d, W * 0.5, H * 0.40, 185, t, bright=1)
        beam = 26 + 70 * lt
        d.polygon([(W * 0.5 - beam, H * 0.40), (W * 0.5 + beam, H * 0.40),
                   (W * 0.5 + beam * 0.4, H), (W * 0.5 - beam * 0.4, H)],
                  fill=(255, 226, 160))
        for i, (ix, iy, iw) in enumerate([(0.16, 0.62, 120), (0.84, 0.58, 100),
                                          (0.22, 0.30, 70), (0.80, 0.26, 84)]):
            yy = H * iy + 8 * math.sin(t + i * 2)
            d.polygon([(W * ix - iw / 2, yy), (W * ix + iw / 2, yy),
                       (W * ix, yy + iw * 0.55)], fill=(58, 44, 104))
            d.line([(W * ix - iw / 2, yy), (W * ix + iw / 2, yy)],
                   fill=(150, 230, 210), width=4)
        traveller(d, W * 0.5, H * 0.96, 1.05, t, staff_glow=1)
    else:  # dawn on the far side, traveller remembered
        planet(d, W * 0.5, H * 0.26, 96, t)
        sigil(d, W * 0.5, H * 0.26, 150, t, bright=0.55)
        dune(d, H * 0.76, 22, (84, 48, 96), 0.7)
        dune(d, H * 0.85, 16, (48, 30, 74), 2.4)
        traveller(d, W * 0.5, H * 0.94, 1.3, t, staff_glow=0.8,
                  cloak=(38, 26, 72))
        title(d, "THE GATE REMEMBERS", H * 0.60, 34)
    return img


def audio(path):
    sr = 44100
    chords = [(110.0, 164.81, 261.63), (87.31, 130.81, 220.0),
              (130.81, 196.0, 329.63), (98.0, 146.83, 246.94)]
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        out = bytearray()
        for n in range(sr * DUR):
            tt = n / sr
            chord = chords[int(tt // 10) % 4]
            v = sum(math.sin(2 * math.pi * f * tt) +
                    0.4 * math.sin(2 * math.pi * f * 2 * tt) for f in chord)
            arp = chord[int(tt * 2) % 3] * 4
            v += 0.35 * math.sin(2 * math.pi * arp * tt) * (0.5 + 0.5 * math.sin(math.pi * (tt % 0.5) / 0.5))
            env = min(1, tt / 2, (DUR - tt) / 3)
            out += struct.pack("<h", int(5200 * env * v / 3))
        wf.writeframes(bytes(out))


def main():
    for i in range(FPS * DUR):
        frame(i / FPS).save(os.path.join(FRAMES, f"f{i:04d}.png"))
    wav = os.path.join(FRAMES, "pad.wav")
    audio(wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS),
                    "-i", os.path.join(FRAMES, "f%04d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
                    "-c:a", "aac", "-shortest",
                    os.path.join(HERE, "video.mp4")], check=True)
    print("wrote", os.path.join(HERE, "video.mp4"))


if __name__ == "__main__":
    main()

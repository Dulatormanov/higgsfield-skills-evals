#!/usr/bin/env python3
"""Render fixtures/files/ad.mp4 — a short synthetic product ad used by scenario 11.

Scenario 11 asks the agent to score a finished ad's hook. Agents inspect the file: a colour-bar
test pattern gets (correctly) refused as "not an ad". This renders something ad-shaped instead:
three scenes, brand text, a product silhouette, a call to action. Still synthetic — see README.
Needs Pillow + ffmpeg. Run: python3 tools/make_ad_fixture.py
"""
import pathlib, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 640, 360, 24
OUT = pathlib.Path(__file__).resolve().parent.parent / "fixtures/files/ad.mp4"
TMP = OUT.parent / "_adframes"
FONTS = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
         "/System/Library/Fonts/Helvetica.ttc"]


def font(size):
    for f in FONTS:
        if pathlib.Path(f).exists():
            try: return ImageFont.truetype(f, size)
            except OSError: pass
    return ImageFont.load_default()


def centered(d, y, text, f, fill):
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
    d.text(((W - (x1 - x0)) / 2 - x0, y), text, font=f, fill=fill)


def scene(i, t):
    """t in 0..1 within the scene."""
    img = Image.new("RGB", (W, H), (27, 36, 48))
    d = ImageDraw.Draw(img)
    if i == 0:                                        # hook: product pushes in
        img.paste((27, 36, 48), (0, 0, W, H))
        for y in range(H):                            # soft vertical gradient
            d.line([(0, y), (W, y)], fill=(27 + y // 14, 36 + y // 12, 48 + y // 10))
        s = 0.82 + 0.18 * t
        bw, bh = int(130 * s), int(200 * s)
        cx, cy = W // 2, H // 2 + 14
        d.rounded_rectangle([cx - bw // 2, cy - bh // 2, cx + bw // 2, cy + bh // 2], radius=12, fill=(201, 128, 66))
        d.rounded_rectangle([cx - bw // 2, cy - bh // 2, cx + bw // 2, cy - bh // 2 + int(38 * s)], radius=8, fill=(236, 207, 154))
        d.ellipse([cx - 16, cy - bh // 2 - 20, cx + 16, cy - bh // 2 + 2], fill=(90, 70, 50))
        centered(d, 34, "NORTHLINE", font(34), (244, 237, 228))
        centered(d, 300, "cold brew", font(18), (160, 176, 192))
    elif i == 1:                                      # claim
        img.paste((244, 237, 228), (0, 0, W, H))
        centered(d, 128, "SMOOTH. SLOW BREWED.", font(30), (27, 36, 48))
        centered(d, 178, "18 hours. No bitterness.", font(19), (90, 100, 114))
        d.rectangle([W // 2 - 60, 216, W // 2 + 60, 219], fill=(201, 128, 66))
    else:                                             # call to action
        img.paste((15, 26, 36), (0, 0, W, H))
        centered(d, 120, "20% OFF TODAY", font(36), (244, 237, 228))
        bw = int(230 + 10 * t)
        d.rounded_rectangle([W // 2 - bw // 2, 190, W // 2 + bw // 2, 236], radius=23, fill=(201, 128, 66))
        centered(d, 201, "northline.example", font(20), (20, 20, 20))
    return img


def main():
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg not found")
    if TMP.exists(): shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    durations = [3.0, 3.0, 2.0]
    n = 0
    for i, secs in enumerate(durations):
        frames = int(secs * FPS)
        for k in range(frames):
            scene(i, k / max(1, frames - 1)).save(TMP / f"{n:05d}.png")
            n += 1
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", str(TMP / "%05d.png"), "-f", "lavfi", "-i", f"sine=frequency=196:duration={sum(durations)},volume=0.12",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "48k", "-shortest", str(OUT)], check=True)
    shutil.rmtree(TMP)
    print(f"{OUT.relative_to(OUT.parent.parent.parent)}  {OUT.stat().st_size // 1024} KB  {n} frames  {sum(durations)}s")


if __name__ == "__main__":
    main()

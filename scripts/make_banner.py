"""
Make the banner image at the top of README.md and JUDGES.md.

    python scripts/make_banner.py

Writes docs/images/banner.png (1600 x 420 pixels) in the same colours as the
demo video: dark navy background, white title, cyan subtitle, amber accent line.
Only needs Pillow. It tries a few clean fonts and falls back to Pillow's own font.
"""

import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "images", "banner.png")

WIDTH, HEIGHT = 1600, 420
NAVY = (11, 19, 43)        # #0B132B, the video background
NAVY_LIGHT = (28, 45, 88)  # a lighter navy for the gradient
WHITE = (255, 255, 255)
CYAN = (56, 189, 248)      # #38BDF8
AMBER = (245, 158, 11)     # #F59E0B
GREY = (176, 190, 214)
MARGIN = 110               # keep all text well away from the edges

# (font file, index inside a .ttc collection) for bold and regular, best first
BOLD_FONTS = [("Inter-Bold.ttf", 0), ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
              ("/System/Library/Fonts/Helvetica.ttc", 1), ("Arial Bold.ttf", 0), ("DejaVuSans-Bold.ttf", 0)]
REGULAR_FONTS = [("Inter-Regular.ttf", 0), ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
                 ("/System/Library/Fonts/Helvetica.ttc", 0), ("Arial.ttf", 0), ("DejaVuSans.ttf", 0)]


def load_font(candidates, size):
    """Return the first font that loads; Pillow's built-in font if none does."""
    for path, index in candidates:
        try:
            return ImageFont.truetype(path, size, index=index)
        except OSError:
            continue
    return ImageFont.load_default(size)


def gradient_background():
    """Navy background, a little lighter towards the top right (subtle gradient)."""
    image = Image.new("RGB", (WIDTH, HEIGHT), NAVY)
    pixels = image.load()
    for x in range(WIDTH):
        for y in range(HEIGHT):
            t = 0.55 * (x / WIDTH) + 0.45 * (1 - y / HEIGHT)  # 0 at bottom left, 1 at top right
            t = t ** 2  # keep most of the banner dark
            pixels[x, y] = tuple(round(NAVY[i] + (NAVY_LIGHT[i] - NAVY[i]) * t) for i in range(3))
    return image


def draw_radar_rings(draw):
    """Faint concentric rings on the right: a hint of radar, behind no text."""
    cx, cy = WIDTH - 230, HEIGHT // 2
    for radius in range(40, 330, 55):
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=(40, 62, 110), width=2)
    draw.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=CYAN)


def main():
    image = gradient_background()
    draw = ImageDraw.Draw(image)
    draw_radar_rings(draw)

    title_font = load_font(BOLD_FONTS, 96)
    subtitle_font = load_font(REGULAR_FONTS, 40)
    steps_font = load_font(BOLD_FONTS, 28)

    title = "OilCast Al Dhafra"
    subtitle = "Satellite oil-spill early warning for Al Dhafra's coast"
    steps = "Detect  ·  Forecast  ·  Assess risk  ·  Alert"

    # Stack the lines top to bottom, measuring each one so nothing overlaps.
    y = 80
    draw.text((MARGIN, y), title, font=title_font, fill=WHITE)
    y = draw.textbbox((MARGIN, y), title, font=title_font)[3] + 22

    draw.rectangle([MARGIN, y, MARGIN + 180, y + 6], fill=AMBER)  # thin amber accent line
    y += 6 + 22

    draw.text((MARGIN, y), subtitle, font=subtitle_font, fill=CYAN)
    y = draw.textbbox((MARGIN, y), subtitle, font=subtitle_font)[3] + 24

    draw.text((MARGIN, y), steps, font=steps_font, fill=GREY)
    bottom = draw.textbbox((MARGIN, y), steps, font=steps_font)[3]

    # Safety checks: text must stay inside the margins.
    right = max(draw.textbbox((MARGIN, 0), line, font=f)[2]
                for line, f in [(title, title_font), (subtitle, subtitle_font), (steps, steps_font)])
    assert bottom <= HEIGHT - 60, f"text too low ({bottom} px)"
    assert right <= WIDTH - MARGIN, f"text too wide ({right} px)"

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    image.save(OUT, optimize=True)
    print(f"saved {os.path.relpath(OUT, ROOT)} ({WIDTH}x{HEIGHT}), text bottom {bottom} px, right {right} px")


if __name__ == "__main__":
    main()

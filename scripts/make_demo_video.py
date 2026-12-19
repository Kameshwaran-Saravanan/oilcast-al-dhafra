#!/usr/bin/env python3
"""Render the OilCast Al Dhafra demo video (silent, 1080p, 30 fps, H.264/yuv420p).

Each scene is drawn once as a 1920x1080 PNG with Pillow, then ffmpeg joins the
scenes with 0.5 s cross-fades. Uses only the real images already in the repo.

    python scripts/make_demo_video.py            # writes docs/oilcast-demo.mp4
    python scripts/make_demo_video.py --frames   # also keeps the scene PNGs

Needs: Pillow, ffmpeg on PATH.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "oilcast-demo.mp4"

W, H = 1920, 1080
FPS = 30
FADE = 0.5

BG = (11, 19, 43)          # #0B132B
PANEL = (20, 32, 66)
PANEL_EDGE = (44, 62, 110)
WHITE = (255, 255, 255)
MUTED = (170, 184, 214)
CYAN = (56, 189, 248)      # #38BDF8
AMBER = (245, 158, 11)     # #F59E0B
EMERALD = (16, 185, 129)   # #10B981
RED = (239, 68, 68)

IMG_BACKTEST = ROOT / "docs/images/drift_map.png"
IMG_ALERT = ROOT / "docs/images/alert-telegram.png"
IMG_DRILL = ROOT / "evidence/drills/al-dhafra-drill/drift_map.png"
LIVE_DIR = ROOT / "evidence/live/2026-12-16"

FOOTER = "OilCast Al Dhafra  ·  Team Infra Nova  ·  Tatweer Hackathon Ed. 2, Track 1: Environment"


# ---------------------------------------------------------------- fonts
def _font_path(names):
    dirs = [
        Path("/usr/share/fonts/opentype/inter"),
        Path("/usr/share/fonts/truetype/inter"),
        Path("/Library/Fonts"),
        Path.home() / "Library/Fonts",
        Path("/System/Library/Fonts/Supplemental"),
        Path("/System/Library/Fonts"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("C:/Windows/Fonts"),
    ]
    for d in dirs:
        for n in names:
            p = d / n
            if p.exists():
                return str(p)
    return None


SANS = {
    "regular": ["Inter-Regular.otf", "Inter-Regular.ttf", "Helvetica.ttc", "Arial.ttf", "DejaVuSans.ttf"],
    "medium": ["Inter-Medium.otf", "Inter-Medium.ttf", "Helvetica.ttc", "Arial.ttf", "DejaVuSans.ttf"],
    "semibold": ["Inter-SemiBold.otf", "Inter-SemiBold.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"],
    "bold": ["Inter-Bold.otf", "Inter-Bold.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"],
}
MONO = ["DejaVuSansMono.ttf", "Menlo.ttc", "Courier New.ttf", "consola.ttf"]
_cache = {}


def font(weight, size):
    key = (weight, size)
    if key not in _cache:
        names = MONO if weight == "mono" else SANS[weight]
        path = _font_path(names)
        _cache[key] = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    return _cache[key]


# ---------------------------------------------------------------- drawing helpers
def text_w(d, s, f):
    return d.textlength(s, font=f)


def wrap(d, s, f, max_w):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(d, t, f) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def para(d, x, y, s, f, max_w, fill=WHITE, gap=1.32):
    lh = int(f.size * gap)
    for line in wrap(d, s, f, max_w):
        d.text((x, y), line, font=f, fill=fill)
        y += lh
    return y


def bullets(d, x, y, items, f, max_w, fill=WHITE, dot=CYAN, gap_after=18):
    lh = int(f.size * 1.32)
    for it in items:
        d.ellipse((x, y + f.size * 0.42, x + 12, y + f.size * 0.42 + 12), fill=dot)
        for i, line in enumerate(wrap(d, it, f, max_w - 34)):
            d.text((x + 34, y), line, font=f, fill=fill)
            y += lh
        y += gap_after
    return y


def badge(d, x, y, label, color, f=None, pad=(18, 9), text_fill=None):
    f = f or font("semibold", 26)
    tw = text_w(d, label, f)
    h = f.size + pad[1] * 2
    d.rounded_rectangle((x, y, x + tw + pad[0] * 2, y + h), radius=h // 2, fill=color)
    d.text((x + pad[0], y + pad[1] - 2), label, font=f, fill=text_fill or BG)
    return x + tw + pad[0] * 2, y + h


def panel(d, box, fill=PANEL, edge=PANEL_EDGE, r=22):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=edge, width=2)


def code_box(d, x, y, s, max_w):
    f = font("mono", 30)
    h = 70
    w = min(max_w, int(text_w(d, s, f)) + 56)
    d.rounded_rectangle((x, y, x + w, y + h), radius=14, fill=(6, 11, 28), outline=CYAN, width=2)
    d.text((x + 28, y + 17), s, font=f, fill=CYAN)
    return y + h


def base(n, title, kicker=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # subtle top glow band
    glow = Image.new("RGB", (W, 260), BG)
    gd = ImageDraw.Draw(glow)
    for i in range(260):
        a = 1 - i / 260
        c = tuple(int(BG[k] + (PANEL[k] - BG[k]) * a * 0.9) for k in range(3))
        gd.line((0, i, W, i), fill=c)
    img.paste(glow, (0, 0))
    d = ImageDraw.Draw(img)
    # header
    if kicker:
        d.text((100, 58), kicker.upper(), font=font("semibold", 24), fill=CYAN)
    d.text((100, 92), title, font=font("bold", 60), fill=WHITE)
    d.rectangle((100, 176, 220, 181), fill=CYAN)
    # scene counter
    f = font("medium", 24)
    s = f"{n} / 8"
    d.text((W - 100 - text_w(d, s, f), 66), s, font=f, fill=MUTED)
    # footer + progress
    d.line((100, H - 78, W - 100, H - 78), fill=PANEL_EDGE, width=1)
    d.text((100, H - 58), FOOTER, font=font("regular", 22), fill=MUTED)
    for i in range(8):
        cx = W - 100 - (7 - i) * 30
        r = 6
        d.ellipse((cx - r, H - 46 - r, cx + r, H - 46 + r), fill=CYAN if i < n else PANEL_EDGE)
    return img, d


def place_image(canvas, path, box, caption=None, banner=None, crop=None):
    """Fit an image inside box (x0,y0,x1,y1) with rounded frame, shadow and caption."""
    x0, y0, x1, y1 = box
    cap_h = 52 if caption else 0
    max_w, max_h = x1 - x0 - 28, y1 - y0 - 28 - cap_h
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    s = min(max_w / im.width, max_h / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    fw, fh = im.width + 28, im.height + 28 + cap_h
    fx = x0 + (x1 - x0 - fw) // 2
    fy = y0 + (y1 - y0 - fh) // 2
    # shadow
    sh = Image.new("L", (fw + 60, fh + 60), 0)
    ImageDraw.Draw(sh).rounded_rectangle((30, 30, fw + 30, fh + 30), radius=26, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    canvas.paste(Image.new("RGB", sh.size, (3, 6, 16)), (fx - 30, fy - 18), sh)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((fx, fy, fx + fw, fy + fh), radius=26, fill=PANEL, outline=PANEL_EDGE, width=2)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=14, fill=255)
    canvas.paste(im, (fx + 14, fy + 14), mask)
    if caption:
        f = font("medium", 24)
        lines = wrap(d, caption, f, fw - 40)
        cy = fy + 14 + im.height + 12
        d.text((fx + (fw - text_w(d, lines[0], f)) // 2, cy), lines[0], font=f, fill=MUTED)
    if banner:
        label, color = banner
        bf = font("bold", 26)
        bw = text_w(d, label, bf) + 40
        bx = fx + (fw - bw) // 2
        d.rounded_rectangle((bx, fy - 24, bx + bw, fy + 24), radius=24, fill=color)
        d.text((bx + 20, fy - 17), label, font=bf, fill=BG)
    return (fx, fy, fx + fw, fy + fh)


def bar_chart(d, x, y, w, rows):
    """rows: (label, value_pct, color, bold)"""
    lf, vf = font("medium", 28), font("bold", 34)
    track_w = w - 260
    for label, v, col, strong in rows:
        d.text((x, y), label, font=font("semibold" if strong else "medium", 28), fill=WHITE if strong else MUTED)
        ty = y + 44
        d.rounded_rectangle((x, ty, x + track_w, ty + 30), radius=15, fill=(30, 44, 82))
        fill_w = max(30, int(track_w * v / 40))  # scale: 40% = full track
        d.rounded_rectangle((x, ty, x + fill_w, ty + 30), radius=15, fill=col)
        d.text((x + track_w + 24, ty - 6), f"{v}%", font=vf, fill=col)
        y += 104
    return y


# ---------------------------------------------------------------- scenes
def scene1():
    img, d = base(1, "OilCast Al Dhafra", "Early warning for coastal desalination plants and marine reserves")
    x, mw = 100, 1720
    y = 240
    y = para(d, x, y, "Radar spots possible oil at sea. A forecast shows where it goes. Each site team gets an "
                      "English and Arabic alert saying whether, and when, oil may reach them.",
             font("regular", 38), 1500, fill=WHITE)
    y += 70
    cards = [
        ("Over 80%", "of UAE drinking water is desalinated seawater, from coastal plants such as Mirfa and Shuweihat in Al Dhafra.", CYAN),
        ("Offshore", "lie the Marawah Marine Biosphere Reserve and Sir Bani Yas Island: sensitive habitats on the same coast.", EMERALD),
        ("The gap", "Sites usually learn about oil only when it arrives at the intake or the shore.", AMBER),
    ]
    cw, gap = (mw - 2 * 40) // 3, 40
    for i, (head, body, col) in enumerate(cards):
        cx = x + i * (cw + gap)
        panel(d, (cx, y, cx + cw, y + 430))
        d.rectangle((cx + 30, y + 34, cx + 90, y + 40), fill=col)
        d.text((cx + 30, y + 66), head, font=font("bold", 58), fill=col)
        para(d, cx + 30, y + 160, body, font("regular", 32), cw - 60, fill=WHITE)
    return img


def scene2():
    img, d = base(2, "How it works: four steps", "The pipeline")
    steps = [
        ("1", "Spot", "Dark slicks in Sentinel-1 radar, checked against ERA5 wind and a calm-sea test.", CYAN),
        ("2", "Forecast", "96 h oil drift with OpenDrift, driven by wind and Open-Meteo ocean currents.", CYAN),
        ("3", "Check risk", "Which Al Dhafra zones the oil reaches, how much, and the first arrival time.", AMBER),
        ("4", "Alert", "Bilingual English/Arabic Telegram alert with logged reply buttons.", EMERALD),
    ]
    x, y, gap = 100, 280, 36
    cw = (W - 200 - 3 * gap) // 4
    ch = 520
    for i, (num, head, body, col) in enumerate(steps):
        cx = x + i * (cw + gap)
        panel(d, (cx, y, cx + cw, y + ch))
        d.ellipse((cx + 30, y + 32, cx + 100, y + 102), fill=col)
        nf = font("bold", 38)
        d.text((cx + 65 - text_w(d, num, nf) / 2, y + 44), num, font=nf, fill=BG)
        d.text((cx + 30, y + 130), head, font=font("bold", 44), fill=WHITE)
        para(d, cx + 30, y + 210, body, font("regular", 34), cw - 60, fill=MUTED)
        if i < 3:
            ax = cx + cw + gap // 2
            d.polygon([(ax - 9, y + ch // 2 - 14), (ax + 9, y + ch // 2), (ax - 9, y + ch // 2 + 14)], fill=CYAN)
    return img


def scene3():
    img, d = base(3, "Real backtest: 21 Oct 2026 spill", "Sentinel-1 radar, Umm Al Quwain")
    place_image(img, IMG_BACKTEST, (1020, 210, 1820, 1000), caption="72 h drift forecast of the real 21 Oct slick")
    d = ImageDraw.Draw(img)
    x, mw, y = 100, 860, 240
    y = bullets(d, x, y, [
        "A 40 km dark streak about 14 km off Umm Al Quwain.",
        "Calm-sea check removed 100% of false patches on 15 Oct and 89% on 18 Oct.",
    ], font("regular", 34), mw)
    y += 16
    d.text((x, y), "Forecast vs the next radar pass (24 Oct)", font=font("semibold", 32), fill=WHITE)
    y += 60
    bar_chart(d, x, y, mw, [
        ("Wind + currents (used in the alert)", 34, EMERALD, True),
        ("Wind only", 5, AMBER, False),
        ("No drift", 1, MUTED, False),
    ])
    return img


def scene4():
    img, d = base(4, "The alert, version 3", "What a site team receives")
    place_image(img, IMG_ALERT, (930, 196, 1820, 1004), crop=(0, 0, 992, 935),
                caption="Telegram alert as received (English part; Arabic follows)")
    d = ImageDraw.Draw(img)
    x, mw, y = 100, 780, 240
    y = para(d, x, y, "Plain English and Arabic, no jargon.", font("semibold", 38), mw)
    y += 30
    y = bullets(d, x, y, [
        "Where the oil is, which areas are at risk, and when it could arrive.",
        "How sure we are, in one word, with the reason.",
        "\"What to do now\": 3 concrete steps.",
        "\"Who to contact\": site safety team first, then the environment authority.",
        "When the next satellite check is.",
    ], font("regular", 30), mw, gap_after=12)
    y += 18
    d.text((x, y), "One-tap replies, logged anonymously:", font=font("medium", 30), fill=MUTED)
    y += 54
    bx = x
    for label, col in [("I can see oil", EMERALD), ("No oil seen", RED), ("Can't check", MUTED)]:
        bx, _ = badge(d, bx, y, label, col, font("semibold", 26))
        bx += 14
    return img


def scene5():
    img, d = base(5, "Tested with real UAE professionals", "14 Dec 2026, anonymous, with consent")
    x, y = 100, 240
    cw, gap = 830, 60
    testers = [
        ("Tester 1", "UAE utility, power network operations", "10+ years", "5 / 5 / 5"),
        ("Tester 2", "UAE oil and gas, materials engineer", "10+ years", "5 / 5 / 4"),
    ]
    for i, (t, role, exp, scores) in enumerate(testers):
        cx = x + i * (cw + gap)
        panel(d, (cx, y, cx + cw, y + 250))
        d.text((cx + 36, y + 30), t, font=font("bold", 40), fill=CYAN)
        d.text((cx + 36, y + 90), role, font=font("regular", 32), fill=WHITE)
        d.text((cx + 36, y + 138), exp, font=font("regular", 30), fill=MUTED)
        d.text((cx + 36, y + 186), "Clarity / usefulness / trust:", font=font("regular", 28), fill=MUTED)
        d.text((cx + 36 + text_w(d, "Clarity / usefulness / trust:  ", font("regular", 28)), y + 180),
               scores, font=font("bold", 34), fill=EMERALD)
    y += 300
    lx, rx = x, x + cw + gap
    d.text((lx, y), "What we learned", font=font("bold", 38), fill=WHITE)
    d.text((rx, y), "What we changed (v2 to v3)", font=font("bold", 38), fill=WHITE)
    y += 70
    bullets(d, lx, y, [
        "Both found the oil and saw that confidence was low.",
        "Both need 1 to 2 days of warning.",
        "Neither gave the exact arrival time.",
        "Both asked who to contact and what to do next.",
    ], font("regular", 31), cw, dot=AMBER, gap_after=12)
    bullets(d, rx, y, [
        "Added \"What to do now\" action steps.",
        "Added contact roles.",
        "Added the next satellite pass.",
        "Clearer reply buttons.",
    ], font("regular", 31), cw, dot=EMERALD, gap_after=12)
    return img


def scene6():
    img, d = base(6, "Al Dhafra drill", "Hypothetical spill, real weather")
    place_image(img, IMG_DRILL, (960, 220, 1820, 1000), caption="72 h drift forecast, real 4 Dec 2026 weather",
                banner=("DRILL – hypothetical, real 4 Dec weather", AMBER))
    d = ImageDraw.Draw(img)
    x, mw, y = 100, 800, 240
    y = para(d, x, y, "The real 21 Oct slick shape, moved offshore of Al Dhafra.", font("regular", 34), mw)
    y += 14
    code_box(d, x, y, "python src/run_core.py --drill al-dhafra", mw)
    y += 110
    rows = [
        ("Shuweihat coast", "~47% within 48 h", "first oil ~5 h", RED),
        ("Sir Bani Yas Island shore", "~40% at 96 h", "", AMBER),
        ("Marawah reserve", "3%", "", CYAN),
        ("Mirfa coast", "0%", "", MUTED),
    ]
    for name, val, note, col in rows:
        panel(d, (x, y, x + mw, y + 108), r=18)
        d.rectangle((x + 2, y + 16, x + 10, y + 92), fill=col)
        d.text((x + 34, y + 18), name, font=font("semibold", 31), fill=WHITE)
        d.text((x + 34, y + 60), note or " ", font=font("regular", 26), fill=MUTED)
        vf = font("bold", 36)
        d.text((x + mw - 30 - text_w(d, val, vf), y + 34), val, font=vf, fill=col)
        y += 124
    return img


def scene7():
    live_img = LIVE_DIR / "quicklook.png"
    if not live_img.exists():
        pngs = sorted(LIVE_DIR.glob("*.png"))
        live_img = pngs[0]
    img, d = base(7, "Live check and calm-scene guard", "New radar, 16 Dec 2026")
    place_image(img, live_img, (900, 220, 1820, 1000), caption="Sentinel-1C over Al Dhafra, 16 Dec 2026")
    d = ImageDraw.Draw(img)
    x, mw, y = 100, 740, 240
    panel(d, (x, y, x + mw, y + 250))
    d.text((x + 34, y + 28), "What happened", font=font("bold", 34), fill=AMBER)
    para(d, x + 34, y + 84, "290 calm-water look-alikes over shallow banks were flagged. Wind was only 3 to 4 m/s.",
         font("regular", 30), mw - 68)
    y += 290
    panel(d, (x, y, x + mw, y + 330))
    d.text((x + 34, y + 28), "What we changed", font=font("bold", 34), fill=EMERALD)
    yy = para(d, x + 34, y + 84, "Calm-scene guard: more than 20 patches or more than 100 km² means no alert.",
              font("regular", 30), mw - 68)
    badge(d, x + 34, yy + 24, "Sea too calm to judge", EMERALD, font("semibold", 28))
    return img


def scene8():
    img, d = base(8, "Feasible today, built for Al Dhafra", "Feasibility")
    x, y = 100, 240
    cw, gap = 830, 60
    panel(d, (x, y, x + cw, y + 380))
    d.text((x + 36, y + 30), "Free, open data and tools", font=font("bold", 38), fill=CYAN)
    bullets(d, x + 36, y + 100, [
        "Sentinel-1 radar about every 3 days over Al Dhafra",
        "ERA5 wind and Open-Meteo currents",
        "OpenDrift (open source)",
    ], font("regular", 31), cw - 72, gap_after=14)
    rx = x + cw + gap
    panel(d, (rx, y, rx + cw, y + 380))
    d.text((rx + 36, y + 30), "Runs on modest hardware", font=font("bold", 38), fill=EMERALD)
    bullets(d, rx + 36, y + 100, [
        "A laptop or a small cloud machine",
        "Operational use: a commercial Earth Engine licence, or the free Copernicus Data Space",
    ], font("regular", 31), cw - 72, dot=EMERALD, gap_after=14)
    y += 450
    d.text((x, y), "Team Infra Nova:  Asmita Pal  ·  Kameshwaran Saravanan", font=font("semibold", 38), fill=WHITE)
    d.text((x, y + 66), "github.com/Kameshwaran-Saravanan/oilcast-al-dhafra", font=font("mono", 32), fill=CYAN)
    return img


SCENES = [(scene1, 12), (scene2, 12), (scene3, 15), (scene4, 15),
          (scene5, 14), (scene6, 15), (scene7, 12), (scene8, 10)]


# ---------------------------------------------------------------- render
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", action="store_true", help="keep the scene PNGs in docs/demo-frames/")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found on PATH (macOS: brew install ffmpeg)")
    for p in (IMG_BACKTEST, IMG_ALERT, IMG_DRILL):
        if not p.exists():
            sys.exit(f"missing image: {p}")

    tmp = Path(tempfile.mkdtemp(prefix="oilcast_demo_"))
    paths, durs = [], []
    for i, (fn, dur) in enumerate(SCENES, 1):
        p = tmp / f"scene{i}.png"
        fn().save(p)
        paths.append(p)
        durs.append(dur)
        print(f"scene {i}: {dur}s")

    # inputs: each still looped for its duration (+fade overlap except last)
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for p, dur in zip(paths, durs):
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", str(dur), "-i", str(p)]
    total = sum(durs) - FADE * (len(durs) - 1)
    cmd += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]

    chains, prev, offset = [], "[0:v]", 0.0
    for i in range(1, len(paths)):
        offset += durs[i - 1] - FADE
        out = f"[x{i}]"
        chains.append(f"{prev}[{i}:v]xfade=transition=fade:duration={FADE}:offset={offset:.2f}{out}")
        prev = out
    chains.append(f"{prev}fade=t=in:st=0:d={FADE},fade=t=out:st={total - FADE:.2f}:d={FADE},"
                  f"format=yuv420p[v]")
    cmd += ["-filter_complex", ";".join(chains),
            "-map", "[v]", "-map", f"{len(paths)}:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(FPS),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "64k", "-shortest", args.out]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd, check=True)

    if args.frames:
        fd = ROOT / "docs" / "demo-frames"
        fd.mkdir(exist_ok=True)
        for p in paths:
            shutil.copy(p, fd / p.name)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"wrote {args.out} ({total:.1f}s)")


if __name__ == "__main__":
    main()

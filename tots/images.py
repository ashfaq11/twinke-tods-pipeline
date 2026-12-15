"""Scene pictures for each video.

Primary: Pollinations.ai (free, no key; set POLLINATIONS_TOKEN to lift rate limits).
Fallback: a cartoon scene drawn locally with Pillow + emoji, so a run never fails.
"""
import os
import random
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
STYLES = [
    "cute 3D cartoon render, soft lighting, pastel colours",
    "flat vector children's book illustration, bright colours",
    "soft watercolor storybook illustration",
    "paper cut-out craft style, layered paper, playful",
    "colourful crayon drawing style, kid friendly",
    "claymation style, cute rounded characters",
]
SAFE = "for toddlers, happy, friendly, no text, no letters, no words, wholesome, vertical composition"
EMOJI_FONT = os.environ.get("EMOJI_FONT", "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")


def pollinations(prompt, seed, out):
    q = urllib.parse.quote(prompt)
    base = os.environ.get("POLLINATIONS_URL", "https://image.pollinations.ai/prompt/")
    url = f"{base}{q}?width={W}&height={H}&nologo=true&seed={seed}&model=flux"
    headers = {"User-Agent": "twinkle-tots-pipeline/1.0"}
    if os.environ.get("POLLINATIONS_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["POLLINATIONS_TOKEN"]
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
                data = r.read()
            img = Image.open(__import__("io").BytesIO(data)).convert("RGB")
            img = _cover(img)
            img.save(out, quality=92)
            return True
        except Exception as e:
            print(f"  pollinations attempt {attempt + 1} failed: {e}")
            time.sleep(8 * (attempt + 1))
    return False


def _cover(img):
    s = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * s + 1), int(img.height * s + 1)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


def _emoji(ch, size):
    try:
        f = ImageFont.truetype(EMOJI_FONT, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
        im = im.crop(im.getbbox() or (0, 0, 160, 160))
        return im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)
    except Exception:
        return None


def procedural(emojis, seed, out, night=False):
    r = random.Random(seed)
    palettes = [((135, 206, 250), (255, 240, 245)), ((255, 214, 165), (255, 255, 224)),
                ((186, 225, 255), (224, 255, 230)), ((221, 190, 255), (255, 228, 240))]
    top, bottom = ((20, 24, 82), (88, 60, 160)) if night else r.choice(palettes)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - k) + bottom[i] * k) for i in range(3)))
    if night:
        for _ in range(120):
            x, y, s = r.randrange(W), r.randrange(int(H * .6)), r.choice([2, 3, 4])
            d.ellipse([x, y, x + s, y + s], fill=(255, 255, 220))
        d.ellipse([760, 180, 960, 380], fill=(255, 250, 205))
    else:
        d.ellipse([780, 140, 1000, 360], fill=(255, 221, 87))
        for _ in range(4):
            cx, cy = r.randrange(-50, W), r.randrange(250, 800)
            for dx in (0, 70, 140, 50):
                d.ellipse([cx + dx, cy - (30 if dx == 50 else 0), cx + dx + 140, cy + 90], fill=(255, 255, 255))
    hill = [(80, 180, 90), (110, 200, 110), (60, 150, 80)] if not night else [(40, 60, 90), (55, 75, 110), (30, 45, 70)]
    for i, base in enumerate((1250, 1400, 1550)):
        cx = r.randrange(0, W)
        d.ellipse([cx - 1100, base, cx + 1100, base + 1200], fill=hill[i])
    for _ in range(25 if not night else 0):
        x, y = r.randrange(W), r.randrange(1450, H)
        c = r.choice([(255, 105, 180), (255, 255, 0), (255, 165, 0), (255, 255, 255)])
        d.ellipse([x, y, x + 22, y + 22], fill=c)
    img = img.filter(ImageFilter.GaussianBlur(1))
    rgba = img.convert("RGBA")
    picks = list(emojis) or ["⭐"]
    main = _emoji(r.choice(picks), 560)
    if main:
        rgba.alpha_composite(main, ((W - main.width) // 2, 620))
    for e in picks[:3]:
        small = _emoji(e, 170)
        if small:
            rgba.alpha_composite(small, (r.randrange(40, W - 210), r.randrange(380, 560)))
    rgba.convert("RGB").save(out, quality=92)
    return True


def make_scenes(song, n, seed, tmp, use_ai=True):
    """Return list of n image paths and the source used."""
    r = random.Random(seed)
    style = r.choice(STYLES)
    hints = song.get("scenes") or [song["title"]]
    night = any(w in " ".join(song["lines"]).lower() for w in ("star", "night", "moon", "sleep"))
    paths, source = [], "pollinations"
    for i in range(n):
        p = f"{tmp}/scene{i}.jpg"
        prompt = f"{hints[i % len(hints)]}, {style}, {SAFE}"
        ok = use_ai and pollinations(prompt, seed * 10 + i, p)
        use_ai = use_ai and ok  # service down: stop retrying for the rest
        if not ok:
            source = "procedural"
            procedural(song.get("emoji", []), seed * 10 + i, p, night=night)
        paths.append(p)
    return paths, source, style

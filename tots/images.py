"""Scene pictures for each video.

Tried in order:
  1. Pollinations.ai  (free; add POLLINATIONS_TOKEN from enter.pollinations.ai if anonymous use is refused)
  2. Hugging Face FLUX.1-schnell (free account token in HF_TOKEN)
  3. Busy cartoon scene drawn locally (emoji kids, toys, animals) that render.py animates
Why a provider failed is printed and added to the GitHub run summary.
"""
import io
import json
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
STYLES = [
    "cute 3D Pixar-style cartoon render, soft lighting, vibrant colours",
    "flat vector children's book illustration, bright saturated colours",
    "soft watercolor storybook illustration, lots of detail",
    "paper cut-out craft style, layered paper, playful",
    "claymation style, cute rounded characters",
    "colourful kids cartoon, cheerful, detailed background",
]
BUSY = [
    "crowded with many happy children of different ethnicities playing together",
    "full of colourful toys, teddy bears, balloons, blocks and kites",
    "with lots of cute baby animals and smiling kids dancing",
    "a lively playground scene with many kids, toys and bright decorations",
]
SAFE = "for toddlers, happy, wholesome, highly detailed, no text, no letters, no words, vertical 9:16 composition"
EMOJI_FONT = os.environ.get("EMOJI_FONT", "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")
KIDS = ["👧", "👦", "🧒", "👶"]
TOYS = ["🧸", "🪀", "🎈", "🪁", "🚂", "⚽", "🥁", "🧩", "🚗", "🎨", "🪅", "🎠", "🏀"]
CRITTERS = ["🐶", "🐱", "🐰", "🐥", "🐻", "🐼", "🦋", "🐸"]
ERRORS = []


def _note(msg):
    print("  " + msg)
    if msg not in ERRORS:
        ERRORS.append(msg)


def _save(data, out):
    _cover(Image.open(io.BytesIO(data)).convert("RGB")).save(out, quality=95)


_last_call = [0.0]
GAP = 46  # anonymous free tier: 1 image every 45 s per network


def _retry_after(e, body):
    try:
        return int(e.headers.get("Retry-After"))
    except (TypeError, ValueError):
        m = re.search(rb"[Rr]etry after (\d+)", body)
        return int(m.group(1)) if m else GAP


def pollinations(prompt, seed, out):
    q = urllib.parse.quote(prompt[:900])
    seed = seed % 2_000_000_000  # API rejects seeds above 32-bit
    tok = os.environ.get("POLLINATIONS_TOKEN")
    params = f"width=768&height=1344&seed={seed}&model=flux"
    urls = ([f"https://gen.pollinations.ai/image/{q}?{params}&nologo=true"] if tok else []) + \
           [f"https://image.pollinations.ai/prompt/{q}?{params}", f"https://image.pollinations.ai/prompt/{q}"]
    headers = {"User-Agent": "twinkle-tots-pipeline/1.2"}
    if tok:
        headers["Authorization"] = "Bearer " + tok
    for url in urls:
        host = url.split("/")[2]
        for attempt in range(3):
            if not tok:  # pace anonymous calls
                wait = GAP - (time.time() - _last_call[0])
                if wait > 0:
                    time.sleep(wait)
            _last_call[0] = time.time()
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=180) as r:
                    _save(r.read(), out)
                return True
            except urllib.error.HTTPError as e:
                body = e.read()
                _note(f"pollinations {host}: HTTP {e.code} {body[:400]!r}")
                if e.code in (402, 429):
                    time.sleep(_retry_after(e, body) + 2)
                    continue
                break  # 400/401/403: try the next URL form
            except Exception as e:
                _note(f"pollinations {host}: {e}")
                time.sleep(10)
    return False


def huggingface(prompt, seed, out):
    tok = os.environ.get("HF_TOKEN")
    if not tok:
        return False
    url = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
    body = json.dumps({"inputs": prompt, "parameters": {"width": 768, "height": 1344, "seed": seed % 2_000_000_000}}).encode()
    for _ in range(2):
        try:
            req = urllib.request.Request(url, data=body, headers={"Authorization": "Bearer " + tok,
                                                                  "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                _save(r.read(), out)
            return True
        except urllib.error.HTTPError as e:
            _note(f"huggingface: HTTP {e.code} {e.read()[:150]!r}")
            if e.code in (401, 402, 403):
                return False
        except Exception as e:
            _note(f"huggingface: {e}")
        time.sleep(15)
    return False


def _cover(img):
    s = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * s + 1), int(img.height * s + 1)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


_cache = {}


def emoji(ch, size):
    if (ch, size) not in _cache:
        try:
            f = ImageFont.truetype(EMOJI_FONT, 109)
            im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((100, 100), ch, font=f, embedded_color=True, anchor="mm")
            im = im.crop(im.getbbox() or (0, 0, 200, 200))
            _cache[(ch, size)] = im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)
        except Exception:
            _cache[(ch, size)] = None
    return _cache[(ch, size)]


def background(seed, out, night=False):
    r = random.Random(seed)
    palettes = [((120, 200, 255), (255, 240, 250)), ((255, 200, 150), (255, 250, 210)),
                ((170, 220, 255), (210, 255, 225)), ((210, 180, 255), (255, 220, 235))]
    top, bottom = ((18, 22, 80), (95, 60, 170)) if night else r.choice(palettes)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - k) + bottom[i] * k) for i in range(3)))
    if night:
        for _ in range(160):
            x, y, s = r.randrange(W), r.randrange(int(H * .55)), r.choice([2, 3, 4, 5])
            d.ellipse([x, y, x + s, y + s], fill=(255, 255, 220))
        d.ellipse([760, 160, 960, 360], fill=(255, 250, 205))
    else:
        d.ellipse([780, 140, 1010, 370], fill=(255, 221, 87))
        for _ in range(5):
            cx, cy = r.randrange(-80, W), r.randrange(240, 700)
            for dx, dy in ((0, 0), (70, -35), (140, 0), (60, 20)):
                d.ellipse([cx + dx, cy + dy, cx + dx + 150, cy + dy + 95], fill=(255, 255, 255))
        cols = [(255, 90, 90), (255, 200, 60), (90, 200, 90), (80, 160, 255), (200, 110, 255)]
        for x in range(0, W, 60):  # party bunting
            d.polygon([(x, 60), (x + 50, 60), (x + 25, 115)], fill=cols[(x // 60) % 5])
        d.line([(0, 60), (W, 60)], fill=(120, 80, 60), width=4)
    hills = [(80, 180, 90), (110, 205, 110), (60, 155, 80)] if not night else [(40, 60, 95), (55, 78, 115), (32, 48, 75)]
    for i, base in enumerate((1150, 1330, 1520)):
        cx = r.randrange(0, W)
        d.ellipse([cx - 1200, base, cx + 1200, base + 1300], fill=hills[i])
    for _ in range(0 if night else 4):  # houses and trees on the hill
        x, y = r.randrange(0, W - 160), r.randrange(1000, 1130)
        if r.random() < .5:
            d.rectangle([x, y, x + 140, y + 110], fill=r.choice([(255, 180, 180), (255, 230, 150), (180, 220, 255)]))
            d.polygon([(x - 15, y), (x + 70, y - 70), (x + 155, y)], fill=(210, 80, 80))
        else:
            d.rectangle([x + 55, y + 40, x + 80, y + 140], fill=(130, 90, 60))
            d.ellipse([x, y - 60, x + 140, y + 70], fill=(70, 170, 80))
    for _ in range(0 if night else 40):
        x, y = r.randrange(W), r.randrange(1350, H)
        d.ellipse([x, y, x + 24, y + 24], fill=r.choice([(255, 105, 180), (255, 255, 0), (255, 165, 0), (255, 255, 255)]))
    img.filter(ImageFilter.GaussianBlur(0.8)).save(out, quality=95)


def sprites_for(song, seed):
    """Characters that bounce around a locally drawn scene: the song's star, kids, toys, animals."""
    r = random.Random(seed)
    main = song.get("emoji") or ["⭐"]
    items = [(r.choice(main), r.randint(380, 460), "hero")]
    items += [(r.choice(KIDS), r.randint(170, 230), "kid") for _ in range(r.randint(3, 4))]
    items += [(r.choice(TOYS), r.randint(110, 160), "toy") for _ in range(r.randint(3, 4))]
    items += [(r.choice(CRITTERS + main), r.randint(120, 170), "pet") for _ in range(2)]
    out = []
    for ch, size, kind in items:
        im = emoji(ch, size)
        if im is None:
            continue
        if kind == "hero":
            x, y = (W - im.width) // 2, 520
        else:
            x, y = r.randrange(30, W - im.width - 30), r.randrange(1000 if kind != "toy" else 880, 1450)
        out.append({"img": im, "x": x, "y": y, "amp": 18 if kind == "hero" else r.uniform(12, 40),
                    "freq": r.uniform(0.8, 2.0), "phase": r.uniform(0, 6.28),
                    "drift": 0 if kind == "hero" else r.uniform(-30, 30)})
    out.sort(key=lambda s: s["y"] + s["img"].height)  # back to front
    return out


MAX_AI = 12  # free tier is slow (1 picture / 45 s), so make 12 and reuse them with different zoom/pan


def make_scenes(song, n, seed, tmp, use_ai=True):
    """Return (list of {"path", "sprites"}, source names, style)."""
    r = random.Random(seed)
    style = r.choice(STYLES)
    hints = song.get("scenes") or [song["title"]]
    night = any(w in " ".join(song["lines"]).lower() for w in ("star", "night", "moon", "sleep"))
    scenes, sources, ai_pics = [], set(), []
    providers = [pollinations, huggingface] if use_ai else []
    for i in range(n):
        p = f"{tmp}/scene{i}.jpg"
        got = None
        if i < MAX_AI:
            prompt = f"{hints[i % len(hints)]}, {BUSY[(i + seed) % len(BUSY)]}, {style}, {SAFE}"
            for prov in list(providers):
                if prov(prompt, seed * 100 + i, p):
                    got = prov.__name__
                    ai_pics.append(p)
                    break
                providers.remove(prov)  # gave up after retries: skip it for later scenes
        elif ai_pics:
            p, got = ai_pics[i % len(ai_pics)], "reused"
        if got:
            sources.add(got if got != "reused" else "pollinations" if "pollinations" in sources else "huggingface")
            scenes.append({"path": p, "sprites": []})
        else:
            sources.add("procedural")
            background(seed * 100 + i, p, night=night)
            scenes.append({"path": p, "sprites": sprites_for(song, seed * 100 + i)})
        print(f"  scene {i + 1}/{n}: {got or 'procedural'}")
    return scenes, "+".join(sorted(sources)), style

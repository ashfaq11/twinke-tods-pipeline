"""Draw every frame in Python (zoom/pan, bouncing characters, crossfades) and encode with ffmpeg + sing-along captions."""
import math
import random
import subprocess

from PIL import Image

W, H, FPS = 1080, 1920, 30
XF = 0.6  # crossfade seconds
OVER = 1.18  # background is drawn this much bigger so we can zoom and pan inside it
ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,{font},88,{fill},&H00FFFFFF,{outline},&H64000000,-1,0,0,0,100,100,0,0,1,9,4,2,70,70,330,1
Style: Title,{font},76,&H00FFFFFF,&H00FFFFFF,{outline},&H64000000,-1,0,0,0,100,100,0,0,1,8,3,8,60,60,170,1
Style: Brand,{font},44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,8,40,40,70,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
# ASS colours are &HAABBGGRR. Karaoke: white fills to the highlight colour as words are sung.
THEMES = [("&H0000E1FF", "&H00A0207F"), ("&H00FF66FF", "&H00602000"), ("&H0066FF99", "&H00302080"),
          ("&H0000A5FF", "&H00500030")]


def _ts(t):
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def write_ass(path, title, captions, total, seed, font="DejaVu Sans"):
    """captions: list of (text, start, end)."""
    fill, outline = random.Random(seed).choice(THEMES)
    out = [ASS_HEAD.format(font=font, fill=fill, outline=outline)]
    out.append(f"Dialogue: 0,{_ts(0)},{_ts(total)},Brand,,0,0,0,,Twinkle Tots TV")
    first = captions[0][1] if captions else 3
    out.append(f"Dialogue: 0,{_ts(0)},{_ts(max(first + 1.0, 3.5))},Title,,0,0,0,,{{\\fad(300,400)}}{title}")
    for line, a, b in captions:
        words = line.split()
        total_ch = sum(len(w) + 1 for w in words)
        cs = (b - a) * 100
        kar = "".join(f"{{\\kf{max(1, int(cs * (len(w) + 1) / total_ch))}}}{w} " for w in words)
        pop = "{\\fad(120,120)\\fscx70\\fscy70\\t(0,180,\\fscx108\\fscy108)\\t(180,300,\\fscx100\\fscy100)}"
        out.append(f"Dialogue: 0,{_ts(a - 0.15)},{_ts(b + 0.35)},Lyric,,0,0,0,,{pop}{kar.strip()}")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")


class _Scene:
    def __init__(self, sc, start, end, r):
        img = Image.open(sc["path"]).convert("RGB")
        self.big = img.resize((int(W * OVER), int(H * OVER)), Image.LANCZOS)
        self.sprites = sc["sprites"]
        self.start, self.end = start, end
        self.mode = r.choice(["in", "out", "panl", "panr", "up"])

    def frame(self, t):
        span = self.end - self.start + XF
        p = min(max((t - self.start) / span, 0), 1)
        e = p * p * (3 - 2 * p)  # ease in-out
        z = {"in": 1 + 0.14 * e, "out": 1.14 - 0.14 * e}.get(self.mode, 1.08)
        cw, ch = W / z, H / z  # window inside the bigger picture; smaller window = zoomed in
        free_x, free_y = self.big.width - cw, self.big.height - ch
        fx = {"panl": 1 - e, "panr": e}.get(self.mode, 0.5)
        fy = {"up": 1 - e}.get(self.mode, 0.5)
        x0, y0 = free_x * fx, free_y * fy
        im = self.big.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        if self.sprites:
            im = im.convert("RGBA")
            tt = t - self.start
            for s in self.sprites:
                dy = -abs(math.sin(tt * s["freq"] * math.pi + s["phase"])) * s["amp"]
                dx = s["drift"] * math.sin(tt * 0.6 + s["phase"])
                im.alpha_composite(s["img"], (int(s["x"] + dx), int(s["y"] + dy)))
            im = im.convert("RGB")
        return im


def render(scenes, bounds, audio_wav, ass_path, duration, out_mp4, seed, fontsdir=None, preset="slow", crf=18):
    """scenes: [{"path","sprites"}]; bounds: [(start, end)] per scene covering 0..duration."""
    r = random.Random(seed)
    objs = [_Scene(sc, a, b, r) for sc, (a, b) in zip(scenes, bounds)]
    sub = ass_path.replace("\\", "/").replace(":", "\\:")
    fd = f":fontsdir={fontsdir}" if fontsdir else ""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", audio_wav, "-map", "0:v", "-map", "1:a",
           "-vf", f"subtitles='{sub}'{fd},format=yuv420p", "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
           "-profile:v", "high", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-t", f"{duration:.3f}",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    k = 0
    for f in range(int(duration * FPS) + 1):
        t = f / FPS
        while k + 1 < len(objs) and t >= objs[k].end:
            k += 1
        im = objs[k].frame(t)
        if k + 1 < len(objs) and t > objs[k].end - XF:  # crossfade into next scene
            a = (t - (objs[k].end - XF)) / XF
            im = Image.blend(im, objs[k + 1].frame(t), a)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("ffmpeg failed")

"""Put it together with ffmpeg: slow zoom/pan scenes, crossfades, sing-along captions."""
import random
import subprocess

W, H, FPS = 1080, 1920, 30
XF = 0.6  # crossfade seconds
ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,{font},86,{fill},&H00FFFFFF,{outline},&H64000000,-1,0,0,0,100,100,0,0,1,9,4,2,70,70,330,1
Style: Title,{font},72,&H00FFFFFF,&H00FFFFFF,{outline},&H64000000,-1,0,0,0,100,100,0,0,1,8,3,8,60,60,170,1
Style: Brand,{font},44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,8,40,40,70,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
# ASS colours are &HAABBGGRR. Karaoke: SecondaryColour (white) fills to PrimaryColour as words are sung.
THEMES = [("&H0000E1FF", "&H00A0207F"), ("&H00FF66FF", "&H00602000"), ("&H0066FF99", "&H00302080"),
          ("&H0000A5FF", "&H00500030")]


def _ts(t):
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def write_ass(path, title, lines, times, total, seed, font="DejaVu Sans"):
    fill, outline = random.Random(seed).choice(THEMES)
    out = [ASS_HEAD.format(font=font, fill=fill, outline=outline)]
    out.append(f"Dialogue: 0,{_ts(0)},{_ts(total)},Brand,,0,0,0,,Twinkle Tots TV")
    out.append(f"Dialogue: 0,{_ts(0)},{_ts(max(times[0][0] + 2.5, 3.5))},Title,,0,0,0,,{{\\fad(300,400)}}{title}")
    for line, (a, b) in zip(lines, times):
        words = line.split()
        total_ch = sum(len(w) + 1 for w in words)
        cs = (b - a) * 100
        kar = "".join(f"{{\\kf{max(1, int(cs * (len(w) + 1) / total_ch))}}}{w} " for w in words)
        out.append(f"Dialogue: 0,{_ts(a - 0.15)},{_ts(b + 0.35)},Lyric,,0,0,0,,{{\\fad(120,120)}}{kar.strip()}")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")


def render(images, audio_wav, ass_path, duration, out_mp4, seed, fontsdir=None):
    r = random.Random(seed)
    n = len(images)
    seg = (duration + XF * (n - 1)) / n  # each scene's length incl. overlap
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for img in images:
        cmd += ["-loop", "1", "-t", f"{seg:.3f}", "-i", img]
    cmd += ["-i", audio_wav]
    frames = int(seg * FPS)
    parts = []
    for i in range(n):
        mode = r.choice(["in", "out", "panl", "panr"])
        z = {"in": f"1+0.15*on/{frames}", "out": f"1.15-0.15*on/{frames}"}.get(mode, "1.12")
        x = {"panl": f"(iw-iw/zoom)*(1-on/{frames})", "panr": f"(iw-iw/zoom)*on/{frames}"}.get(mode, "iw/2-(iw/zoom/2)")
        parts.append(f"[{i}:v]scale={W * 2}:{H * 2},zoompan=z='{z}':x='{x}':y='ih/2-(ih/zoom/2)'"
                     f":d={frames}:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p[v{i}]")
    last = "v0"
    for i in range(1, n):
        off = i * (seg - XF)
        tr = r.choice(["fade", "slideleft", "circleopen", "smoothup", "wiperight", "radial"])
        parts.append(f"[{last}][v{i}]xfade=transition={tr}:duration={XF}:offset={off:.3f}[x{i}]")
        last = f"x{i}"
    sub = ass_path.replace("\\", "/").replace(":", "\\:")
    fd = f":fontsdir={fontsdir}" if fontsdir else ""
    parts.append(f"[{last}]subtitles='{sub}'{fd}[vout]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[vout]", "-map", f"{n}:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-t", f"{duration:.3f}", "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)

"""Make (and optionally upload) today's Short.

    python -m tots.main               # make video into out/
    python -m tots.main --upload      # make + upload (only if YT_* secrets are set)
    python -m tots.main --rhyme humpty-dumpty --no-ai   # pick one, skip AI images
"""
import argparse
import datetime as dt
import json
import os
import random
import shutil
import tempfile
import wave

import numpy as np

from . import generator, images, render, voice

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state.json")
RHYMES = os.path.join(ROOT, "content", "rhymes.json")
FONTS = os.path.join(ROOT, "fonts")
HASHTAGS = "#nurseryrhymes #kidssongs #shorts #toddlers #preschool #learning"
BASE_TAGS = ["nursery rhymes", "kids songs", "rhymes for kids", "toddler songs", "preschool learning",
             "baby songs", "sing along", "twinkle tots tv", "shorts"]


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"used": [], "history": []}


def save_state(s):
    json.dump(s, open(STATE, "w"), indent=1)


def pick_song(state, seed, forced=None):
    rhymes = json.load(open(RHYMES))
    if forced:
        return next(r for r in rhymes if r["id"] == forced)
    used = set(state["used"])
    fresh = [r for r in rhymes if r["id"] not in used]
    recent_topics = [h.get("topic") for h in state["history"][-3:]]
    # Alternate: classic rhyme on even runs, original learning song on odd runs (or when classics run out).
    if fresh and len(state["history"]) % 2 == 0:
        return random.Random(seed).choice(fresh)
    return generator.generate(seed, avoid_topics=recent_topics, used_ids=used)


def metadata(song):
    title = song["title"]
    suffix = " | Nursery Rhymes for Kids #shorts"
    if len(title + suffix) > 100:
        suffix = " #shorts"
    desc = (f"{song['title']} - sing along with Twinkle Tots TV!\n\nLyrics:\n" + "\n".join(song["lines"]) +
            f"\n\nNew songs for toddlers and preschoolers every day.\n\n{HASHTAGS}")
    tags = BASE_TAGS + [song["title"].lower()[:60]] + ([song["topic"]] if song.get("topic") else [])
    return {"title": (title + suffix)[:100], "description": desc[:4900], "tags": tags}


def write_wav(path, a):
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(voice.SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def sung_lines(song, rounds):
    seq = [f"Hello friends! Let's sing {song['title']}!"]
    for r in range(rounds):
        if r:
            seq.append(["Let's sing it again!", "One more time, everybody!", "Sing it with me!",
                        "Clap along this time!", "Last time, let's sing loud!"][(r - 1) % 5])
        seq += song["lines"]
    seq.append("Yay! Great singing! See you next time on Twinkle Tots TV!")
    return seq


def make(song, seed, out_dir, use_ai=True, target=90):
    tmp = tempfile.mkdtemp(prefix="tots-")
    try:
        v = random.Random(seed).choice(voice.VOICES)
        est_round = len(song["lines"]) * 2.9
        rounds = max(1, min(6, round((min(target, 170) - 8) / est_round)))
        while True:
            sung = sung_lines(song, rounds)
            vocal, times, engine = voice.build_vocal(sung, v, tmp)
            dur = len(vocal) / voice.SR
            if dur <= 175 or rounds == 1:  # Shorts must stay under 3 minutes
                break
            rounds -= 1
        audio = vocal / (np.max(np.abs(vocal)) + 1e-6) * 0.9  # voice only; add music in YouTube when uploading
        wav = f"{tmp}/voice.wav"
        write_wav(wav, audio)

        # one picture per sung line (max 30), new pictures every round
        n = min(len(sung), 30)
        groups = [list(range(len(sung)))[i * len(sung) // n:(i + 1) * len(sung) // n] for i in range(n)]
        starts = [0.0] + [times[g[0]][0] - 0.25 for g in groups[1:]]
        bounds = [(starts[i], starts[i + 1] if i + 1 < n else dur) for i in range(n)]
        scenes, img_src, style = images.make_scenes(song, n, seed, tmp, use_ai=use_ai)

        ass = f"{tmp}/lyrics.ass"
        render.write_ass(ass, song["title"], [(l, a, b) for l, (a, b) in zip(sung, times)], dur, seed)
        os.makedirs(out_dir, exist_ok=True)
        mp4 = os.path.join(out_dir, f"{dt.date.today()}-{song['id']}.mp4")
        render.render(scenes, bounds, wav, ass, dur, mp4, seed, fontsdir=FONTS if os.path.isdir(FONTS) else None,
                      preset=os.environ.get("X264_PRESET", "slow"))
        shutil.copy(scenes[min(1, n - 1)]["path"], mp4.replace(".mp4", "-cover.jpg"))
        info = {"voice": v, "tts": engine, "images": img_src, "style": style, "seconds": round(dur, 1),
                "rounds": rounds, "pictures": n}
        return mp4, info
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--rhyme", help="id from content/rhymes.json")
    ap.add_argument("--no-ai", action="store_true", help="draw scenes locally instead of Pollinations")
    ap.add_argument("--privacy", default=os.environ.get("YT_PRIVACY", "public"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    ap.add_argument("--seconds", type=int, default=int(os.environ.get("TARGET_SECONDS") or 90),
                    help="target length, 20-170 (Shorts limit is 3 min)")
    a = ap.parse_args()

    state = load_state()
    seed = int(dt.datetime.now().strftime("%Y%m%d%H")) + len(state["history"]) * 7919
    song = pick_song(state, seed, a.rhyme)
    print("Song:", song["id"])
    mp4, info = make(song, seed, a.out, use_ai=not a.no_ai, target=a.seconds)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(f"### {song['title']}\n{info}\n\n")
            if images.ERRORS:
                f.write("**Picture service problems (local cartoon pictures were used where they failed):**\n\n" +
                        "\n".join(f"- `{e}`" for e in images.ERRORS[:10]) + "\n")
    meta = metadata(song)
    print("Made:", mp4, info)
    json.dump(meta, open(mp4.replace(".mp4", ".json"), "w"), indent=1, ensure_ascii=False)
    with open(os.path.join(os.path.dirname(mp4), "metadata.txt"), "w", encoding="utf-8") as f:
        f.write(f"TITLE:\n{meta['title']}\n\nDESCRIPTION:\n{meta['description']}\n\nTAGS:\n{', '.join(meta['tags'])}\n\n"
                "WHEN UPLOADING:\n- Audience: Yes, it's made for kids\n"
                "- Altered or synthetic content: Yes (AI voice and pictures)\n- Category: Education\n"
                "- Add background music in the upload screen (YouTube Audio Library), kept low under the voice\n")

    entry = {"date": str(dt.date.today()), "id": song["id"], "topic": song.get("topic", "classic"), **info}
    if a.upload and not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        print("No YouTube secrets set: skipping upload, video is ready to download.")
        a.upload = False
    if a.upload:
        from . import upload
        try:
            entry["video_id"] = upload.upload(mp4, meta, privacy=a.privacy)
            msg = "Uploaded: https://youtube.com/shorts/" + entry["video_id"]
        except Exception as e:  # keep the video; you can upload it by hand
            msg = f"YouTube upload failed ({type(e).__name__}): {str(e)[:300]}. The video is still in Artifacts."
            print("::warning::" + msg)
        print(msg)
        if summary:
            open(summary, "a").write(f"**{msg}**\n")
    if not a.rhyme:
        state["used"].append(song["id"])
        state["history"].append(entry)
        save_state(state)


if __name__ == "__main__":
    main()

# Twinkle Tots TV – daily rhyme Shorts (free, GitHub Actions)

Every day at 09:00 IST (or whenever you press **Run workflow**) GitHub Actions makes one 9:16 Short. You download it and upload it yourself.

- **Song**: alternates 34 classic public-domain rhymes (`content/rhymes.json`) with original learning songs from templates (colours, counting, animal sounds, shapes, fruits, vehicles, phonics). `state.json` stops repeats.
- **Voice**: edge-tts neural voices read the lyrics (free, no key), voice rotates; falls back to espeak-ng.
- **Music**: none. Add a YouTube Audio Library track when you upload.
- **Length**: about 90 seconds by default (intro, the rhyme sung several rounds, goodbye). Change it with the *seconds* box on Run workflow (max 170).
- **Pictures**: a new picture for every line (up to 30), busy scenes with kids, toys and animals. From Pollinations.ai, then Hugging Face, then locally drawn cartoon scenes with bouncing kids, toys and animals.
- **Video**: full HD 1080x1920, smooth zoom and pan, crossfades, pop-in sing-along karaoke captions, high-quality encode.

## Setup (once)
1. Create a **private** GitHub repo and push this folder.
2. Repo → **Settings → Actions → General → Workflow permissions** → choose **Read and write** (so it can save `state.json`).

## Get a video
1. Repo → **Actions → Daily rhyme Short → Run workflow** (optionally type a rhyme id, e.g. `humpty-dumpty`). It also runs by itself daily.
2. Open the finished run → **Artifacts → twinkle-tots-video** → download the zip (kept 30 days).
3. Inside: the `.mp4`, a cover picture, and `metadata.txt` with title, description, tags.

## When uploading in YouTube
- Paste title, description, tags from `metadata.txt`.
- Audience: **Yes, it's made for kids**. Altered or synthetic content: **Yes** (AI voice and pictures).
- Add music from the Audio Library in the editor and keep it low so the voice stays clear.

## Run locally (optional)
```
sudo apt install ffmpeg espeak-ng fonts-noto-color-emoji
pip install -r requirements.txt
python -m tots.main            # video lands in out/
```

## Optional: automatic upload
Not needed. If you ever want it, add repo secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` (Google Cloud project with YouTube Data API v3 + OAuth Desktop client; run `get_refresh_token.py client_secret.json` once). With those set, each run uploads as **private** (Made for kids, AI disclosure on). Without them it only makes the video.

## Notes
- **Monetization risk**: YouTube's *inauthentic content* policy (mass-produced/repetitive AI slideshows) can block YPP approval, and made-for-kids videos have no comments and lower ad rates. Hand-picking which videos to post and adding your own touches helps.
- **Better pictures**: if the run summary says the picture service refused, add one free token as a repo secret (Settings → Secrets and variables → Actions):
  - `POLLINATIONS_TOKEN`: sign up free at enter.pollinations.ai and create a key, or
  - `HF_TOKEN`: free Hugging Face account → Settings → Access Tokens → new token (Read; tick "Make calls to Inference Providers").
  Without either, the video uses the locally drawn cartoon scenes.
- Change schedule: `cron` in `.github/workflows/daily.yml` (UTC; `30 3` = 09:00 IST).
- Add rhymes: append to `content/rhymes.json`.

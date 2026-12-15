# Twinkle Tots TV – daily rhyme Shorts (free, GitHub Actions)

Every day at 09:00 IST (or whenever you press **Run workflow**) GitHub Actions makes one 9:16 Short. You download it and upload it yourself.

- **Song**: alternates 34 classic public-domain rhymes (`content/rhymes.json`) with original learning songs from templates (colours, counting, animal sounds, shapes, fruits, vehicles, phonics). `state.json` stops repeats.
- **Voice**: edge-tts neural voices read the lyrics (free, no key), voice rotates; falls back to espeak-ng.
- **Music**: none. Add a YouTube Audio Library track when you upload.
- **Pictures**: Pollinations.ai (free, no key), art style rotates; falls back to locally drawn cartoon scenes.
- **Video**: ffmpeg slow zoom/pan, crossfades, big sing-along karaoke captions, title card.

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
- If images get rate-limited, add a free `POLLINATIONS_TOKEN` secret from pollinations.ai.
- Change schedule: `cron` in `.github/workflows/daily.yml` (UTC; `30 3` = 09:00 IST).
- Add rhymes: append to `content/rhymes.json`.

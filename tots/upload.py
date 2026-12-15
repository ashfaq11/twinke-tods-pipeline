"""YouTube Data API v3 upload (OAuth refresh token from env vars).

Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
Quota: one videos.insert costs 1,600 of the default 10,000 units/day, so one a day is safe.
"""
import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def client():
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        token_uri="https://oauth2.googleapis.com/token", scopes=SCOPES)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload(path, meta, privacy="public"):
    body = {
        "snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                    "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en"},  # 27 = Education
        "status": {"privacyStatus": privacy,
                   "selfDeclaredMadeForKids": True,   # audience: Made for kids
                   "containsSyntheticMedia": True,    # altered/synthetic content disclosure (AI voice/images)
                   "embeddable": True, "license": "youtube"},
    }
    req = client().videos().insert(part="snippet,status", body=body,
                                   media_body=MediaFileUpload(path, mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return resp["id"]

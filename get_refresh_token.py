"""Run once on your own computer to get YT_REFRESH_TOKEN.

    pip install google-auth-oauthlib
    python get_refresh_token.py client_secret.json
A browser opens; sign in with the Google account that owns twinkle tots tv and pick that channel.
"""
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], ["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_CLIENT_ID     =", creds.client_id)
print("YT_CLIENT_SECRET =", creds.client_secret)
print("YT_REFRESH_TOKEN =", creds.refresh_token)

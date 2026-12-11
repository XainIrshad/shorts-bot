"""Run this ONCE on your own computer to get the YouTube refresh token.

1. pip install google-auth-oauthlib
2. Put the OAuth file you downloaded from Google Cloud next to this script as client_secret.json
3. python scripts/get_youtube_token.py
4. Log in with the Google account that owns your YouTube channel, then copy the 3 values it prints
   into GitHub -> Settings -> Secrets and variables -> Actions.
"""
import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
secret = Path(__file__).with_name("client_secret.json")
if not secret.exists():
    secret = Path("client_secret.json")

flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
info = json.loads(secret.read_text())
info = info.get("installed") or info.get("web")

print("\nAdd these 3 secrets to GitHub:\n")
print("YT_CLIENT_ID     =", info["client_id"])
print("YT_CLIENT_SECRET =", info["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)

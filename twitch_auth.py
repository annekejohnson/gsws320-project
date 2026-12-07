import os
import webbrowser
from urllib.parse import urlencode
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
REDIRECT_URI = os.getenv("TWITCH_REDIRECT_URI")

SCOPES = ["moderation:read"]

params = {
    "client_id": CLIENT_ID,
    "redirect_uri": REDIRECT_URI,
    "response_type": "code",
    "scope": " ".join(SCOPES)
}

auth_url = (
    "https://id.twitch.tv/oauth2/authorize?"
    + urlencode(params)
)

print("Open this URL to authorize your application:")
print(auth_url)

webbrowser.open(auth_url)


import requests

CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")

code = input("Enter your authorization code: ")

response = requests.post(
    "https://id.twitch.tv/oauth2/token",
    data={
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI
    },
    timeout=30
)

response.raise_for_status()

token_data = response.json()

access_token = token_data["access_token"]
refresh_token = token_data["refresh_token"]

print("Authentication successful!")
print("Access token obtained.")

with open(".env", "a") as file:
    file.write(f"\nTWITCH_ACCESS_TOKEN={access_token}")
    file.write(f"\nTWITCH_REFRESH_TOKEN={refresh_token}")
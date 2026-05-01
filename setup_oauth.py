"""
Run this ONCE to authorize your Gmail account.
It will open a browser, ask you to log in, then save token.json.
After this, the cron job will run automatically without any login prompts.

Steps to get credentials.json:
1. Go to https://console.cloud.google.com/
2. Create a new project (or pick an existing one)
3. Go to APIs & Services → Library → search "Gmail API" → Enable it
4. Go to APIs & Services → Credentials → Create Credentials → OAuth client ID
5. Choose "Desktop app" as application type → Create
6. Download the JSON file and save it as credentials.json in this folder
7. Then run: python3 setup_oauth.py
"""

from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

BASE_DIR = Path(__file__).parent
creds_path = BASE_DIR / "credentials.json"
token_path = BASE_DIR / "token.json"

if not creds_path.exists():
    print("ERROR: credentials.json not found in", BASE_DIR)
    print("Follow the steps at the top of this file to get it.")
    exit(1)

print("Opening browser for Gmail authorization...")
flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
creds = flow.run_local_server(port=0)

with open(token_path, "w") as f:
    f.write(creds.to_json())

print(f"token.json saved to {token_path}")
print("Authorization complete! You can now run follow_up.py or set up the cron job.")

# Quick test
service = build("gmail", "v1", credentials=creds)
profile = service.users().getProfile(userId="me").execute()
print(f"Logged in as: {profile['emailAddress']}")

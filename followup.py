#!/usr/bin/env python3
"""
Daily follow-up automation for the Raj Shamani outreach thread.

Logic:
- If Raj hasn't replied: send today's follow-up in the same thread
- If Raj has replied: send a notification email to yourself
- Skips if a follow-up was already sent today
"""

import os
import json
import base64
import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# --- Config ---
SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
CREDENTIALS_FILE = Path(__file__).parent / "credentials.json"
TOKEN_FILE = Path(__file__).parent / "token.json"
STATE_FILE = Path(__file__).parent / "state.json"

MY_EMAIL = "chaitanyaseema1504@gmail.com"
RAJ_EMAIL = "rajshamani29@gmail.com"
HR_EMAIL = "hr@figuringout.co"
THREAD_ID = "19ddd1cec21100c0"
SUBJECT = "Re: I Can Make Your Podcast #1 — Here's My Pitch"

# Rotating follow-up messages — each day picks the next unused one
FOLLOWUPS = [
    """\
Hi Raj,

One specific thing I can build you this week — a pre-episode brief for any upcoming guest:

→ 2 pages, AI-generated
→ Covers their key beliefs, contradictions in public statements, and career pivots
→ Surfaces 5 questions they've never been asked before
→ Ready before every recording, zero effort from your end

Happy to demo this live on a guest of your choice — pick anyone on your radar and I'll send you the output within 24 hours.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """\
Hi Raj,

Still thinking about what I could build for Figuring Out.

One thing that struck me: the biggest podcasters don't just ask better questions — they do deeper prep than anyone expects. I can automate exactly that layer.

If you're open to it, I'll run a free trial on your next episode — research the guest, prep the brief, and you decide if it's useful.

No commitment, just proof.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """\
Hi Raj,

Keeping this one line: I build AI systems that save operators 10+ hours a week.

If that's worth 15 minutes, I'm ready whenever you are.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """\
Hi Raj,

Last thing I'll say before giving you space:

I'm 16, building AI pipelines that most adults don't know exist. I joined IncuXai 4 months ago and we're already running government-level projects.

I'm not looking for a job offer — I'm looking for a shot to prove what I can do for Figuring Out in one week.

If that conversation ever makes sense, I'm at chaitanyaseema1504@gmail.com.

Chaitanya Seema""",

    """\
Hi Raj,

Quick value drop — I automated guest research for a test episode last week:

→ Pulled 3 years of interviews, books, and tweets
→ Found 2 opinion contradictions the guest had never addressed publicly
→ Generated 8 non-generic questions in under 4 minutes

This is the system I want to run for every Figuring Out episode.

Happy to share the output — just say the word.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """\
Hi Raj,

One idea: let me send you a sample pre-episode brief for a guest you already interviewed — so you can compare it to your actual prep and see if there's a gap I can fill.

Which guest should I run it on?

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """\
Hi Raj,

I've been following Figuring Out closely. The episodes where you clearly knew something surprising about the guest — those land differently.

That's the layer I want to automate. The "I did homework you didn't expect" moment, every single episode.

Still hoping for that 20-minute conversation.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",
]


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"followup_index": 0, "last_sent_date": None}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2))


def get_gmail_service():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def check_raj_replied(service):
    """Return True if Raj has sent any message in the thread."""
    thread = service.users().threads().get(userId="me", id=THREAD_ID, format="metadata").execute()
    for msg in thread.get("messages", []):
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        sender = headers.get("From", "")
        if RAJ_EMAIL in sender or "figuringout" in sender.lower():
            return True, headers.get("Subject", ""), headers.get("Date", "")
    return False, None, None


def get_last_message_id(service):
    """Get the ID of the most recent message in the thread."""
    thread = service.users().threads().get(userId="me", id=THREAD_ID, format="minimal").execute()
    messages = thread.get("messages", [])
    return messages[-1]["id"] if messages else None


def send_followup(service, body_text, last_message_id):
    """Send a reply in the existing thread."""
    msg = MIMEMultipart("alternative")
    msg["To"] = f"{RAJ_EMAIL},{HR_EMAIL}"
    msg["From"] = MY_EMAIL
    msg["Subject"] = SUBJECT
    msg["In-Reply-To"] = last_message_id
    msg["References"] = last_message_id
    msg.attach(MIMEText(body_text, "plain"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(
        userId="me",
        body={"raw": raw, "threadId": THREAD_ID}
    ).execute()
    print(f"[{datetime.date.today()}] Follow-up sent.")


def send_notification(service, reply_subject, reply_date):
    """Notify yourself that Raj replied."""
    body = f"""\
Raj Shamani replied to your pitch email!

Subject: {reply_subject}
Date: {reply_date}

Check your inbox at {MY_EMAIL} to read the reply and respond.
"""
    msg = MIMEText(body, "plain")
    msg["To"] = MY_EMAIL
    msg["From"] = MY_EMAIL
    msg["Subject"] = "Raj Shamani replied to your pitch!"

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()
    print(f"[{datetime.date.today()}] Raj replied — notification sent to {MY_EMAIL}.")


def main():
    today = str(datetime.date.today())
    state = load_state()

    service = get_gmail_service()

    raj_replied, reply_subject, reply_date = check_raj_replied(service)

    if raj_replied:
        send_notification(service, reply_subject, reply_date)
        return

    # No reply — check if we already sent a follow-up today
    if state["last_sent_date"] == today:
        print(f"[{today}] Follow-up already sent today. Skipping.")
        return

    # Pick the next follow-up message
    idx = state["followup_index"] % len(FOLLOWUPS)
    body = FOLLOWUPS[idx]

    last_msg_id = get_last_message_id(service)
    send_followup(service, body, last_msg_id)

    state["followup_index"] = idx + 1
    state["last_sent_date"] = today
    save_state(state)


if __name__ == "__main__":
    main()

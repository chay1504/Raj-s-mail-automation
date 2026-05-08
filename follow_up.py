"""
Daily follow-up bot for the Raj Shamani pitch email.

Uses IMAP (reading) + SMTP (sending) with a Gmail App Password.
Run once manually to test, then let the systemd/hook system run it daily.

Setup: add GMAIL_APP_PASSWORD=<your-app-password> to .env in this folder.
Get an app password at: https://myaccount.google.com/apppasswords
"""

import imaplib
import smtplib
import email as email_lib
import email.utils
import json
import os
import sys
from datetime import date
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
STATE_PATH = BASE_DIR / "state.json"

load_dotenv(BASE_DIR / ".env")

GMAIL_USER = "chaitanyaseema1504@gmail.com"
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
RAJ_EMAILS = ["rajshamani29@gmail.com", "hr@figuringout.co"]
ORIGINAL_SUBJECT = "I Can Make Your Podcast #1 — Here's My Pitch"
MAX_FOLLOWUPS = 14

IMAP_HOST = "imap.gmail.com"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

FOLLOWUP_MESSAGES = [
    # Follow-up 1
    """\
Hi Raj,

Just wanted to make sure my previous email didn't get buried. I reached out \
about bringing a Vibhav-level operator to your team — someone who can build \
AI pipelines, automate your podcast workflow, and help Figuring Out become \
the #1 podcast.

If the timing works, I'd love just 20 minutes of your time.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 2
    """\
Hi Raj,

Following up again — I've been sketching out a specific system for Figuring Out:

→ Before every episode: an automated pipeline that deep-researches your guest \
across their books, interviews, podcasts, and social posts — then generates \
sharp, non-obvious questions tailored to your style.

This alone could make every guest say "no one has ever asked me that."

My portfolio: https://chaitanyaseema-portfolio.netlify.app/

Still hoping for that 20-minute conversation.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 3
    """\
Hi Raj,

Third follow-up — keeping it short.

You're building toward being the #1 podcast globally. I want to help build \
the operational backbone that makes that happen — from AI-driven guest \
research to automated content distribution to a personal executive assistant \
(your own Jerry).

If there's a better person to reach on your team, happy to connect with them instead.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 4
    """\
Hi Raj,

Quick check — is this the right way to reach you, or would you prefer a \
different channel?

Happy to connect via LinkedIn, Instagram DMs, or WhatsApp if that works better.

Chaitanya Seema
+91 79899 35192""",

    # Follow-up 5
    """\
Hi Raj,

Still here — wanted to share something concrete.

I've already built a WhatsApp broadcast automation that personalizes and \
sends messages to hundreds of contacts without any manual effort. That \
exact system, applied to Figuring Out, could handle guest outreach, sponsor \
follow-ups, or community engagement — all on autopilot.

Happy to show you a live 10-minute demo. No slides, just the working thing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 6
    """\
Hi Raj,

One specific thing I can build you this week — a pre-episode brief for any \
upcoming guest:

→ 2 pages, AI-generated
→ Covers their key beliefs, contradictions in public statements, and career pivots
→ Surfaces 5 questions they've never been asked before
→ Ready before every recording, zero effort from your end

Happy to demo this live on a guest of your choice — pick anyone on your \
radar and I'll send you the output within 24 hours.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 7
    """\
Hi Raj,

I keep thinking about Figuring Out's growth trajectory — you're already \
one of the most credible voices in Indian business content.

The gap I see: most podcasts at your scale still run ops manually. \
Guest coordination, post-production checklists, sponsor tracking — \
all on WhatsApp threads and spreadsheets.

I'd like to be the person who closes that gap for you with AI systems.

Still hoping for a 20-minute conversation.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 8
    """\
Hi Raj,

One thing I noticed: your best episodes are the ones where you clearly \
know the guest deeply — you ask the question they weren't expecting.

I want to systematize that for every episode, every guest, at scale — \
so that level of depth isn't dependent on prep time but on a pipeline \
that does it automatically.

That's the system I want to build for you.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 9
    """\
Hi Raj,

I'll make this the shortest pitch possible:

I'm 16, I build AI systems, and I want to spend the next year making \
Figuring Out operationally unstoppable.

One call. 20 minutes. If you see what I see, we move forward. \
If not, you've lost nothing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 10
    """\
Hi Raj,

Last attempt for a while — I don't want to be noise in your inbox.

If the idea of a 16-year-old AI engineer building the operational layer \
for India's top podcast sounds interesting at any point, I'm here.

My portfolio: https://chaitanyaseema-portfolio.netlify.app/

Rooting for Figuring Out regardless.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 11
    """\
Hi Raj,

Coming back one more time — I built something I think you'd find useful: \
a guest research brief generator that produces a 2-page deep-dive on any \
person in under 2 minutes.

I ran it on a few of your past guests as a test. The output was sharp — \
surfaced angles I hadn't seen covered in any of your episodes.

Happy to share the outputs if you're curious.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 12
    """\
Hi Raj,

Short question: is there anyone on your team I should be talking to instead?

I've been reaching out because I genuinely believe I can save your team \
hours every week through AI automation — but if email isn't the right \
channel, point me in the right direction.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 13
    """\
Hi Raj,

I know I've followed up a lot — I'll keep this one simple.

I'm not asking for a job. I'm asking for 20 minutes to show you a \
working system that could directly improve how Figuring Out operates.

If that's a yes, reply to this email. If not, I'll stop reaching out.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # Follow-up 14 (final)
    """\
Hi Raj,

This is my last follow-up. I've reached out many times and respect \
that silence is also an answer.

If the timing ever changes, my portfolio is at \
https://chaitanyaseema-portfolio.netlify.app/ and I'm at \
chaitanyaseema1504@gmail.com.

Wishing you and the Figuring Out team continued success.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",
]


def load_state():
    if STATE_PATH.exists():
        with open(STATE_PATH) as f:
            return json.load(f)
    return {
        "followup_count": 0,
        "raj_replied": False,
        "last_run_date": None,
        "notified_reply": False,
        "original_message_id": None,
    }


def save_state(state):
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2)


def imap_connect():
    conn = imaplib.IMAP4_SSL(IMAP_HOST)
    conn.login(GMAIL_USER, GMAIL_APP_PASSWORD)
    return conn


def get_original_message_id(conn, state):
    """Find the Message-ID of the original pitch email from Sent folder."""
    if state.get("original_message_id"):
        return state["original_message_id"]

    # Try Gmail's Sent folder names
    for folder in ('"[Gmail]/Sent Mail"', "Sent", '"Sent Mail"'):
        try:
            status, _ = conn.select(folder, readonly=True)
            if status != "OK":
                continue
            _, data = conn.search(None, f'SUBJECT "{ORIGINAL_SUBJECT}"')
            ids = data[0].split()
            if not ids:
                continue
            # Take the earliest match
            _, msg_data = conn.fetch(ids[0], "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])")
            raw = msg_data[0][1].decode()
            for line in raw.splitlines():
                if line.lower().startswith("message-id:"):
                    msg_id = line.split(":", 1)[1].strip()
                    state["original_message_id"] = msg_id
                    save_state(state)
                    return msg_id
        except Exception:
            continue
    return None


def check_raj_replied(conn):
    """Return True if Raj has replied in INBOX with the matching subject."""
    conn.select("INBOX", readonly=True)
    for raj in RAJ_EMAILS:
        _, data = conn.search(
            None,
            f'FROM "{raj}" SUBJECT "Re: {ORIGINAL_SUBJECT}"',
        )
        if data[0].split():
            return True
    # Also check without "Re:" prefix in case of different subject
    for raj in RAJ_EMAILS:
        _, data = conn.search(None, f'FROM "{raj}" SUBJECT "{ORIGINAL_SUBJECT}"')
        if data[0].split():
            return True
    return False


def smtp_connect():
    server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
    server.ehlo()
    server.starttls()
    server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
    return server


def send_followup(smtp, followup_index, original_message_id):
    body = FOLLOWUP_MESSAGES[followup_index]
    msg = MIMEText(body, "plain")
    msg["From"] = GMAIL_USER
    msg["To"] = ", ".join(RAJ_EMAILS)
    msg["Subject"] = f"Re: {ORIGINAL_SUBJECT}"
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg["Message-ID"] = email.utils.make_msgid(domain="gmail.com")
    if original_message_id:
        msg["In-Reply-To"] = original_message_id
        msg["References"] = original_message_id

    smtp.sendmail(GMAIL_USER, RAJ_EMAILS, msg.as_string())
    print(f"Follow-up #{followup_index + 1} sent to {RAJ_EMAILS}.")


def send_reply_notification(smtp):
    body = """\
Hi Chaitanya,

Raj Shamani (or someone from his team) has replied to your pitch email!

Check your Gmail inbox — look for the thread:
"I Can Make Your Podcast #1 — Here's My Pitch"

Respond quickly!

— Your Mail Automation Bot"""

    msg = MIMEText(body, "plain")
    msg["From"] = GMAIL_USER
    msg["To"] = GMAIL_USER
    msg["Subject"] = "Raj Shamani replied to your email!"
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg["Message-ID"] = email.utils.make_msgid(domain="gmail.com")

    smtp.sendmail(GMAIL_USER, [GMAIL_USER], msg.as_string())
    print("Reply notification sent to you.")


def main():
    if not GMAIL_APP_PASSWORD:
        print("ERROR: GMAIL_APP_PASSWORD not set. Add it to .env file.")
        sys.exit(1)

    today = str(date.today())
    state = load_state()

    if state.get("last_run_date") == today:
        print(f"Already ran today ({today}). Skipping.")
        sys.exit(0)

    conn = imap_connect()

    try:
        raj_replied = check_raj_replied(conn)

        if raj_replied:
            print("Raj has replied!")
            if not state.get("notified_reply"):
                smtp = smtp_connect()
                try:
                    send_reply_notification(smtp)
                finally:
                    smtp.quit()
                state.update({
                    "raj_replied": True,
                    "notified_reply": True,
                    "last_run_date": today,
                })
                save_state(state)
            else:
                print("Already sent the notification. Nothing more to do.")
            return

        followup_count = state.get("followup_count", 0)
        if followup_count >= MAX_FOLLOWUPS:
            print(f"All {MAX_FOLLOWUPS} follow-ups sent. Stopping.")
            return

        original_msg_id = get_original_message_id(conn, state)
        print(f"Original Message-ID: {original_msg_id}")

        smtp = smtp_connect()
        try:
            send_followup(smtp, followup_count, original_msg_id)
        finally:
            smtp.quit()

        state["followup_count"] = followup_count + 1
        state["last_run_date"] = today
        save_state(state)

    finally:
        conn.logout()


if __name__ == "__main__":
    main()

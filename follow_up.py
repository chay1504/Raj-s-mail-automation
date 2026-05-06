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

IMAP_HOST = "imap.gmail.com"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

# Pre-written follow-up sequence (indices 0–14).
# After all 15 are used, FALLBACK_MESSAGES cycle indefinitely.
FOLLOWUP_MESSAGES = [
    # 0 — already sent May 1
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

    # 1 — already sent May 2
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

    # 2 — already sent May 3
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

    # 3 — already sent May 4
    """\
Hi Raj,

Quick check — is this the right way to reach you, or would you prefer a \
different channel?

Happy to connect via LinkedIn, Instagram DMs, or WhatsApp if that works better.

Chaitanya Seema
+91 79899 35192""",

    # 4 — already sent May 5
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

    # 5 — May 6
    """\
Hi Raj,

I built a working demo: a pipeline that takes a guest's name, pulls from \
their interviews, Twitter/X, YouTube, and books — then auto-generates a \
research brief with sharp, non-obvious talking points.

10 minutes to see it live. No slides — just the working system.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 6 — May 7
    """\
Hi Raj,

One observation from watching Figuring Out closely: the episodes that blow up \
are the ones with non-obvious questions that hit an emotional nerve.

That's hard to do consistently — unless you have a system that deep-dives \
every guest before you even enter the room.

I've built that system. It's ready to use.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 7 — May 8
    """\
Hi Raj,

Quick one: do you have someone at Figuring Out whose job is specifically AI/automation?

If not — there's an entire operational layer you're leaving on the table. \
Guest research, content repurposing, outreach follow-ups, team accountability \
— all of it can run on autopilot.

I want to build that for you.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 8 — May 9
    """\
Hi Raj,

What if I proved it before asking for anything?

Give me one upcoming episode guest's name. I'll send you a complete \
AI-generated research brief — interests, controversial takes, emotional \
stories, non-obvious questions — within 24 hours.

No pitch. Just the deliverable.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 9 — May 10
    """\
Hi Raj,

I keep coming back because the opportunity here is real.

The #1 podcast globally won't just win on talent — it'll win on the systems \
behind the talent. Andrew Huberman, Lex Fridman, Joe Rogan — they all have \
operational teams.

I want to help build Figuring Out's.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 10 — May 11
    """\
Hi Raj,

I've been thinking about what you said about wanting to be the #1 podcast in the world.

The gap between #1 in India and #1 globally isn't just audience size — it's \
operational maturity. Content velocity, distribution systems, sponsor relationships, \
guest pipeline.

These are all problems AI can solve. I want to solve them for you.

Still hoping for 10 minutes.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 11 — May 12
    """\
Hi Raj,

Shifting the ask — no meeting needed.

If you reply with any one of the following, I'll build it and send it to you free:
→ "Guest brief for [guest name]" — I'll send a full AI research brief
→ "Show me the clip pipeline" — I'll send a demo video
→ "What would you build first?" — I'll send a detailed proposal

No strings. Just want to show you what's possible.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 12 — May 13
    """\
Hi Raj,

16 years old. Already building AI systems for government-level projects.

I know it sounds like a lot. But so did Vibhav when he first pitched Sandeep.

The difference-makers don't wait for permission — they show up until someone \
pays attention.

I'm showing up.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 13 — May 14
    """\
Hi Raj,

Last angle I'll try: what's the one thing on your operations plate that you \
wish would just handle itself?

Tell me that, and I'll show you how to automate it. No charge. No commitment.

Just reply with the problem.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 14 — May 15
    """\
Hi Raj,

Two weeks of follow-ups. I'll be honest — most people would have stopped by now.

I haven't because I genuinely believe in what I can build for Figuring Out. \
The AI systems, the automation, the operational backbone — I see it clearly.

If there's ever a moment where you're curious, I'm here.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",
]

# After all 15 pre-written messages are sent, cycle through these indefinitely.
FALLBACK_MESSAGES = [
    """\
Hi Raj,

Still here, still building. Any chance for a quick conversation?

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """\
Hi Raj,

Just checking in — has anything changed on your end about building out \
AI systems for Figuring Out?

Chaitanya Seema
+91 79899 35192""",

    """\
Hi Raj,

Quick update from my side: still actively working on AI/automation systems \
and would love to bring them to Figuring Out. Is this still something you'd consider?

Chaitanya Seema
chaitanyaseema1504@gmail.com""",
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

    for folder in ('"[Gmail]/Sent Mail"', "Sent", '"Sent Mail"'):
        try:
            status, _ = conn.select(folder, readonly=True)
            if status != "OK":
                continue
            _, data = conn.search(None, f'SUBJECT "{ORIGINAL_SUBJECT}"')
            ids = data[0].split()
            if not ids:
                continue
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
    """Return True if Raj (or hr@figuringout.co) has replied in INBOX."""
    conn.select("INBOX", readonly=True)
    for raj in RAJ_EMAILS:
        _, data = conn.search(
            None,
            f'FROM "{raj}" SUBJECT "Re: {ORIGINAL_SUBJECT}"',
        )
        if data[0].split():
            return True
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


def pick_message(followup_count):
    """Return the body to send for the given follow-up number (0-indexed)."""
    if followup_count < len(FOLLOWUP_MESSAGES):
        return FOLLOWUP_MESSAGES[followup_count]
    fallback_index = (followup_count - len(FOLLOWUP_MESSAGES)) % len(FALLBACK_MESSAGES)
    return FALLBACK_MESSAGES[fallback_index]


def send_followup(smtp, followup_count, original_message_id):
    body = pick_message(followup_count)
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
    print(f"Follow-up #{followup_count + 1} sent to {RAJ_EMAILS}.")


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
                print("Already sent the reply notification. Nothing more to do.")
            return

        followup_count = state.get("followup_count", 0)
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

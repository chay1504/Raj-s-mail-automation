"""
Daily follow-up bot for the Raj Shamani pitch email.

Uses IMAP (reading) + SMTP (sending) with a Gmail App Password.
Run once manually to test, then let the cron job run it daily.

Setup: add GMAIL_APP_PASSWORD=<your-app-password> to .env in this folder.
Get an app password at: https://myaccount.google.com/apppasswords
(Requires 2-Step Verification to be enabled on your Google account.)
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
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
STATE_PATH = BASE_DIR / "state.json"

load_dotenv(BASE_DIR / ".env")

GMAIL_USER = "chaitanyaseema1504@gmail.com"
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
RAJ_EMAILS = ["rajshamani29@gmail.com", "hr@figuringout.co"]
ORIGINAL_SUBJECT = "I Can Make Your Podcast #1 — Here's My Pitch"
MAX_FOLLOWUPS = 30

IMAP_HOST = "imap.gmail.com"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

FOLLOWUP_MESSAGES = [
    # 0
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

    # 1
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

    # 2
    """\
Hi Raj,

Keeping this short.

You're building toward the #1 podcast globally. I want to help build the \
operational backbone that makes that happen — AI-driven guest research, \
automated content distribution, a personal executive assistant (your own Jerry).

If there's a better person to reach on your team, happy to connect with them instead.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 3
    """\
Hi Raj,

Quick check — is email the right channel, or would you prefer LinkedIn, \
Instagram DMs, or WhatsApp?

Happy to move wherever works best for you.

Chaitanya Seema
+91 79899 35192""",

    # 4
    """\
Hi Raj,

Something concrete: I've built a WhatsApp broadcast system that personalizes \
and sends to hundreds of contacts with zero manual effort.

Applied to Figuring Out: guest outreach, sponsor follow-ups, community \
engagement — all on autopilot.

Happy to demo it live. 10 minutes, no slides.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 5
    """\
Hi Raj,

One specific thing I can build you this week:

A pre-episode brief for any upcoming guest:
→ 2 pages, AI-generated
→ Covers their core beliefs, public contradictions, and career pivots
→ Surfaces 5 questions they've never been asked
→ Ready before every recording, zero effort from your end

Pick any guest on your radar — I'll send you the output within 24 hours.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 6
    """\
Hi Raj,

The gap I keep thinking about: most podcasts at your scale still run ops \
manually — guest coordination, post-production checklists, sponsor tracking \
— all on WhatsApp threads and spreadsheets.

I want to close that gap for you with AI systems. Still hoping for a \
20-minute conversation.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 7
    """\
Hi Raj,

Let me make this simpler — no call needed yet.

Name any upcoming guest on your radar. I'll send you a 2-page \
AI-generated pre-interview brief within 12 hours:
→ Their core beliefs and career arc
→ Contradictions in their public statements
→ 5 questions they've never been asked

If it's useful, we talk. If not, you've lost nothing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 8 — today (May 10)
    """\
Hi Raj,

One question: how much time does your team spend on post-production and \
content repurposing per episode?

I've mapped out how to automate that end-to-end with AI — and I think the \
answer would surprise you.

No call needed yet — just a curious question.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 9
    """\
Hi Raj,

I've been watching Figuring Out closely — the depth of conversations you have \
is genuinely rare in Indian podcasting.

What I'd add: a system that turns every episode's insights into automated \
newsletters, short-form clips, and LinkedIn posts — without your team lifting \
a finger after the recording.

That's one pipeline I can build and run for you.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 10
    """\
Hi Raj,

Honest question: is the bottleneck reach, production, or something else \
entirely for Figuring Out right now?

I ask because I want to build something that actually moves the needle for \
you — not just automate for the sake of it.

Even a one-line reply would help me understand where I can add real value.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 11
    """\
Hi Raj,

I've been building a guest-research pipeline specifically modelled around \
Figuring Out's format. It pulls from books, podcasts, interviews, and social \
media to surface the story behind the story — the stuff that makes guests \
open up.

I'd love to show you a live demo on any guest you're planning to feature soon.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 12
    """\
Hi Raj,

You once said something like: great operators are rare. I've been thinking \
about that.

I'm 16. I've already built WhatsApp automation systems, agentic pipelines, \
and government-project workflows at IncuXai. I'm not here to learn on your \
time — I'm here to deliver from day one.

If rarity matters, I'd love a chance to prove it.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 13
    """\
Hi Raj,

Two things I can have running for Figuring Out within a week of starting:

1. Automated guest brief — deep-researched, 2 pages, ready before every episode
2. Post-episode content engine — clips, newsletter draft, and social posts \
generated automatically

No extra headcount needed. Just AI systems working in the background.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 14
    """\
Hi Raj,

I'll keep this brief.

I've sent quite a few emails now. The persistence isn't desperation — it's \
the same drive I'd bring to building systems for Figuring Out every day.

If there's ever a good time to connect, I'm here.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 15
    """\
Hi Raj,

Shifting angle: what if I worked on a trial project for free?

Pick one thing — a guest brief, a content pipeline, an automation tool — \
and I'll build it and deliver it within 48 hours. No commitment from your side.

If it's useful, we discuss next steps. If not, you've lost nothing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 16
    """\
Hi Raj,

Something I've been thinking about: the ROI of podcast automation.

If your team spends 5 hours per episode on research + distribution, \
that's 240+ hours a year. AI pipelines can cut that to under 30 minutes.

That's time Raj Shamani can spend on the things only Raj Shamani can do.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 17
    """\
Hi Raj,

I've been refining my pitch based on everything I've observed about Figuring Out.

Here's my sharpest version: I'm not asking to be an employee. I'm asking to be \
an AI-powered extension of your team — one that works 24/7, costs less than a \
junior hire, and delivers senior-level output from day one.

Still just asking for 20 minutes.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 18
    """\
Hi Raj,

Quick thought: what if the bottleneck to Figuring Out becoming the #1 global \
podcast isn't content quality — it's operational leverage?

I can build that leverage. AI pipelines that turn 10 hours of work into 1.

If that resonates, I'd love to show you exactly how.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 19
    """\
Hi Raj,

I want to be transparent: I've been sending daily follow-ups because I \
genuinely believe in what I can build for you — and I don't give up easily \
on things I believe in.

That's also the exact quality you'd want in someone building your AI systems.

Whenever you're ready, I'm here.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 20
    """\
Hi Raj,

One last concrete offer before I give your inbox a break:

Send me the name of your next guest. I'll deliver a fully AI-researched \
pre-interview brief — their journey, key beliefs, blind spots, and 5 \
questions no interviewer has ever asked them — within 24 hours.

Free. No strings. Just proof.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 21
    """\
Hi Raj,

Checking in — is there anyone else on the Figuring Out team I should be \
talking to about AI and automation?

Happy to reach out to the right person directly so I'm not adding noise \
to your inbox.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 22
    """\
Hi Raj,

I've been quietly building out the systems I described — refining the \
guest research pipeline, the content automation engine, and the ops toolkit.

When you're ready to see what's possible, just say the word.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 23
    """\
Hi Raj,

Keeping it simple: I'd love to contribute to Figuring Out in any capacity — \
even a small, well-defined project to start.

If there's a specific problem your team is running into right now, I'd like \
a shot at solving it.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 24
    """\
Hi Raj,

I'll close the loop here and stop filling your inbox.

My offer stands: if you ever want an AI Generalist who can build real systems \
for Figuring Out — not just talk about AI — I'm a message away.

Wishing you continued success with the podcast.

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
    conn.select("INBOX", readonly=True)
    for raj in RAJ_EMAILS:
        _, data = conn.search(None, f'FROM "{raj}" SUBJECT "Re: {ORIGINAL_SUBJECT}"')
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

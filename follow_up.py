"""
Daily follow-up bot for the Raj Shamani pitch email.

Uses IMAP (reading) + SMTP (sending) with a Gmail App Password.
Run once manually to test, then let the cron job run it daily via run_daily.sh.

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

FOLLOWUP_MESSAGES = [
    # 1
    """Hi Raj,

Just wanted to make sure my previous email didn't get buried. I reached out about bringing a Vibhav-level operator to your team — someone who can build AI pipelines, automate your podcast workflow, and help Figuring Out become the #1 podcast.

If the timing works, I'd love just 20 minutes of your time.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 2
    """Hi Raj,

Following up again — I've been sketching out a specific system for Figuring Out:

→ Before every episode: an automated pipeline that deep-researches your guest across their books, interviews, podcasts, and social posts — then generates sharp, non-obvious questions tailored to your style.

This alone could make every guest say "no one has ever asked me that."

My portfolio: https://chaitanyaseema-portfolio.netlify.app/

Still hoping for that 20-minute conversation.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 3
    """Hi Raj,

Third follow-up — keeping it short.

You're building toward being the #1 podcast globally. I want to help build the operational backbone that makes that happen — from AI-driven guest research to automated content distribution to a personal executive assistant (your own Jerry).

If there's a better person to reach on your team, happy to connect with them instead.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 4
    """Hi Raj,

Quick check — is this the right way to reach you, or would you prefer a different channel?

Happy to connect via LinkedIn, Instagram DMs, or WhatsApp if that works better.

Chaitanya Seema
+91 79899 35192""",

    # 5
    """Hi Raj,

Still here — wanted to share something concrete.

I've already built a WhatsApp broadcast automation that personalizes and sends messages to hundreds of contacts without any manual effort. That exact system, applied to Figuring Out, could handle guest outreach, sponsor follow-ups, or community engagement — all on autopilot.

Happy to show you a live 10-minute demo. No slides, just the working thing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 6
    """Hi Raj,

One specific thing I can build you this week — a pre-episode brief for any upcoming guest:

→ 2 pages, AI-generated
→ Covers their key beliefs, contradictions in public statements, and career pivots
→ Surfaces 5 questions they've never been asked before
→ Ready before every recording, zero effort from your end

Happy to demo this live on a guest of your choice — pick anyone on your radar and I'll send you the output within 24 hours.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 7
    """Hi Raj,

I keep thinking about Figuring Out's growth trajectory — you're already one of the most credible voices in Indian business content.

The gap I see: most podcasts at your scale still run ops manually. Guest coordination, post-production checklists, sponsor tracking — all on WhatsApp threads and spreadsheets.

I'd like to be the person who closes that gap for you with AI systems.

Still hoping for a 20-minute conversation.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 8
    """Hi Raj,

Let me make this simpler — no call needed yet.

Name any upcoming guest on your radar. I'll send you a 2-page AI-generated pre-interview brief within 12 hours:
→ Their core beliefs and public contradictions
→ 5 questions they've never been asked before
→ 3 clip-worthy angles that could go viral

Zero cost, zero commitment. Just a name.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 9
    """Hi Raj,

One episode of Figuring Out could automatically become 10+ pieces of content:

→ Full transcript → newsletter draft
→ Best 60-second clips → auto-extracted and captioned
→ Key quotes → 5 LinkedIn/Twitter posts, ready to schedule
→ Guest summary → SEO article draft

I've built parts of this already. The full pipeline for Figuring Out could be live in a week.

Worth exploring?

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 10
    """Hi Raj,

Most top podcasts globally are starting to build AI infrastructure behind the scenes — faster production, smarter guest prep, automated distribution.

The ones that don't will start to feel the gap within 12–18 months.

Figuring Out is already ahead in content. I want to make sure it stays ahead in operations too.

I can be the person who builds that edge for you.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 11
    """Hi Raj,

Different offer this time — let me work for free for one episode.

Pick an upcoming guest. I'll run the full AI pipeline:
→ Pre-episode research brief
→ Question bank tailored to your interview style
→ Post-episode: clips identified, show notes drafted, social posts written

If it adds value, we talk. If not, you've spent nothing and got a free episode of work done.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 12
    """Hi Raj,

Genuine question — what's the most time-consuming part of running Figuring Out right now?

Guest coordination? Post-production? Content distribution? Social media?

I ask because I've built systems to automate each of those, and I want to solve the actual pain point rather than pitch something generic.

Even a one-line answer would help me understand where I can add the most value.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 13
    """Hi Raj,

A rough estimate of hours that could be saved per episode with AI automation:

→ Guest research: 3–4 hours → 15 minutes
→ Show notes + transcript: 2 hours → automated
→ Social content creation: 1–2 hours → automated
→ Sponsor/guest follow-up tracking: ongoing manual → zero

That's roughly 6–8 hours per episode freed up — for your team or for yourself.

I'd like to build those systems for Figuring Out.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 14
    """Hi Raj,

You've talked about Jerry — Vibhav's AI assistant that handles nightly check-ins, tracks follow-ups, and keeps the whole operation accountable.

I want to build your version of Jerry — one that:
→ Sends your team a nightly summary of what got done and what's pending
→ Flags dropped balls before they become problems
→ Keeps guest, sponsor, and episode timelines in sync — automatically

This is something I can have running within a week of starting.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 15
    """Hi Raj,

I've sent a lot of follow-ups. I know that.

The smallest possible yes I'm asking for: reply with one word — the name of any upcoming guest, or just "interested" — and I'll take it from there.

I'll build the pre-episode brief, send it to you, and let the work speak for itself.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 16
    """Hi Raj,

Quick thought on a system I haven't mentioned yet — Figuring Out's newsletter and community:

→ Every episode auto-generates a newsletter draft with key insights, quotes, and a CTA
→ Community Q&A from listeners gets surfaced and answered with AI-assisted responses
→ The whole cycle — episode to newsletter to community — runs with minimal manual effort

I've designed the architecture for this. Happy to walk through it in 10 minutes.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 17
    """Hi Raj,

One thing that tends to get messy at your scale: sponsor relationships.

Which brands reached out, who followed up, what deliverables are due, which integrations are live — all tracked manually.

I can build an automated sponsor CRM pipeline:
→ Tracks every inbound inquiry
→ Sends follow-ups automatically
→ Flags upcoming deliverable deadlines
→ Generates performance summaries for sponsors

Happy to show you a prototype.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 18
    """Hi Raj,

Here's something that could save your team 10+ hours a month — a batch content planning system:

→ Input your recording schedule for the next 4 weeks
→ AI generates research briefs, question banks, and social calendars for all episodes in one shot
→ Team reviews and approves; everything queues up automatically

You'd go into every recording week fully prepared with zero scramble.

Worth a 15-minute call?

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 19
    """Hi Raj,

I've been reaching out for a while now and I don't want to become noise in your inbox.

So I'll keep this simple: my offer stands — whenever you're ready to explore AI systems for Figuring Out, I'm here. One reply is all it takes.

Until then, wishing you and the team continued momentum.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",
]

MAX_FOLLOWUPS = len(FOLLOWUP_MESSAGES)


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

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
MAX_FOLLOWUPS = 30

IMAP_HOST = "imap.gmail.com"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

# Messages 0-9: already sent manually (Apr 30 – May 15).
# Messages 10+: used by the automated script going forward.
FOLLOWUP_MESSAGES = [
    # 0 – May 1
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

    # 1 – May 2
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

    # 2 – May 3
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

    # 3 – May 4
    """\
Hi Raj,

Quick check — is this the right way to reach you, or would you prefer a \
different channel?

Happy to connect via LinkedIn, Instagram DMs, or WhatsApp if that works better.

Chaitanya Seema
+91 79899 35192""",

    # 4 – May 5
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

    # 5 – May 7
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

    # 6 – May 8
    """\
Hi Raj,

I keep thinking about Figuring Out's growth trajectory — you're already one \
of the most credible voices in Indian business content.

The gap I see: most podcasts at your scale still run ops manually. Guest \
coordination, post-production checklists, sponsor tracking — all on \
WhatsApp threads and spreadsheets.

I'd like to be the person who closes that gap for you with AI systems.

Still hoping for a 20-minute conversation.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 7 – May 11
    """\
Hi Raj,

Let me make this simpler — no call needed yet.

Name any upcoming guest on your radar. I'll send you a 2-page AI-generated \
pre-interview brief within 12 hours:
→ Their core beliefs and public contradictions
→ 5 questions they've never been asked before
→ 3 clip-worthy angles that could go viral

Zero cost, zero commitment. Just a name.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 8 – May 14
    """\
Hi Raj,

Quick question: how many hours does your team spend per episode on \
research, post-production, and distribution?

Most podcast teams at your scale spend 20-40 hours per episode on manual \
work I can cut down to under 2 — research pipelines, auto-clipping, sponsor \
tracking, newsletter drafts, all automated.

That's time back for the conversations that actually matter.

Even a "not interested" helps — but if there's any chance you see the \
value, I'd love 20 minutes.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 9 – May 15
    """\
Hi Raj,

I've been mapping out how the top global podcasts (Lex Fridman, Tim \
Ferriss, Huberman) actually run their operations — and the gap vs. Figuring \
Out isn't content quality. You're competing. It's automation depth.

Their teams run AI pipelines for research, auto-clipping, and distribution. \
That's the edge. I can build that exact stack for Figuring Out — not \
eventually, right now.

Still just asking for 20 minutes.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 10 – May 16 (first automated follow-up)
    """\
Hi Raj,

I know this is my 11th message — and I'll be honest, that's not normal.

But I've been watching what you're building with Figuring Out and I \
genuinely see a gap I can close: the operational layer. Research, \
distribution, content repurposing — all running on manual effort when it \
doesn't have to.

I'm not asking for a commitment. Just one reply — even a "not the right \
time" helps more than silence.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 11
    """\
Hi Raj,

One concrete number: the average Indian podcast spends 35+ hours per \
episode on production. Top global shows that have adopted AI ops spend \
under 8.

I can get Figuring Out to under 8 — starting with guest research, \
auto-clipping, and newsletter drafts on autopilot.

That's 27 hours back per episode. Every episode. Forever.

Still here if you want to talk.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 12
    """\
Hi Raj,

Different angle today — I want to build in public with you.

Let me pick your last 3 episodes, run my AI research pipeline on each \
guest, and post the output (what I would have sent you before each \
recording). No pitch, no ask — just proof of what this looks like in \
practice.

If you see value in it, we talk. If not, it's still useful content.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 13
    """\
Hi Raj,

Short one today.

I've been building AI systems for 2 years. I'm 16. I've shipped real \
projects for a startup executing government contracts. And I'm spending \
my mornings emailing you because I genuinely believe this is where I can \
do my best work.

That level of conviction is rare. I hope it counts for something.

20 minutes. That's all I'm asking.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 14
    """\
Hi Raj,

What if I just built something for you this week — no ask, no call?

I'll take your most recent episode, run the full AI pipeline on it, and \
send you:
→ A post-production brief with viral clip timestamps
→ A newsletter draft
→ 5 social media hooks

You keep it, use it, share feedback if you want. Zero obligation.

Let me show, not tell.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 15
    """\
Hi Raj,

I've thought about why you might not be replying:

→ Too many emails from strangers — fair.
→ Team handles hiring — if so, who should I contact?
→ Not the right time — understood, I'll note a date to follow up later.
→ Not interested — one word back and I'll stop completely.

Any of these is fine. Just helps me know where things stand.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 16
    """\
Hi Raj,

I built a mock pre-episode brief this week — using your interview with \
Nikhil Kamath as the template.

The AI pipeline surfaced 3 angles from his writing that most interviewers \
miss. Things he's said publicly but never been directly challenged on.

Happy to send you the full output — no strings attached. Just reply "send \
it" and it's yours.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 17
    """\
Hi Raj,

I'm going to keep showing up until one of two things happens: you reply, \
or you tell me to stop.

Not because I'm reckless — because I've seen what Figuring Out is building \
and I want to be part of it. That kind of conviction either earns a \
conversation or earns a "no." Either way, I can work with it.

Still here.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 18
    """\
Hi Raj,

A different question today: what's the one thing in your production \
workflow that slows you down the most?

Guest research? Post-production? Distribution? Sponsor coordination?

I'm not pitching — I'm genuinely curious where the friction is. Because \
wherever it is, I've probably already thought about how to automate it.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 19
    """\
Hi Raj,

Two things I'd want you to know if this is the last email you read from me:

1. I built a WhatsApp bulk automation system from scratch at 16 that \
handles personalized outreach at scale. It works.

2. I want Figuring Out to be the #1 podcast in the world as badly as you \
do — maybe more, because I don't have it yet and you're already close.

If that's ever worth 20 minutes, I'll be here.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 20
    """\
Hi Raj,

Last message for a while — I'll give you some space.

My offer stands: I can build the AI operations stack for Figuring Out that \
lets your team focus entirely on what matters — great conversations and \
great guests.

When the timing is right, my contact is below.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192
Portfolio: https://chaitanyaseema-portfolio.netlify.app/""",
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

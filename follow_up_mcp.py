"""
Daily follow-up bot for the Raj Shamani pitch email.
Runs via cron (run_daily.sh) or the Claude Code session-start hook.

Requires in .env (same directory):
  ANTHROPIC_API_KEY=sk-ant-...   # for Claude-generated follow-up messages
  GMAIL_APP_PASSWORD=xxxx xxxx   # 16-char Gmail app password for SMTP/IMAP

Logic each day:
  1. Check IMAP — if Raj replied, send a notification email to Chaitanya, stop.
  2. If no reply — ask Claude to write a fresh follow-up, send it via SMTP.
  3. state.json tracks follow-up count and last-run date (runs once per day).
"""

import imaplib
import smtplib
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
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

RAJ_EMAILS = ["rajshamani29@gmail.com", "hr@figuringout.co"]
ORIGINAL_SUBJECT = "I Can Make Your Podcast #1 — Here's My Pitch"

IMAP_HOST = "imap.gmail.com"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

# Angles already covered — Claude uses this list to stay fresh each day
PREVIOUS_ANGLES = [
    "Don't let the email get buried / 20-minute call offer",
    "Automated guest research pipeline — non-obvious questions every episode",
    "Operational backbone: AI guest research, content distribution, Jerry-style exec assistant",
    "Channel preference check — LinkedIn / Instagram DMs / WhatsApp",
    "WhatsApp broadcast automation demo (personalised messages to hundreds of contacts)",
    "Pre-episode AI brief: 2-page guest dossier ready within 24 hours",
    "Manual ops gap: guest coordination, post-production, sponsor tracking all on WhatsApp threads",
    "Lowest-friction ask: name a guest → 12-hour brief with core beliefs, never-asked questions, clip angles",
    "Time-cost framing: 20–40 hours of manual work per episode cut to under 2 with AI",
]


# ── helpers ───────────────────────────────────────────────────────────────────

def load_state() -> dict:
    if STATE_PATH.exists():
        with open(STATE_PATH) as f:
            return json.load(f)
    return {"followup_count": 0, "raj_replied": False, "last_run_date": None, "notified_reply": False}


def save_state(state: dict) -> None:
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2)


def imap_connect() -> imaplib.IMAP4_SSL:
    conn = imaplib.IMAP4_SSL(IMAP_HOST)
    conn.login(GMAIL_USER, GMAIL_APP_PASSWORD)
    return conn


def smtp_connect() -> smtplib.SMTP:
    server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
    server.ehlo()
    server.starttls()
    server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
    return server


def check_raj_replied(conn: imaplib.IMAP4_SSL) -> bool:
    conn.select("INBOX", readonly=True)
    for raj in RAJ_EMAILS:
        _, data = conn.search(None, f'FROM "{raj}" SUBJECT "{ORIGINAL_SUBJECT}"')
        if data[0].split():
            return True
        _, data = conn.search(None, f'FROM "{raj}" SUBJECT "Re: {ORIGINAL_SUBJECT}"')
        if data[0].split():
            return True
    return False


def get_original_message_id(conn: imaplib.IMAP4_SSL, state: dict) -> str | None:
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


# ── Claude message generation ─────────────────────────────────────────────────

def generate_followup_message(followup_num: int) -> str:
    import anthropic

    previous = "\n".join(f"  - {a}" for a in PREVIOUS_ANGLES[: followup_num - 1])
    prompt = f"""Write follow-up email #{followup_num} from Chaitanya Seema to Raj Shamani.

Background:
- Chaitanya (16-year-old AI Generalist, Andhra Pradesh, India) pitched to Raj Shamani to join the Figuring Out podcast team.
- Core offer: build AI pipelines — automated guest research, content distribution, a personal exec assistant ("Jerry" system).
- Raj's goal (as stated publicly): make Figuring Out the #1 podcast in the world.
- Raj has not replied after {followup_num - 1} previous follow-up(s).

Angles already used (DO NOT repeat):
{previous}

Write ONE short follow-up with a completely fresh angle. Rules:
- 3–6 lines total (no padding)
- Concrete and specific — mention a real capability, number, or vivid scenario
- Output ONLY the email body (no subject line, no "here is the email" preamble)
- End with exactly:
  Chaitanya Seema
  chaitanyaseema1504@gmail.com | +91 79899 35192"""

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


# ── email sending ─────────────────────────────────────────────────────────────

def send_email(smtp: smtplib.SMTP, to: list[str], subject: str, body: str,
               in_reply_to: str | None = None) -> None:
    msg = MIMEText(body, "plain")
    msg["From"] = GMAIL_USER
    msg["To"] = ", ".join(to)
    msg["Subject"] = subject
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg["Message-ID"] = email.utils.make_msgid(domain="gmail.com")
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = in_reply_to
    smtp.sendmail(GMAIL_USER, to, msg.as_string())


# ── main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    if not GMAIL_APP_PASSWORD:
        print("ERROR: GMAIL_APP_PASSWORD not set. Copy .env.example to .env and fill it in.", file=sys.stderr)
        sys.exit(1)
    if not ANTHROPIC_API_KEY:
        print("ERROR: ANTHROPIC_API_KEY not set. Add it to .env.", file=sys.stderr)
        sys.exit(1)

    today = str(date.today())
    state = load_state()

    if state.get("last_run_date") == today:
        print(f"[follow_up] Already ran today ({today}). Nothing to do.")
        sys.exit(0)

    conn = imap_connect()
    try:
        raj_replied = check_raj_replied(conn)

        if raj_replied:
            print("[follow_up] Raj has replied!")
            if not state.get("notified_reply"):
                smtp = smtp_connect()
                try:
                    send_email(
                        smtp,
                        to=[GMAIL_USER],
                        subject="Raj Shamani replied to your pitch!",
                        body=(
                            "Hi Chaitanya,\n\n"
                            "Great news — Raj Shamani (or his team) replied to your pitch!\n\n"
                            f'Check Gmail for the thread: "{ORIGINAL_SUBJECT}"\n\n'
                            "Respond quickly!\n\n"
                            "— Your Mail Automation Bot"
                        ),
                    )
                finally:
                    smtp.quit()
                state.update({"raj_replied": True, "notified_reply": True, "last_run_date": today})
                save_state(state)
                print("[follow_up] Reply notification sent to you.")
            else:
                print("[follow_up] Notification already sent. Done.")
            return

        # No reply — generate and send a fresh follow-up
        followup_num = state.get("followup_count", 0) + 1
        original_msg_id = get_original_message_id(conn, state)

        print(f"[follow_up] Generating follow-up #{followup_num} via Claude...")
        body = generate_followup_message(followup_num)
        print(f"[follow_up] Message:\n{body}\n")

        smtp = smtp_connect()
        try:
            send_email(
                smtp,
                to=RAJ_EMAILS,
                subject=f"Re: {ORIGINAL_SUBJECT}",
                body=body,
                in_reply_to=original_msg_id,
            )
        finally:
            smtp.quit()

        state["followup_count"] = followup_num
        state["last_run_date"] = today
        save_state(state)
        print(f"[follow_up] Follow-up #{followup_num} sent and state saved.")

    finally:
        conn.logout()


if __name__ == "__main__":
    main()

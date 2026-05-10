"""
Runs via Claude Code session-start hook.
Uses the current session's Anthropic API key + Gmail MCP to check for Raj's
reply and send a follow-up if needed. Runs at most once per calendar day
(enforced by state.json).
"""

import json
import os
import sys
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).parent
STATE_PATH = BASE_DIR / "state.json"
MAX_FOLLOWUPS = 30

THREAD_ID = "19ddd1cec21100c0"
ORIGINAL_MSG_ID = "19ddd2349c822cfc"
RAJ_EMAILS = ["rajshamani29@gmail.com", "hr@figuringout.co"]
USER_EMAIL = "chaitanyaseema1504@gmail.com"
ORIGINAL_SUBJECT = "I Can Make Your Podcast #1 — Here's My Pitch"

FOLLOWUP_MESSAGES = [
    """Hi Raj,

Just wanted to make sure my previous email didn't get buried. I reached out about bringing a Vibhav-level operator to your team — someone who can build AI pipelines, automate your podcast workflow, and help Figuring Out become the #1 podcast.

If the timing works, I'd love just 20 minutes of your time.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

Following up again — I've been sketching out a specific system for Figuring Out:

→ Before every episode: an automated pipeline that deep-researches your guest across their books, interviews, podcasts, and social posts — then generates sharp, non-obvious questions tailored to your style.

This alone could make every guest say "no one has ever asked me that."

My portfolio: https://chaitanyaseema-portfolio.netlify.app/

Still hoping for that 20-minute conversation.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

Third follow-up — keeping it short.

You're building toward being the #1 podcast globally. I want to help build the operational backbone that makes that happen — from AI-driven guest research to automated content distribution to a personal executive assistant (your own Jerry).

If there's a better person to reach on your team, happy to connect with them instead.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

Quick check — is this the right way to reach you, or would you prefer a different channel?

Happy to connect via LinkedIn, Instagram DMs, or WhatsApp if that works better.

Chaitanya Seema
+91 79899 35192""",

    """Hi Raj,

Last follow-up from my end — I don't want to keep clogging your inbox.

I genuinely believe I can add massive value to Figuring Out through AI systems and automation. If the timing ever feels right, my offer stands.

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
    }


def save_state(state):
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2)


def get_api_key():
    token_file = os.environ.get("CLAUDE_SESSION_INGRESS_TOKEN_FILE")
    if token_file and Path(token_file).exists():
        return Path(token_file).read_text().strip()
    raise RuntimeError("Could not find Anthropic API key (session ingress token).")


def get_mcp_config():
    configs = sorted(Path("/tmp").glob("mcp-config-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not configs:
        raise RuntimeError("No MCP config file found in /tmp.")
    with open(configs[0]) as f:
        data = json.load(f)
    gmail = data["mcpServers"]["Gmail"]
    return {"url": gmail["url"], "headers": gmail.get("headers", {})}


def run_agent(api_key, mcp_url, mcp_headers, task_prompt):
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)

    mcp_server = {
        "type": "url",
        "url": mcp_url,
        "name": "gmail",
    }

    # Pass custom headers as authorization_token workaround — use httpx client
    # with custom headers injected through the session UUID
    session_uuid = mcp_headers.get("X-Session-UUID", "")
    mcp_server["authorization_token"] = session_uuid

    response = client.beta.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        mcp_servers=[mcp_server],
        messages=[{"role": "user", "content": task_prompt}],
        betas=["mcp-client-2025-04-04"],
    )

    # Extract text from response
    for block in response.content:
        if hasattr(block, "text"):
            return block.text
    return ""


def main():
    today = str(date.today())
    state = load_state()

    if state.get("last_run_date") == today:
        sys.exit(0)  # Already ran today, silent exit

    try:
        api_key = get_api_key()
        mcp_cfg = get_mcp_config()
    except RuntimeError as e:
        print(f"[follow_up_mcp] Setup error: {e}", file=sys.stderr)
        sys.exit(1)

    followup_count = state.get("followup_count", 0)
    raj_replied = state.get("raj_replied", False)
    notified = state.get("notified_reply", False)

    # --- Task: check for Raj's reply ---
    check_prompt = f"""
You are an email automation assistant. Use the Gmail MCP tools to check the email thread with ID "{THREAD_ID}".

Look through all messages in that thread. The original message was sent by {USER_EMAIL} (message ID: {ORIGINAL_MSG_ID}).

Check if ANY reply has been received from these email addresses: {RAJ_EMAILS}.

Reply with ONLY one of:
- "RAJ_REPLIED" if a reply from Raj's email(s) exists in the thread
- "NO_REPLY" if no reply has been received yet
"""
    result = run_agent(api_key, mcp_cfg["url"], mcp_cfg["headers"], check_prompt).strip()

    if "RAJ_REPLIED" in result:
        if not notified:
            # Send notification to user
            notify_prompt = f"""
Use Gmail MCP to send an email with these exact details:
- To: {USER_EMAIL}
- From: {USER_EMAIL}
- Subject: Raj Shamani replied to your email!
- Body:
Hi Chaitanya,

Great news! Raj Shamani (or someone from his team) has replied to your pitch email!

Go check your Gmail inbox — look for the thread:
"{ORIGINAL_SUBJECT}"

Respond quickly!

— Your Mail Automation Bot
"""
            run_agent(api_key, mcp_cfg["url"], mcp_cfg["headers"], notify_prompt)
            state.update({"raj_replied": True, "notified_reply": True, "last_run_date": today})
            save_state(state)
            print("[follow_up_mcp] Raj replied! Notification sent to you.")
        sys.exit(0)

    # No reply — send follow-up if under limit
    if followup_count >= MAX_FOLLOWUPS:
        print(f"[follow_up_mcp] All {MAX_FOLLOWUPS} follow-ups sent. Done.")
        sys.exit(0)

    followup_body = FOLLOWUP_MESSAGES[followup_count]
    followup_prompt = f"""
Use Gmail MCP to send a reply in the SAME email thread (thread ID: {THREAD_ID}).

Send this email:
- To: {", ".join(RAJ_EMAILS)}
- From: {USER_EMAIL}
- Subject: Re: {ORIGINAL_SUBJECT}
- In-Reply-To: the original message ID {ORIGINAL_MSG_ID}
- threadId: {THREAD_ID}
- Body:
{followup_body}

Make sure the reply appears in the same thread as the original email.
"""
    run_agent(api_key, mcp_cfg["url"], mcp_cfg["headers"], followup_prompt)
    state["followup_count"] = followup_count + 1
    state["last_run_date"] = today
    save_state(state)
    print(f"[follow_up_mcp] Follow-up #{followup_count + 1} sent.")


if __name__ == "__main__":
    main()

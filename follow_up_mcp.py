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
MAX_FOLLOWUPS = 14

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

Still here — wanted to share something concrete.

I've already built a WhatsApp broadcast automation that personalizes and sends messages to hundreds of contacts without any manual effort. That exact system, applied to Figuring Out, could handle guest outreach, sponsor follow-ups, or community engagement — all on autopilot.

Happy to show you a live 10-minute demo. No slides, just the working thing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

One specific thing I can build you this week — a pre-episode brief for any upcoming guest:

→ 2 pages, AI-generated
→ Covers their key beliefs, contradictions in public statements, and career pivots
→ Surfaces 5 questions they've never been asked before
→ Ready before every recording, zero effort from your end

Happy to demo this live on a guest of your choice — pick anyone on your radar and I'll send you the output within 24 hours.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

I keep thinking about Figuring Out's growth trajectory — you're already one of the most credible voices in Indian business content.

The gap I see: most podcasts at your scale still run ops manually. Guest coordination, post-production checklists, sponsor tracking — all on WhatsApp threads and spreadsheets.

I'd like to be the person who closes that gap for you with AI systems.

Still hoping for a 20-minute conversation.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

One thing I noticed: your best episodes are the ones where you clearly know the guest deeply — you ask the question they weren't expecting.

I want to systematize that for every episode, every guest, at scale — so that level of depth isn't dependent on prep time but on a pipeline that does it automatically.

That's the system I want to build for you.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

I'll make this the shortest pitch possible:

I'm 16, I build AI systems, and I want to spend the next year making Figuring Out operationally unstoppable.

One call. 20 minutes. If you see what I see, we move forward. If not, you've lost nothing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

Last attempt for a while — I don't want to be noise in your inbox.

If the idea of a 16-year-old AI engineer building the operational layer for India's top podcast sounds interesting at any point, I'm here.

My portfolio: https://chaitanyaseema-portfolio.netlify.app/

Rooting for Figuring Out regardless.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

Coming back one more time — I built something I think you'd find useful: a guest research brief generator that produces a 2-page deep-dive on any person in under 2 minutes.

I ran it on a few of your past guests as a test. The output was sharp — surfaced angles I hadn't seen covered in any of your episodes.

Happy to share the outputs if you're curious.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

Short question: is there anyone on your team I should be talking to instead?

I've been reaching out because I genuinely believe I can save your team hours every week through AI automation — but if email isn't the right channel, point me in the right direction.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

I know I've followed up a lot — I'll keep this one simple.

I'm not asking for a job. I'm asking for 20 minutes to show you a working system that could directly improve how Figuring Out operates.

If that's a yes, reply to this email. If not, I'll stop reaching out.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

This is my last follow-up. I've reached out many times and respect that silence is also an answer.

If the timing ever changes, my portfolio is at https://chaitanyaseema-portfolio.netlify.app/ and I'm at chaitanyaseema1504@gmail.com.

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

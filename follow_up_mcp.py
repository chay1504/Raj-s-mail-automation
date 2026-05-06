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

THREAD_ID = "19ddd1cec21100c0"
ORIGINAL_MSG_ID = "19ddd2349c822cfc"
RAJ_EMAILS = ["rajshamani29@gmail.com", "hr@figuringout.co"]
USER_EMAIL = "chaitanyaseema1504@gmail.com"
ORIGINAL_SUBJECT = "I Can Make Your Podcast #1 — Here's My Pitch"

# Pre-written follow-up sequence (indices 0–14).
# After all 15 are used, FALLBACK_MESSAGES cycle indefinitely.
FOLLOWUP_MESSAGES = [
    # 0 — already sent May 1
    """Hi Raj,

Just wanted to make sure my previous email didn't get buried. I reached out about bringing a Vibhav-level operator to your team — someone who can build AI pipelines, automate your podcast workflow, and help Figuring Out become the #1 podcast.

If the timing works, I'd love just 20 minutes of your time.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 1 — already sent May 2
    """Hi Raj,

Following up again — I've been sketching out a specific system for Figuring Out:

→ Before every episode: an automated pipeline that deep-researches your guest across their books, interviews, podcasts, and social posts — then generates sharp, non-obvious questions tailored to your style.

This alone could make every guest say "no one has ever asked me that."

My portfolio: https://chaitanyaseema-portfolio.netlify.app/

Still hoping for that 20-minute conversation.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 2 — already sent May 3
    """Hi Raj,

Third follow-up — keeping it short.

You're building toward being the #1 podcast globally. I want to help build the operational backbone that makes that happen — from AI-driven guest research to automated content distribution to a personal executive assistant (your own Jerry).

If there's a better person to reach on your team, happy to connect with them instead.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 3 — already sent May 4
    """Hi Raj,

Quick check — is this the right way to reach you, or would you prefer a different channel?

Happy to connect via LinkedIn, Instagram DMs, or WhatsApp if that works better.

Chaitanya Seema
+91 79899 35192""",

    # 4 — already sent May 5
    """Hi Raj,

Still here — wanted to share something concrete.

I've already built a WhatsApp broadcast automation that personalizes and sends messages to hundreds of contacts without any manual effort. That exact system, applied to Figuring Out, could handle guest outreach, sponsor follow-ups, or community engagement — all on autopilot.

Happy to show you a live 10-minute demo. No slides, just the working thing.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 5 — May 6
    """Hi Raj,

I built a working demo: a pipeline that takes a guest's name, pulls from their interviews, Twitter/X, YouTube, and books — then auto-generates a research brief with sharp, non-obvious talking points.

10 minutes to see it live. No slides — just the working system.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 6 — May 7
    """Hi Raj,

One observation from watching Figuring Out closely: the episodes that blow up are the ones with non-obvious questions that hit an emotional nerve.

That's hard to do consistently — unless you have a system that deep-dives every guest before you even enter the room.

I've built that system. It's ready to use.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 7 — May 8
    """Hi Raj,

Quick one: do you have someone at Figuring Out whose job is specifically AI/automation?

If not — there's an entire operational layer you're leaving on the table. Guest research, content repurposing, outreach follow-ups, team accountability — all of it can run on autopilot.

I want to build that for you.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 8 — May 9
    """Hi Raj,

What if I proved it before asking for anything?

Give me one upcoming episode guest's name. I'll send you a complete AI-generated research brief — interests, controversial takes, emotional stories, non-obvious questions — within 24 hours.

No pitch. Just the deliverable.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 9 — May 10
    """Hi Raj,

I keep coming back because the opportunity here is real.

The #1 podcast globally won't just win on talent — it'll win on the systems behind the talent. Andrew Huberman, Lex Fridman, Joe Rogan — they all have operational teams.

I want to help build Figuring Out's.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 10 — May 11
    """Hi Raj,

I've been thinking about what you said about wanting to be the #1 podcast in the world.

The gap between #1 in India and #1 globally isn't just audience size — it's operational maturity. Content velocity, distribution systems, sponsor relationships, guest pipeline.

These are all problems AI can solve. I want to solve them for you.

Still hoping for 10 minutes.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 11 — May 12
    """Hi Raj,

Shifting the ask — no meeting needed.

If you reply with any one of the following, I'll build it and send it to you free:
→ "Guest brief for [guest name]" — I'll send a full AI research brief
→ "Show me the clip pipeline" — I'll send a demo video
→ "What would you build first?" — I'll send a detailed proposal

No strings. Just want to show you what's possible.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 12 — May 13
    """Hi Raj,

16 years old. Already building AI systems for government-level projects.

I know it sounds like a lot. But so did Vibhav when he first pitched Sandeep.

The difference-makers don't wait for permission — they show up until someone pays attention.

I'm showing up.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 13 — May 14
    """Hi Raj,

Last angle I'll try: what's the one thing on your operations plate that you wish would just handle itself?

Tell me that, and I'll show you how to automate it. No charge. No commitment.

Just reply with the problem.

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    # 14 — May 15
    """Hi Raj,

Two weeks of follow-ups. I'll be honest — most people would have stopped by now.

I haven't because I genuinely believe in what I can build for Figuring Out. The AI systems, the automation, the operational backbone — I see it clearly.

If there's ever a moment where you're curious, I'm here.

Chaitanya Seema
AI Generalist & Orchestrator
chaitanyaseema1504@gmail.com | +91 79899 35192""",
]

FALLBACK_MESSAGES = [
    """Hi Raj,

Still here, still building. Any chance for a quick conversation?

Chaitanya Seema
chaitanyaseema1504@gmail.com | +91 79899 35192""",

    """Hi Raj,

Just checking in — has anything changed on your end about building out AI systems for Figuring Out?

Chaitanya Seema
+91 79899 35192""",

    """Hi Raj,

Quick update from my side: still actively working on AI/automation systems and would love to bring them to Figuring Out. Is this still something you'd consider?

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
    }


def save_state(state):
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2)


def pick_message(followup_count):
    if followup_count < len(FOLLOWUP_MESSAGES):
        return FOLLOWUP_MESSAGES[followup_count]
    fallback_index = (followup_count - len(FOLLOWUP_MESSAGES)) % len(FALLBACK_MESSAGES)
    return FALLBACK_MESSAGES[fallback_index]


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

    session_uuid = mcp_headers.get("X-Session-UUID", "")
    mcp_server["authorization_token"] = session_uuid

    response = client.beta.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        mcp_servers=[mcp_server],
        messages=[{"role": "user", "content": task_prompt}],
        betas=["mcp-client-2025-04-04"],
    )

    for block in response.content:
        if hasattr(block, "text"):
            return block.text
    return ""


def main():
    today = str(date.today())
    state = load_state()

    if state.get("last_run_date") == today:
        sys.exit(0)  # Already ran today

    try:
        api_key = get_api_key()
        mcp_cfg = get_mcp_config()
    except RuntimeError as e:
        print(f"[follow_up_mcp] Setup error: {e}", file=sys.stderr)
        sys.exit(1)

    followup_count = state.get("followup_count", 0)
    notified = state.get("notified_reply", False)

    # Check for Raj's reply
    check_prompt = f"""
You are an email automation assistant. Use the Gmail MCP tools to fetch the email thread with ID "{THREAD_ID}".

Look through ALL messages in that thread. The original message was sent by {USER_EMAIL}.

Check if ANY message in the thread was sent FROM one of these addresses: {RAJ_EMAILS}.

Reply with ONLY one of:
- "RAJ_REPLIED" if a reply from Raj's email(s) exists in the thread
- "NO_REPLY" if no reply has been received yet
"""
    result = run_agent(api_key, mcp_cfg["url"], mcp_cfg["headers"], check_prompt).strip()

    if "RAJ_REPLIED" in result:
        if not notified:
            notify_prompt = f"""
Use Gmail MCP to create a draft email with these exact details:
- To: {USER_EMAIL}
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
            print("[follow_up_mcp] Raj replied! Notification draft created for you.")
        sys.exit(0)

    # No reply — send follow-up
    followup_body = pick_message(followup_count)
    followup_num = followup_count + 1

    followup_prompt = f"""
Use Gmail MCP to create a draft email (as a reply in the same thread) with these exact details:
- To: {", ".join(RAJ_EMAILS)}
- Subject: Re: {ORIGINAL_SUBJECT}
- Thread ID: {THREAD_ID}
- In-Reply-To message ID: {ORIGINAL_MSG_ID}
- Body (copy exactly):
{followup_body}

This is follow-up #{followup_num} in an ongoing job application thread. Make sure the draft is saved correctly.
"""
    run_agent(api_key, mcp_cfg["url"], mcp_cfg["headers"], followup_prompt)
    state["followup_count"] = followup_count + 1
    state["last_run_date"] = today
    save_state(state)
    print(f"[follow_up_mcp] Follow-up #{followup_num} draft created.")


if __name__ == "__main__":
    main()

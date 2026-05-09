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
        sys.exit(0)

    try:
        api_key = get_api_key()
        mcp_cfg = get_mcp_config()
    except RuntimeError as e:
        print(f"[follow_up_mcp] Setup error: {e}", file=sys.stderr)
        sys.exit(1)

    followup_count = state.get("followup_count", 0)
    raj_replied = state.get("raj_replied", False)
    notified = state.get("notified_reply", False)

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
            notify_prompt = f"""
Use Gmail MCP to create a draft email with these details:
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
            print("[follow_up_mcp] Raj replied! Notification draft created.")
        sys.exit(0)

    if followup_count >= MAX_FOLLOWUPS:
        print(f"[follow_up_mcp] All {MAX_FOLLOWUPS} follow-ups sent. Done.")
        sys.exit(0)

    followup_body = FOLLOWUP_MESSAGES[followup_count]
    followup_prompt = f"""
Use Gmail MCP to create a draft reply in the SAME email thread (thread ID: {THREAD_ID}).

Create a draft with:
- To: {", ".join(RAJ_EMAILS)}
- Subject: Re: {ORIGINAL_SUBJECT}
- replyToMessageId: the latest message in thread {THREAD_ID}
- Body:
{followup_body}

Make sure the draft is set as a reply in thread {THREAD_ID}.
"""
    run_agent(api_key, mcp_cfg["url"], mcp_cfg["headers"], followup_prompt)
    state["followup_count"] = followup_count + 1
    state["last_run_date"] = today
    save_state(state)
    print(f"[follow_up_mcp] Follow-up draft #{followup_count + 1} created.")


if __name__ == "__main__":
    main()

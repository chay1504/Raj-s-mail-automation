# Raj Shamani Follow-up Automation

Automatically follows up on your pitch email to Raj Shamani every day until he replies.

## What it does

- **If Raj hasn't replied**: sends a new follow-up in the same email thread
- **If Raj replies**: sends you a notification email so you know immediately
- **Skips weekends / already-sent days** to avoid double-sending

## One-time setup

### Step 1: Create Google Cloud credentials

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (e.g. "Raj Followup")
3. Enable the **Gmail API**: APIs & Services → Enable APIs → search "Gmail API"
4. Create credentials: APIs & Services → Credentials → Create Credentials → **OAuth client ID**
   - Application type: **Desktop app**
   - Name: anything
5. Download the JSON file and save it as `credentials.json` in this folder

### Step 2: Run setup

```bash
chmod +x setup.sh
./setup.sh
```

This will:
- Install Python dependencies
- Open your browser to authenticate with Google (sign in as `chaitanyaseema1504@gmail.com`)
- Add a daily cron job at 9:00 AM

## Files

| File | Purpose |
|------|---------|
| `followup.py` | Main script — checks for reply, sends follow-up |
| `credentials.json` | Google OAuth credentials (**you provide this**) |
| `token.json` | Auto-generated after first login (don't delete) |
| `state.json` | Tracks which follow-up was sent last |
| `followup.log` | Daily run logs |

## Running manually

```bash
python3 followup.py
```

## Thread details

- **Thread ID**: `19ddd1cec21100c0`
- **Subject**: "I Can Make Your Podcast #1 — Here's My Pitch"
- **Recipients**: rajshamani29@gmail.com, hr@figuringout.co
- **Sent from**: chaitanyaseema1504@gmail.com

#!/bin/bash
# Daily cron runner for the Raj Shamani follow-up bot.
# Cron schedule: runs every day at 9:00 AM (server local time).
# To install: run ./setup_cron.sh
#
# REQUIREMENT: copy .env.example → .env and fill in GMAIL_APP_PASSWORD before first run.
# Get your app password at: https://myaccount.google.com/apppasswords

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$SCRIPT_DIR/follow_up.log"

echo "--- $(date '+%Y-%m-%d %H:%M:%S') ---" >> "$LOG_FILE"
python3 "$SCRIPT_DIR/follow_up.py" >> "$LOG_FILE" 2>&1
echo "" >> "$LOG_FILE"

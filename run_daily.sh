#!/bin/bash
# Daily cron runner for the Raj Shamani follow-up bot.
# Cron schedule: runs every day at 9:00 AM
# To install: run ./setup_cron.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$SCRIPT_DIR/follow_up.log"

echo "--- $(date '+%Y-%m-%d %H:%M:%S') ---" >> "$LOG_FILE"
python3 "$SCRIPT_DIR/follow_up_mcp.py" >> "$LOG_FILE" 2>&1
echo "" >> "$LOG_FILE"

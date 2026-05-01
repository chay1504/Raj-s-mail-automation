#!/bin/bash
# Run this once to install the daily cron job.
# The bot will check every day at 9:00 AM.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CRON_CMD="0 9 * * * $SCRIPT_DIR/run_daily.sh"

# Check if cron entry already exists
if crontab -l 2>/dev/null | grep -qF "$SCRIPT_DIR/run_daily.sh"; then
    echo "Cron job already installed."
else
    (crontab -l 2>/dev/null; echo "$CRON_CMD") | crontab -
    echo "Cron job installed: runs daily at 9:00 AM"
    echo "Entry: $CRON_CMD"
fi

chmod +x "$SCRIPT_DIR/run_daily.sh"
echo "Done. To verify: run 'crontab -l'"

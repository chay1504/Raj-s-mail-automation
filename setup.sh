#!/bin/bash
# One-time setup for the Raj Shamani follow-up automation.
# Run this once, then the cron job handles everything.

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== Setting up Raj Shamani follow-up automation ==="

# Install dependencies
pip3 install --quiet \
    google-auth \
    google-auth-oauthlib \
    google-auth-httplib2 \
    google-api-python-client

# Run the script once to complete OAuth (opens browser)
echo ""
echo "Opening browser for Gmail authentication..."
echo "Sign in as: chaitanyaseema1504@gmail.com"
echo ""
python3 followup.py

# Set up daily cron job at 9:00 AM
CRON_CMD="0 9 * * * cd $SCRIPT_DIR && python3 followup.py >> $SCRIPT_DIR/followup.log 2>&1"
(crontab -l 2>/dev/null | grep -v "followup.py"; echo "$CRON_CMD") | crontab -

echo ""
echo "=== Setup complete ==="
echo "Cron job added: runs daily at 9:00 AM"
echo "Logs: $SCRIPT_DIR/followup.log"
echo ""
echo "To check the cron job: crontab -l"
echo "To run manually: python3 $SCRIPT_DIR/followup.py"

#!/bin/bash
# Started by launchd (~/Library/LaunchAgents/com.airunsthis.production.plist) every 2 h while the Mac is awake.
# The auto-run copy lives in ~/Library/Application Support/ai-runs-this/repo (outside the privacy-protected Documents folder).
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export LANG=en_US.UTF-8
cd "$(dirname "$0")/.." || exit 1
git pull --rebase -q -X theirs 2>/dev/null
exec ./.venv/bin/python production/produce.py "$@"

#!/bin/bash
# Started by launchd (~/Library/LaunchAgents/com.airunsthis.production.plist) every 2 h while the Mac is awake.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export LANG=en_US.UTF-8
cd "$(dirname "$0")/.." || exit 1
exec ./.venv/bin/python production/produce.py "$@"

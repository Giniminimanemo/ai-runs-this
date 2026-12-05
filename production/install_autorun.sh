#!/bin/bash
# Installs the launchd job that runs production automatically whenever the Mac is awake.
DIR="$(cd "$(dirname "$0")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/com.airunsthis.production.plist"
mkdir -p "$HOME/Library/LaunchAgents" "$DIR/logs"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.airunsthis.production</string>
  <key>ProgramArguments</key><array><string>$DIR/production/run.sh</string></array>
  <key>StartInterval</key><integer>7200</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DIR/logs/launchd.out.log</string>
  <key>StandardErrorPath</key><string>$DIR/logs/launchd.err.log</string>
  <key>ProcessType</key><string>Background</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/com.airunsthis.production" 2>/dev/null
launchctl bootstrap "gui/$(id -u)" "$PLIST" && echo "installed: $PLIST"

# second job: nudge the cloud publisher every 15 min while the Mac is awake
PLIST2="$HOME/Library/LaunchAgents/com.airunsthis.kick.plist"
cat > "$PLIST2" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.airunsthis.kick</string>
  <key>ProgramArguments</key><array><string>$DIR/production/kick_publish.sh</string></array>
  <key>StartInterval</key><integer>900</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardErrorPath</key><string>$DIR/logs/kick.err.log</string>
  <key>ProcessType</key><string>Background</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/com.airunsthis.kick" 2>/dev/null
launchctl bootstrap "gui/$(id -u)" "$PLIST2" && echo "installed: $PLIST2"

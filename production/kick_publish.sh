#!/bin/bash
# Every 15 min while the Mac is awake: if a queued post is due, ask GitHub to run the publisher now.
# (GitHub's own 15-min schedule is the backup for when the Mac is off; it is often delayed.)
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
cd "$(dirname "$0")/.." || exit 1
git pull --rebase -q -X theirs 2>/dev/null
due=$(./.venv/bin/python - <<'PY'
import json, glob, datetime as dt
now = dt.datetime.now(dt.timezone.utc)
for f in glob.glob("queue/*.json"):
    q = json.load(open(f))
    if q.get("status") == "queued":
        t = dt.datetime.fromisoformat(q["scheduled_utc"])
        if t <= now <= t + dt.timedelta(hours=18):
            print(q["id"]); break
PY
)
[ -n "$due" ] && gh workflow run publish.yml -R Giniminimanemo/ai-runs-this >/dev/null 2>&1 && echo "$(date -u +%FT%TZ) kicked publisher for $due" >> logs/kick.log
exit 0

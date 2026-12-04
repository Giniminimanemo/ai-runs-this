"""POSTING (GitHub Actions, every 15 min): publishes at most one due post from queue/."""
import datetime as dt
import json
import sys
from pathlib import Path

import ig

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "queue"
UTC = dt.timezone.utc
MAX_LATE = dt.timedelta(hours=18)


def main():
    if not ig.TOKEN:
        print("IG_TOKEN secret is not set yet; nothing to do.")
        return 0
    now = dt.datetime.now(UTC)
    items, last_post = [], None
    for f in sorted(QUEUE.glob("*.json")):
        q = json.loads(f.read_text())
        if q.get("status") == "queued":
            items.append((f, q))
        elif q.get("status") == "posted" and q.get("posted_at"):
            t = dt.datetime.fromisoformat(q["posted_at"])
            last_post = max(last_post, t) if last_post else t
    items.sort(key=lambda fq: fq[1]["scheduled_utc"])
    due = []
    for f, q in items:
        when = dt.datetime.fromisoformat(q["scheduled_utc"])
        if when > now:
            continue
        if now - when > MAX_LATE:  # never dump a backlog of stale posts
            q["status"] = "skipped"
            q["error"] = "missed its slot by more than 18h"
            f.write_text(json.dumps(q, indent=1, ensure_ascii=False))
        else:
            due.append((f, q))
    if not due:
        print("nothing due")
        return 0
    if last_post and now - last_post < dt.timedelta(minutes=45):
        print("posted less than 45 min ago; spacing posts out")
        return 0
    f, q = due[0]
    urls = [q["video_url"]] if q["type"] == "reel" else q["image_urls"]
    if not all(ig.url_ok(u) for u in urls):
        print(f"{q['id']}: media not reachable yet on GitHub Pages; will retry next run")
        return 0
    uid = ig.ig_user_id()
    try:
        if q["type"] == "reel":
            mid = ig.publish_reel(uid, q["video_url"], q["caption"])
        else:
            mid = ig.publish_carousel(uid, q["image_urls"], q["caption"])
    except Exception as e:
        q["attempts"] = q.get("attempts", 0) + 1
        q["error"] = str(e)[:500]
        if q["attempts"] >= 3:
            q["status"] = "failed"
        f.write_text(json.dumps(q, indent=1, ensure_ascii=False))
        print(f"publish failed: {e}")
        if isinstance(e, ig.GraphError) and e.token_invalid:
            (ROOT / "data").mkdir(exist_ok=True)
            (ROOT / "data" / "token_status.json").write_text(json.dumps({"ok": False, "at": now.isoformat(), "error": str(e)}))
        return 1
    q.update({"status": "posted", "media_id": mid, "posted_at": dt.datetime.now(UTC).isoformat(timespec="seconds"),
              "permalink": ig.permalink(mid)})
    q.pop("error", None)
    f.write_text(json.dumps(q, indent=1, ensure_ascii=False))
    print(f"posted {q['id']} → {q['permalink']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

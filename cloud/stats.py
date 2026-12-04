"""STATS (GitHub Actions, every 3 h): followers + per-post insights → data/stats.json. Also checks the token."""
import datetime as dt
import json
import sys
from pathlib import Path

import ig

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UTC = dt.timezone.utc
METRIC_SETS = ["views,reach,saved,shares,total_interactions,follows",
               "views,reach,saved,shares,total_interactions",
               "reach,saved,shares", "reach"]


def insights(mid):
    for ms in METRIC_SETS:
        try:
            r = ig.call("GET", f"{mid}/insights", {"metric": ms})
            return {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
                    for d in r.get("data", [])}
        except ig.GraphError:
            continue
    return {}


def main():
    DATA.mkdir(exist_ok=True)
    now = dt.datetime.now(UTC).isoformat(timespec="seconds")
    if not ig.TOKEN:
        print("IG_TOKEN not set")
        return 0
    try:
        uid = ig.ig_user_id()
        acct = ig.call("GET", uid, {"fields": "username,followers_count,media_count"})
    except ig.GraphError as e:
        (DATA / "token_status.json").write_text(json.dumps({"ok": not e.token_invalid, "at": now, "error": str(e)}))
        print(f"stats failed: {e}")
        return 1
    (DATA / "token_status.json").write_text(json.dumps({"ok": True, "at": now}))
    media = ig.call("GET", f"{uid}/media", {"fields": "id,caption,media_type,media_product_type,permalink,timestamp,"
                                                      "like_count,comments_count", "limit": "60"}).get("data", [])
    for m in media:
        m["caption"] = (m.get("caption") or "")[:120]
        m["insights"] = insights(m["id"])
    old = {}
    try:
        old = json.loads((DATA / "stats.json").read_text())
    except Exception:
        pass
    hist = old.get("history", [])
    hist.append({"t": now, "followers": acct.get("followers_count")})
    stats = {"updated": now, "ig_user_id": uid, "username": acct.get("username"),
             "followers": acct.get("followers_count"), "media_count": acct.get("media_count"),
             "history": hist[-400:], "media": media}
    (DATA / "stats.json").write_text(json.dumps(stats, indent=1, ensure_ascii=False))
    print(f"followers={stats['followers']} media={stats['media_count']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

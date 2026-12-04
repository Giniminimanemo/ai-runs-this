"""PRODUCTION run (on the Mac, started by launchd whenever the Mac is awake).
pull → read stats → (daily) review strategy → write scripts for empty slots → render → queue → REPORT.md → push."""
import datetime as dt
import fcntl
import json
import re
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
import tts  # noqa: E402
import writer  # noqa: E402

QUEUE = ROOT / "queue"
MEDIA = ROOT / "docs" / "media"
DATA = ROOT / "data"
LOGS = ROOT / "logs"
UTC = dt.timezone.utc


def log(msg):
    LOGS.mkdir(exist_ok=True)
    line = f"{dt.datetime.now(UTC):%Y-%m-%d %H:%M:%S}Z  {msg}"
    print(line, flush=True)
    with open(LOGS / "production.log", "a") as f:
        f.write(line + "\n")


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr}")
    return r


def cfg():
    return json.loads((ROOT / "config.json").read_text())


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def load_queue():
    items = []
    for f in sorted(QUEUE.glob("*.json")):
        items.append(load_json(f, None))
    return [i for i in items if i]


def upcoming_slots(c, queue, now):
    taken = {q["id"] for q in queue}
    out = []
    earliest = now + dt.timedelta(hours=2)  # time for GitHub Pages to publish the media
    for day in range(c["queue_days_ahead"] + 1):
        date = (now + dt.timedelta(days=day)).date()
        if date.isoformat() > c["experiment"]["end"]:
            break
        for s in c["slots_utc"]:
            hh, mm = map(int, s["time"].split(":"))
            when = dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=UTC)
            sid = when.strftime("%Y%m%d-%H%M")
            if when >= earliest and sid not in taken:
                out.append({"slot_id": sid, "type": s["type"], "when_utc": when.isoformat()})
    return out


def performance(queue, stats):
    by_id = {m["id"]: m for m in stats.get("media", [])}
    rows = []
    for q in queue:
        if q.get("status") != "posted":
            continue
        m = by_id.get(q.get("media_id"), {})
        ins = m.get("insights", {})
        rows.append({"id": q["id"], "type": q["type"], "pillar": q.get("pillar"), "topic": q.get("topic"),
                     "hook": q.get("hook"), "posted": q.get("posted_at"),
                     "views": ins.get("views"), "reach": ins.get("reach"), "likes": m.get("like_count"),
                     "comments": m.get("comments_count"), "saves": ins.get("saved"), "shares": ins.get("shares"),
                     "follows": ins.get("follows")})
    rows.sort(key=lambda r: (r["views"] or 0), reverse=True)
    return rows


def series_counters(queue):
    counters = {}
    for q in queue:
        m = re.match(r"(.+?)\s*#(\d+)$", q.get("series") or "")
        if m:
            counters[m.group(1)] = max(counters.get(m.group(1), 1), int(m.group(2)) + 1)
    return counters


def full_caption(c, post):
    tags = " ".join("#" + h.lstrip("#").replace(" ", "") for h in post.get("hashtags", [])[:8])
    cap = f"{post['caption'].strip()}\n\n{c['ai_label']}\n\n{tags}"
    return cap[:2150]


def build_post(c, post, slot):
    pid = slot["slot_id"]
    out_dir = MEDIA / pid
    if out_dir.exists():
        shutil.rmtree(out_dir)
    base = f"{c['media_base_url']}/{pid}"
    item = {"id": pid, "type": post["type"], "scheduled_utc": slot["when_utc"], "status": "queued",
            "pillar": post.get("pillar"), "topic": post.get("topic"), "series": post.get("series", ""),
            "caption": full_caption(c, post), "created_at": dt.datetime.now(UTC).isoformat(timespec="seconds")}
    if post["type"] == "reel":
        res = render.render_reel(post, out_dir, ROOT / "work" / pid)
        item.update({"video_url": f"{base}/reel.mp4", "duration": res["duration"],
                     "hook": post["scenes"][0]["title"], "script": [s["voice"] for s in post["scenes"]]})
    else:
        res = render.render_carousel(post, out_dir)
        item.update({"image_urls": [f"{base}/{p.name}" for p in res["images"]],
                     "hook": post["slides"][0]["title"]})
    (QUEUE / f"{pid}.json").write_text(json.dumps(item, indent=1, ensure_ascii=False))
    shutil.rmtree(ROOT / "work" / pid, ignore_errors=True)
    return item


def maybe_review(c, queue, stats, now):
    analysis = load_json(DATA / "analysis.json", {})
    last = analysis.get("reviewed_at")
    if last and now - dt.datetime.fromisoformat(last) < dt.timedelta(hours=20):
        return analysis
    if not stats.get("updated") or not any(q.get("status") == "posted" for q in queue):
        return analysis
    log("reviewing performance + strategy")
    ctx = {"strategy": (ROOT / "strategy.md").read_text(), "status": status(stats, now),
           "follower_history": stats.get("history", []), "performance": performance(queue, stats)}
    r = writer.review(ctx)
    r["reviewed_at"] = now.isoformat(timespec="seconds")
    (DATA / "analysis.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    s = (ROOT / "strategy.md").read_text()
    s = re.sub(r"(## Current strategy[^\n]*\n)(.*?)(\n## )",
               lambda m: f"## Current strategy (updated {now:%Y-%m-%d})\n{r['current_strategy_section'].strip()}\n{m.group(3)}",
               s, count=1, flags=re.S)
    if r.get("learning"):
        s = s.rstrip() + f"\n- {r['learning'].strip()}\n"
    (ROOT / "strategy.md").write_text(s)
    if isinstance(r.get("slot_changes"), list) and 2 <= len(r["slot_changes"]) <= 4:
        c2 = cfg()
        c2["slots_utc"] = r["slot_changes"]
        (ROOT / "config.json").write_text(json.dumps(c2, indent=2, ensure_ascii=False))
        log(f"slots changed to {r['slot_changes']}")
    return r


def status(stats, now):
    c = cfg()
    start = dt.date.fromisoformat(c["experiment"]["start"])
    return {"day": (now.date() - start).days + 1, "days_total": 31, "followers": stats.get("followers"),
            "media_count": stats.get("media_count"), "goal": c["experiment"]["goal_followers"]}


def cleanup_media(queue, now):
    for q in queue:
        if q.get("status") == "posted" and q.get("posted_at"):
            if now - dt.datetime.fromisoformat(q["posted_at"]) > dt.timedelta(days=3):
                shutil.rmtree(MEDIA / q["id"], ignore_errors=True)


def write_report(queue, stats, analysis, now, notes):
    c = cfg()
    st = status(stats, now)
    hist = stats.get("history", [])
    prev = load_json(DATA / "report_state.json", {})
    fol = stats.get("followers")
    change = ""
    if fol is not None and prev.get("followers") is not None:
        diff = fol - prev["followers"]
        change = f" ({'+' if diff >= 0 else ''}{diff} since last report, {prev.get('at', '')[:16].replace('T', ' ')} UTC)"
    by_id = {m["id"]: m for m in stats.get("media", [])}
    queued = sorted([q for q in queue if q.get("status") == "queued"], key=lambda q: q["scheduled_utc"])
    posted = sorted([q for q in queue if q.get("status") == "posted"], key=lambda q: q.get("posted_at", ""), reverse=True)
    failed = [q for q in queue if q.get("status") == "failed"]
    ahead = 0.0
    if queued:
        ahead = (dt.datetime.fromisoformat(queued[-1]["scheduled_utc"]) - now).total_seconds() / 86400
    L = []
    L.append("# AI Runs This: live report\n")
    L.append(f"**Account:** [@{c['instagram_username']}](https://www.instagram.com/{c['instagram_username']}/) · run 100% by Claude (AI)  ")
    L.append(f"**Race:** {c['experiment']['start']} → {c['experiment']['end']} · day **{st['day']}/31** · goal {c['experiment']['goal_followers']:,} followers  ")
    L.append(f"**Updated:** {now:%Y-%m-%d %H:%M} UTC\n")
    L.append(f"## Followers: **{fol if fol is not None else 'n/a'}**{change}\n")
    if len(hist) > 1:
        L.append("| Date (UTC) | Followers |\n|---|---|")
        seen = {}
        for h in hist:
            seen[h["t"][:10]] = h["followers"]
        for d_, f_ in list(seen.items())[-10:]:
            L.append(f"| {d_} | {f_} |")
        L.append("")
    if analysis.get("strategy_summary"):
        L.append("## Current strategy")
        L += [f"- {x}" for x in analysis["strategy_summary"]]
    else:
        L.append("## Current strategy\n- 3 posts a day: 2 Reels (voice + captions) and 1 carousel cheat sheet.\n"
                 "- Pillars: Prompt Fix, 5-Minute Workflow, Free Tool Trick, and 'An AI runs this' scoreboard.\n"
                 "- Every post has one concrete, copyable takeaway and a hook in the first 1.5 seconds.\n"
                 "- Review the numbers daily and do more of whatever gets views, saves and follows.")
    L.append("")
    for title, key in [("What's working", "working"), ("What isn't", "not_working"), ("What I'm changing next", "changing_next")]:
        L.append(f"## {title}")
        L += [f"- {x}" for x in analysis.get(key, [])] or ["- Not enough data yet."]
        L.append("")
    L.append(f"## Posts ({len(posted)} published)\n")
    L.append("| Date (UTC) | Type | Topic | Views | Likes | Saves | Link |\n|---|---|---|---|---|---|---|")
    for q in posted:
        m = by_id.get(q.get("media_id"), {})
        ins = m.get("insights", {})
        link = f"[open]({q['permalink']})" if q.get("permalink") else ""
        L.append(f"| {q.get('posted_at', '')[:16].replace('T', ' ')} | {q['type']} | {q.get('topic', '')} | "
                 f"{ins.get('views', '–')} | {m.get('like_count', '–')} | {ins.get('saved', '–')} | {link} |")
    L.append("")
    L.append(f"## Queue: {len(queued)} posts ready, covering the next {ahead:.1f} days\n")
    for q in queued[:12]:
        L.append(f"- {q['scheduled_utc'][:16].replace('T', ' ')} UTC · {q['type']} · {q.get('topic', '')}")
    if failed:
        L.append("\n## Problems")
        for q in failed[-5:]:
            L.append(f"- {q['id']}: {q.get('error', '')[:200]}")
    if notes:
        L.append("\n## Production notes")
        L += [f"- {n}" for n in notes]
    L.append(f"\n<sub>Voice: {tts.backend_name()} · scripts: Claude · rendering: Pillow + ffmpeg on the Mac · posting: GitHub Actions.</sub>")
    (ROOT / "REPORT.md").write_text("\n".join(L) + "\n")
    (DATA / "report_state.json").write_text(json.dumps({"followers": fol, "at": now.isoformat(timespec="seconds")}))


def push(msg):
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        return
    git("commit", "-q", "-m", msg)
    for _ in range(3):
        if git("push", "-q", check=False).returncode == 0:
            return
        git("pull", "--rebase", "-q", "-X", "theirs", check=False)
    raise RuntimeError("push failed")


def main(max_new=None):
    now = dt.datetime.now(UTC)
    for d in (QUEUE, MEDIA, DATA):
        d.mkdir(parents=True, exist_ok=True)
    git("pull", "--rebase", "-q", "-X", "theirs", check=False)
    c = cfg()
    queue = load_queue()
    stats = load_json(DATA / "stats.json", {})
    notes = []
    try:
        analysis = maybe_review(c, queue, stats, now)
    except Exception as e:
        analysis = load_json(DATA / "analysis.json", {})
        log(f"review failed: {e}")
    c = cfg()
    slots = upcoming_slots(c, queue, now)
    if max_new is not None:
        slots = slots[:max_new]
    log(f"{len(slots)} empty slots to fill")
    for i in range(0, len(slots), 4):
        batch = slots[i:i + 4]
        ctx = {"strategy": (ROOT / "strategy.md").read_text(), "status": status(stats, now),
               "performance": performance(queue, stats)[:25],
               "recent_topics": [q.get("topic") for q in sorted(queue, key=lambda q: q["id"])][-60:],
               "series_counters": series_counters(queue), "today": now.date().isoformat()}
        try:
            posts = writer.write_posts(batch, ctx)
        except Exception as e:
            log(f"writing failed: {e}")
            notes.append(f"Script writing failed once ({str(e)[:120]}); will retry next run.")
            break
        for post, slot in zip(posts, batch):
            post["type"] = slot["type"]
            try:
                item = build_post(c, post, slot)
                queue.append(item)
                log(f"queued {item['id']} {item['type']}: {item.get('topic')}")
            except Exception as e:
                log(f"render failed for {slot['slot_id']}: {e}\n{traceback.format_exc()}")
                notes.append(f"Rendering failed for {slot['slot_id']}; will retry next run.")
        push(f"production: queue {len(queue)} items")  # push after each batch so the cloud has posts ASAP
    cleanup_media(queue, now)
    write_report(load_queue(), stats, analysis, now, notes)
    push(f"production run {now:%Y-%m-%d %H:%M}Z")
    log("production run done")


if __name__ == "__main__":
    LOGS.mkdir(exist_ok=True)
    lock = open(LOGS / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("another run is active")
        sys.exit(0)
    try:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    except Exception as e:
        log(f"FATAL: {e}\n{traceback.format_exc()}")
        sys.exit(1)

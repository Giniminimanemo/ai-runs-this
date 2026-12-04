"""Tiny Instagram Graph API client (Instagram API with Unified login, graph.facebook.com). Stdlib only."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text())
API = CFG["graph_api"]
TOKEN = os.environ.get("IG_TOKEN", "").strip()


class GraphError(Exception):
    def __init__(self, status, body):
        self.status, self.body = status, body
        try:
            self.err = json.loads(body).get("error", {})
        except Exception:
            self.err = {}
        super().__init__(f"HTTP {status}: {self.err.get('message') or body[:300]}")

    @property
    def token_invalid(self):
        return self.err.get("code") == 190


def call(method, path, params=None, retries=2):
    params = dict(params or {})
    params["access_token"] = TOKEN
    url = f"{API}/{path.lstrip('/')}"
    data = None
    if method == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            err = GraphError(e.code, body)
            if e.code >= 500 and attempt < retries:
                time.sleep(5 * (attempt + 1))
                continue
            raise err
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(5)
                continue
            raise


def ig_user_id():
    if os.environ.get("IG_USER_ID"):
        return os.environ["IG_USER_ID"].strip()
    want = CFG["instagram_username"].lower()
    r = call("GET", "me/assigned_instagram_accounts", {"fields": "id,username"})
    accts = r.get("data", [])
    for a in accts:
        if a.get("username", "").lower() == want:
            return a["id"]
    if accts:
        return accts[0]["id"]
    raise RuntimeError("No Instagram account is connected to this token")


def url_ok(url):
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def wait_container(cid, timeout=600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = call("GET", cid, {"fields": "status_code,status"})
        sc = r.get("status_code")
        if sc == "FINISHED":
            return
        if sc in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"container {cid} {sc}: {r.get('status')}")
        time.sleep(10)
    raise RuntimeError(f"container {cid} not ready after {timeout}s")


def publish_reel(uid, video_url, caption):
    c = call("POST", f"{uid}/media", {"media_type": "REELS", "video_url": video_url, "caption": caption,
                                      "share_to_feed": "true", "thumb_offset": "900"})
    wait_container(c["id"])
    return call("POST", f"{uid}/media_publish", {"creation_id": c["id"]})["id"]


def publish_carousel(uid, image_urls, caption):
    kids = []
    for u in image_urls[:10]:
        k = call("POST", f"{uid}/media", {"image_url": u, "is_carousel_item": "true"})
        kids.append(k["id"])
    for k in kids:
        wait_container(k, timeout=300)
    c = call("POST", f"{uid}/media", {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": caption})
    wait_container(c["id"], timeout=300)
    return call("POST", f"{uid}/media_publish", {"creation_id": c["id"]})["id"]


def permalink(media_id):
    try:
        return call("GET", media_id, {"fields": "permalink"}).get("permalink")
    except GraphError:
        return None

#!/usr/bin/env python3
"""Publishes due GenGym posts through the official Instagram API. Standard library only.

  python publish.py check     test keys and media links, post nothing
  python publish.py report    print public numbers for each account, post nothing
  python publish.py publish   post everything that is approved and due
"""
import datetime as dt, json, os, pathlib, sys, time
import urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(os.environ.get("POSTER_ROOT", pathlib.Path(__file__).parent))
API = os.environ.get("IG_API", "https://graph.facebook.com/v27.0")
BASE = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
POLL = float(os.environ.get("POLL_SECONDS", "10"))
MAX_LATE = dt.timedelta(hours=12)   # never post something older than this
STATE = ROOT / "state" / "published.json"


class IGError(Exception):
    pass


def call(method, path, token, **params):
    data = urllib.parse.urlencode(params)
    url = f"{API}/{path}" + (f"?{data}" if method == "GET" and data else "")
    req = urllib.request.Request(url, method=method,
                                 data=data.encode() if method == "POST" else None,
                                 headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e)["error"]["message"]
        except Exception:
            msg = "no details"
        raise IGError(f"Instagram answered {e.code}: {msg}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise IGError(f"could not reach Instagram: {e}") from None


def token_for(account):
    """Each account's own key, or IG_TOKEN when one key covers several accounts."""
    return (os.environ.get(f"IG_TOKEN_{account.upper()}") or os.environ.get("IG_TOKEN") or "").strip()


def who(account, cache):
    """Instagram id for the account. Stops if the key does not cover that account."""
    if account not in cache:
        token = token_for(account)
        if not token:
            raise IGError(f"secret IG_TOKEN_{account.upper()} is missing")
        found = call("GET", "me/assigned_instagram_accounts", token, fields="id,username", limit=50).get("data", [])
        ids = {a.get("username", "").lower(): a["id"] for a in found}
        if account.lower() not in ids:
            raise IGError(f"the key for {account} opens {', '.join(sorted(ids)) or 'no account'} instead")
        cache[account] = (ids[account.lower()], token)
    return cache[account]


def items():
    for plan in sorted((ROOT / "weeks").glob("*/plan.json")):
        data = json.loads(plan.read_text(encoding="utf-8"))
        for it in data["items"]:
            rel = f"weeks/{plan.parent.name}/{it['file']}"
            media = [f"weeks/{plan.parent.name}/{f}" for f in it.get("files", [it["file"]])]
            yield {**it, "id": rel, "media": media, "approved": data.get("approved") is True,
                   "when": dt.datetime.fromisoformat(it["at"])}


def media_ok(rel):
    if not (ROOT / rel).is_file():
        raise IGError(f"file not found: {rel}")
    try:
        req = urllib.request.Request(f"{BASE}/{urllib.parse.quote(rel)}", method="HEAD")
        with urllib.request.urlopen(req, timeout=30):
            pass
    except (urllib.error.URLError, ValueError) as e:
        raise IGError(f"media link does not open ({e}): {BASE}/{rel}") from None


def already_live(uid, token, caption):
    """Protects against a double post if an earlier run stopped before saving."""
    recent = call("GET", f"{uid}/media", token, fields="caption", limit=10)
    return any((m.get("caption") or "").strip() == caption.strip() for m in recent.get("data", []))


def ready(box, token):
    for _ in range(60):
        status = call("GET", box, token, fields="status_code").get("status_code")
        if status == "FINISHED":
            return box
        if status in ("ERROR", "EXPIRED"):
            raise IGError(f"Instagram could not process the file ({status})")
        time.sleep(POLL)
    raise IGError("Instagram took too long to process the file")


def link(rel):
    return f"{BASE}/{urllib.parse.quote(rel)}"


def post(it, uid, token):
    kind, caption = it["type"], it.get("caption", "")
    if caption and already_live(uid, token, caption):
        return "already-live"
    if kind == "carousel":
        kids = [ready(call("POST", f"{uid}/media", token, image_url=link(f), is_carousel_item="true")["id"], token)
                for f in it["media"]]
        params = {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": caption}
    else:
        params = {"video_url" if it["file"].endswith(".mp4") else "image_url": link(it["id"])}
        if kind == "story":
            params["media_type"] = "STORIES"
        else:
            params["caption"] = caption
            if kind == "reel":
                params["media_type"] = "REELS"
                if it.get("cover_ms"):
                    params["thumb_offset"] = it["cover_ms"]
    box = ready(call("POST", f"{uid}/media", token, **params)["id"], token)
    return call("POST", f"{uid}/media_publish", token, creation_id=box)["id"]


def main(mode, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    state = json.loads(STATE.read_text() or "{}") if STATE.exists() else {}
    cache, failed = {}, 0
    if mode == "report":      # reads public numbers only: followers, likes, comments
        for acc in sorted({i["account"] for i in items()}):
            try:
                uid, token = who(acc, cache)
                me = call("GET", uid, token, fields="username,followers_count,follows_count,media_count,biography,website")
                print("ACCOUNT " + json.dumps(me, ensure_ascii=False))
                media = call("GET", f"{uid}/media", token, limit=40,
                             fields="caption,media_type,media_product_type,like_count,comments_count,timestamp,permalink")
                for m in media.get("data", []):
                    print("MEDIA " + json.dumps(m, ensure_ascii=False))
            except IGError as e:
                failed += 1; print(f"ERROR {acc}: {e}")
        return failed
    if mode == "check":
        for acc in sorted({i["account"] for i in items()}):
            try:
                who(acc, cache); print(f"OK    key for {acc}")
            except IGError as e:
                failed += 1; print(f"ERROR {acc}: {e}")
        for it in items():
            try:
                for f in it["media"]:
                    media_ok(f)
            except IGError as e:
                failed += 1; print(f"ERROR {e}")
        print("Nothing was posted." + ("" if failed else " Everything is ready."))
        return failed
    for it in sorted(items(), key=lambda i: i["when"]):
        if not it["approved"] or it["id"] in state or it["when"] > now:
            continue
        if now - it["when"] > MAX_LATE:
            continue
        try:
            uid, token = who(it["account"], cache)
            for f in it["media"]:
                media_ok(f)
            state[it["id"]] = {"instagram_id": post(it, uid, token), "at": now.isoformat(timespec="seconds")}
            STATE.parent.mkdir(exist_ok=True)
            STATE.write_text(json.dumps(state, indent=1))
            print(f"OK    {it['id']}")
        except IGError as e:          # one failure never stops the other accounts
            failed += 1; print(f"ERROR {it['id']}: {e}")
    return failed


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode not in ("check", "publish", "report"):
        sys.exit(__doc__)
    sys.exit(1 if main(mode) else 0)

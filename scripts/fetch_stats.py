#!/usr/bin/env python3
"""
Builds data.json for the client dashboard.

Reads accounts.json, pulls YouTube (Data API v3) and Instagram
(Graph API with Instagram Login) stats, writes data.json.

Everything degrades gracefully: a missing key, token or channel id
never fails the run - that card just shows as "not connected yet".

Env:
  YT_API_KEY          YouTube Data API v3 key
  IG_TOKEN_<NAME>     one long-lived Instagram token per page
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "accounts.json")
OUT = os.path.join(ROOT, "data.json")

YT = "https://www.googleapis.com/youtube/v3"
IG = "https://graph.instagram.com"
UA = {"User-Agent": "bailey-dash/1.0"}

warnings = []


def get(url, params):
    """GET json. Returns None on any failure, and records a warning."""
    full = url + "?" + urllib.parse.urlencode(params)
    try:
        req = urllib.request.Request(full, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode())
            msg = body.get("error", {}).get("message", str(e))
        except Exception:
            msg = str(e)
        warnings.append(f"{url.rsplit('/', 1)[-1]}: {msg}")
    except Exception as e:  # noqa: BLE001
        warnings.append(f"{url.rsplit('/', 1)[-1]}: {e}")
    return None


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def iso_days_ago(ts, days):
    """True if ISO timestamp ts is within the last `days` days."""
    if not ts:
        return False
    try:
        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return False
    return t >= datetime.now(timezone.utc) - timedelta(days=days)


# ---------------------------------------------------------------- YouTube


def fetch_youtube(cfg):
    key = os.environ.get("YT_API_KEY", "").strip()
    wanted = [c for c in cfg["youtube"] if c.get("channel_id")]
    cards, posts = [], []

    for c in cfg["youtube"]:
        if not c.get("channel_id"):
            cards.append(
                {
                    "platform": "youtube",
                    "label": c["label"],
                    "style": c.get("style", ""),
                    "connected": False,
                    "note": "channel not created yet",
                }
            )

    if not key or not wanted:
        if wanted and not key:
            warnings.append("YT_API_KEY missing - YouTube cards not updated")
        return cards, posts

    ids = ",".join(c["channel_id"] for c in wanted)
    meta = get(
        f"{YT}/channels",
        {"part": "snippet,statistics,contentDetails", "id": ids, "key": key},
    )
    by_id = {it["id"]: it for it in (meta or {}).get("items", [])}

    for c in wanted:
        it = by_id.get(c["channel_id"])
        if not it:
            cards.append(
                {
                    "platform": "youtube",
                    "label": c["label"],
                    "style": c.get("style", ""),
                    "connected": False,
                    "note": "channel id not found",
                }
            )
            continue

        st = it.get("statistics", {})
        sn = it.get("snippet", {})
        uploads = (
            it.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
        )

        recent_views = 0
        vids = []
        if uploads:
            pl = get(
                f"{YT}/playlistItems",
                {
                    "part": "contentDetails",
                    "playlistId": uploads,
                    "maxResults": 20,
                    "key": key,
                },
            )
            vid_ids = [
                i["contentDetails"]["videoId"] for i in (pl or {}).get("items", [])
            ]
            if vid_ids:
                vd = get(
                    f"{YT}/videos",
                    {
                        "part": "snippet,statistics",
                        "id": ",".join(vid_ids),
                        "key": key,
                    },
                )
                for v in (vd or {}).get("items", []):
                    vs = v.get("statistics", {})
                    vsn = v.get("snippet", {})
                    views = num(vs.get("viewCount"))
                    published = vsn.get("publishedAt", "")
                    vids.append(views)
                    if iso_days_ago(published, 7):
                        recent_views += views
                    posts.append(
                        {
                            "platform": "youtube",
                            "page": c["label"],
                            "title": vsn.get("title", "")[:90],
                            "url": f"https://youtu.be/{v['id']}",
                            "thumb": (vsn.get("thumbnails", {}).get("medium") or {}).get(
                                "url", ""
                            ),
                            "views": views,
                            "likes": num(vs.get("likeCount")),
                            "comments": num(vs.get("commentCount")),
                            "published": published,
                        }
                    )

        cards.append(
            {
                "platform": "youtube",
                "label": c["label"],
                "style": c.get("style", ""),
                "connected": True,
                "handle": sn.get("customUrl") or sn.get("title", ""),
                "url": f"https://www.youtube.com/channel/{c['channel_id']}",
                "followers": num(st.get("subscriberCount")),
                "total_views": num(st.get("viewCount")),
                "posts": num(st.get("videoCount")),
                "views_7d": recent_views,
                "avg_views": round(sum(vids) / len(vids)) if vids else 0,
            }
        )

    return cards, posts


# -------------------------------------------------------------- Instagram


def fetch_instagram(cfg):
    cards, posts = [], []

    for p in cfg["instagram"]:
        secret = (p.get("token_secret") or "").strip()
        token = os.environ.get(secret, "").strip() if secret else ""

        if not token:
            cards.append(
                {
                    "platform": "instagram",
                    "label": p["label"],
                    "style": p.get("style", ""),
                    "handle": p["handle"],
                    "url": f"https://instagram.com/{p['handle']}",
                    "connected": False,
                    "followers": num(p.get("manual_followers")),
                    "note": p.get("manual_note", "not connected yet"),
                }
            )
            continue

        me = get(
            f"{IG}/me",
            {
                "fields": "id,username,followers_count,media_count",
                "access_token": token,
            },
        )
        if not me:
            cards.append(
                {
                    "platform": "instagram",
                    "label": p["label"],
                    "style": p.get("style", ""),
                    "handle": p["handle"],
                    "url": f"https://instagram.com/{p['handle']}",
                    "connected": False,
                    "followers": num(p.get("manual_followers")),
                    "note": "token expired - needs reconnect",
                }
            )
            continue

        media = get(
            f"{IG}/me/media",
            {
                "fields": (
                    "id,caption,media_type,media_product_type,permalink,"
                    "timestamp,like_count,comments_count,thumbnail_url,media_url"
                ),
                "limit": 20,
                "access_token": token,
            },
        )

        views_7d = 0
        reach_7d = 0
        seen = []
        for m in (media or {}).get("data", []):
            ins = get(
                f"{IG}/{m['id']}/insights",
                {"metric": "views,reach,saved,shares", "access_token": token},
            )
            vals = {}
            for row in (ins or {}).get("data", []):
                try:
                    vals[row["name"]] = row["values"][0]["value"]
                except (KeyError, IndexError):
                    vals[row["name"]] = 0

            views = num(vals.get("views"))
            reach = num(vals.get("reach"))
            seen.append(views)
            if iso_days_ago(m.get("timestamp"), 7):
                views_7d += views
                reach_7d += reach

            cap = (m.get("caption") or "").replace("\n", " ").strip()
            posts.append(
                {
                    "platform": "instagram",
                    "page": p["label"],
                    "title": cap[:90] or "(no caption)",
                    "url": m.get("permalink", ""),
                    "thumb": m.get("thumbnail_url") or m.get("media_url", ""),
                    "views": views,
                    "reach": reach,
                    "likes": num(m.get("like_count")),
                    "comments": num(m.get("comments_count")),
                    "saves": num(vals.get("saved")),
                    "shares": num(vals.get("shares")),
                    "published": m.get("timestamp", ""),
                }
            )

        # token lifetime, for the admin warning only
        days_left = None
        ref = get(
            f"{IG}/refresh_access_token",
            {"grant_type": "ig_refresh_token", "access_token": token},
        )
        if ref and "expires_in" in ref:
            days_left = round(num(ref["expires_in"]) / 86400)

        cards.append(
            {
                "platform": "instagram",
                "label": p["label"],
                "style": p.get("style", ""),
                "handle": me.get("username", p["handle"]),
                "url": f"https://instagram.com/{me.get('username', p['handle'])}",
                "connected": True,
                "followers": num(me.get("followers_count")),
                "posts": num(me.get("media_count")),
                "views_7d": views_7d,
                "reach_7d": reach_7d,
                "avg_views": round(sum(seen) / len(seen)) if seen else 0,
                "token_days_left": days_left,
            }
        )

    return cards, posts


# ------------------------------------------------------------------- main


def main():
    with open(CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)

    ig_cards, ig_posts = fetch_instagram(cfg)
    yt_cards, yt_posts = fetch_youtube(cfg)

    all_posts = ig_posts + yt_posts
    recent = [p for p in all_posts if iso_days_ago(p.get("published"), 30)]
    pool = recent or all_posts
    top = sorted(pool, key=lambda p: p.get("views", 0), reverse=True)[:5]

    cards = ig_cards + yt_cards
    live = [c for c in cards if c.get("connected")]

    data = {
        "client": cfg["client"],
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "refresh_hours": cfg.get("refresh_hours", 12),
        "totals": {
            "followers": sum(num(c.get("followers")) for c in cards),
            "views_7d": sum(num(c.get("views_7d")) for c in live),
            "posts": sum(num(c.get("posts")) for c in live),
            "pages_live": len(live),
            "pages_total": len(cards),
        },
        "instagram": ig_cards,
        "youtube": yt_cards,
        "top": top,
        "warnings": warnings,
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)

    print(f"wrote {OUT}")
    print(f"  pages live: {len(live)}/{len(cards)}")
    print(f"  followers:  {data['totals']['followers']:,}")
    print(f"  posts seen: {len(all_posts)}")
    for w in warnings:
        print(f"  ! {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

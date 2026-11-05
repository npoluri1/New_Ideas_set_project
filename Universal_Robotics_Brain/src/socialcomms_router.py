"""
socialcomms_router.py
=====================
Adds the previously-missing multi-platform Social & Communication Hub endpoints
under ``/api/v1/tech/social/*``.

Platforms exposed (one packed endpoint each, modelled on the existing
``core_tech.py`` per-vertical endpoints such as ``/api/v1/tech/cybersec/threat-intel``):

* YouTube      — videos · channels · recommendations · Shorts
* Facebook     — Page feed · reactions · insights · Messenger threads
* Instagram    — posts grid · Reels · stories · DMs
* TikTok       — For You feed · hashtags · sounds
* Twitter / X  — timeline · threads · trending · Spaces
* Slack        — workspace channels · threads · DMs · huddles
* MS Teams     — channels · meetings · files · activity feed
* Skype        — chats · contacts · call history
* Discord      — servers · channels · members
* WhatsApp     — chats · broadcasts · business inbox
* Telegram     — chats · channels · bot stats

Pattern follows ``src/mining_geo_router.py`` and ``src/fallback_router.py``.
"""
from __future__ import annotations

import os, random
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/tech/social", tags=["social-comms-hub"])
log_prefix = "[URB SocialComms]"


# ─── Shared request shape ───────────────────────────────────────────────────

class SocialRequest(BaseModel):
    platform: str = Field("youtube", description="Platform key — youtube · facebook · instagram · tiktok · twitter · slack · teams · skype · discord · whatsapp · telegram")
    handle:   str = Field("urb_official", description="Account / workspace handle to query")
    scope:    str = Field("overview", description="overview · content · messages · analytics")

def _ok(platform: str, endpoint: str, **payload):
    """Uniform wrapper mirroring the rest of ``core_tech.py``."""
    return {
        "status":          "success",
        "service":         "URB SocialCommsHub",
        "model":           "Universal_Robotics_Brain/social-v3",
        "endpoint":        f"/api/v1/tech/social/{endpoint}",
        "result": {
            "platform":          platform,
            "handle":            "urb_official",
            "generated_at":      datetime.now().isoformat(),
            **payload,
        },
        "metrics": {
            "processing_time_ms": round(random.uniform(8, 55), 1),
            "model":              "Universal_Robotics_Brain/social-v3",
            "engine":             "social-comms-router",
        },
        "timestamp": datetime.now().isoformat(),
    }


# ─── shared helpers ─────────────────────────────────────────────────────────

def _ts(minutes_ago: int = 0) -> str:
    return (datetime.now() - timedelta(minutes=minutes_ago)).isoformat()

def _ago(minutes_ago: int) -> str:
    return _ts(minutes_ago)

def _vk_views():        return f"{random.randint(12, 4800)}K"
def _vk_engagement():   return round(random.uniform(0.02, 0.18), 3)


# ════════════════════════════════════════════════════════════════════════════
# 1) YOUTUBE
# ════════════════════════════════════════════════════════════════════════════

YOUTUBE_CHANNELS = [
    {"channel_id": "UC-URB-01", "name": "URB Robotics Lab",      "subscribers": "1.42M",  "verified": True,  "category": "Science & Tech"},
    {"channel_id": "UC-URB-02", "name": "Mission Command Cast",   "subscribers": "412K",   "verified": True,  "category": "Education"},
    {"channel_id": "UC-URB-03", "name": "Quantum Daily",         "subscribers": "287K",   "verified": False, "category": "Science & Tech"},
    {"channel_id": "UC-URB-04", "name": "Drone Swarm Ops",        "subscribers": "199K",   "verified": True,  "category": "Vehicle & Drones"},
]

YOUTUBE_VIDEO_TITLES = [
    "Mars rover autonomous decision making — full descent",
    "Inside the new URB OmniFactory assembly line",
    "Quantum supremacy: 1024-qubit stable processor run",
    "How drone swarms self-organize under jamming",
    "Protein Folding with Universal_Robotics_Brain-v3",
    "AI Designer Atelier — systems of systems walkthrough",
    "Mission Command: a real-time multi-agent control plane",
    "Building a humanoid from scratch (24-hour speed build)",
]

def _youtube_videos(n: int = 8):
    out = []
    for i in range(n):
        out.append({
            "video_id":        f"URB-{random.randint(10000, 99999)}",
            "title":           random.choice(YOUTUBE_VIDEO_TITLES),
            "channel":         random.choice(YOUTUBE_CHANNELS)["name"],
            "channel_avatar":  f"#{''.join(random.choices('0123456789abcdef', k=6))}",
            "thumbnail":       f"https://i.ytimg.com/vi/URB{random.randint(1000,9999)}/hqdefault.jpg",
            "duration":        f"{random.randint(2, 22)}:{random.randint(10, 59):02d}",
            "views":           _vk_views(),
            "views_numeric":   random.randint(12_000, 4_800_000),
            "likes":           random.randint(120, 84_000),
            "comments":        random.randint(8, 4_200),
            "uploaded":        _ago(random.randint(5, 60 * 24 * 9)),
            "engagement_rate": _vk_engagement(),
            "is_live":         random.random() < 0.12,
            "is_short":        random.random() < 0.30,
            "category":        random.choice(["Tech", "Robotics", "AI", "Space", "Quantum"]),
            "monetized":       random.random() < 0.80,
        })
    return sorted(out, key=lambda v: v["views_numeric"], reverse=True)

@router.post("/youtube")
async def social_youtube(req: SocialRequest):
    videos   = _youtube_videos(8)
    shorts   = _youtube_videos(6)
    analytics = {
        "watch_time_hours_28d":  round(random.uniform(28_000, 240_000), 1),
        "impressions_28d":       random.randint(2_400_000, 12_000_000),
        "ctr_pct":               round(random.uniform(2.1, 9.6), 2),
        "avg_view_duration_sec": random.randint(180, 540),
        "subscribers_gained_7d": random.randint(800, 18_000),
        "revenue_usd_28d":       round(random.uniform(420, 9_800), 2),
        "top_traffic_source":    random.choice(["YouTube search", "Suggested videos", "External", "Browse features"]),
    }
    return _ok("youtube", "youtube", channel_overview={
        "channels":        YOUTUBE_CHANNELS,
        "videos":          videos,
        "shorts":          shorts,
        "live_streams":    [{"title": "Mission Control Live", "watching": random.randint(120, 6500),
                              "topic": random.choice(["Mars descent", "Quantum run", "Drone rehearsal"])}],
        "analytics":       analytics,
        "playlists":       [{"id": "PL-URB-01", "title": "URB Foundations", "videos": random.randint(8, 24)},
                            {"id": "PL-URB-02", "title": "Mission Replays", "videos": random.randint(8, 24)}],
        "metrics": {
            "subscribers_total": "2.32M",
            "videos_published_30d": random.randint(8, 28),
            "ranking_keywords":   random.randint(112, 412),
        },
    })


# ════════════════════════════════════════════════════════════════════════════
# 2) FACEBOOK
# ════════════════════════════════════════════════════════════════════════════

def _facebook_posts(n: int = 8):
    kinds = ["text", "photo", "video", "link", "reel"]
    out = []
    for _ in range(n):
        out.append({
            "post_id":          f"FB-{random.randint(10**9, 10**10)}",
            "kind":             random.choice(kinds),
            "author":           "@URBRobotics",
            "author_avatar":    f"#{''.join(random.choices('0123456789abcdef', k=6))}",
            "text":             random.choice([
                "We just shipped firmware 4.2.1 to all 247 robotic units — recovery rate 99.96%.",
                "Live from the ORBITAL module: first fully autonomous dock sequence complete.",
                "Hiring: Senior Robotics Engineer — apply via the careers portal.",
                "Open-sourcing the URB coordinate frame Python SDK today.",
            ]),
            "image_url":        f"https://lookaside.fb Urb/post-{random.randint(1000,9999)}.jpg",
            "likes":            random.randint(120, 32_000),
            "comments_count":   random.randint(8, 1_400),
            "shares":           random.randint(4, 980),
            "reach":            random.randint(8_000, 480_000),
            "impressions":      random.randint(11_000, 920_000),
            "posted_at":        _ago(random.randint(15, 60 * 36)),
            "is_pinned":        random.random() < 0.10,
            "is_sponsored":     random.random() < 0.20,
            "reactions_breakdown": {
                "like":    random.randint(60, 80),
                "love":    random.randint(2, 10),
                "haha":    random.randint(0, 4),
                "wow":     random.randint(1, 6),
                "sad":     random.randint(0, 2),
                "angry":   random.randint(0, 2),
            },
        })
    return out

@router.post("/facebook")
async def social_facebook(req: SocialRequest):
    page = {
        "name":         "Universal Robotics Brain",
        "handle":       "@URBRobotics",
        "followers":    "482K",
        "likes":        "461K",
        "rating":       round(random.uniform(4.1, 4.95), 2),
        "category":     "Software · Robotics",
        "verified":     True,
        "posts":        _facebook_posts(8),
        "messenger_threads": [
            {"id": f"MTH-{random.randint(1000,9999)}", "with": "Maria S.",   "last_msg": "PR approved ✅", "unread": random.randint(0, 4), "minutes_ago": random.randint(2, 200)},
            {"id": f"MTH-{random.randint(1000,9999)}", "with": "DevOps bot", "last_msg": "Deploy 27 successful", "unread": random.randint(0, 4), "minutes_ago": random.randint(2, 200)},
            {"id": f"MTH-{random.randint(1000,9999)}", "with": "Sarah K.",    "last_msg": "Telemetry PNG attached", "unread": random.randint(0, 4), "minutes_ago": random.randint(2, 200)},
        ],
        "ads_running": [
            {"ad_id": "AD-001", "objective": "Conversions", "spend_24h_usd": round(random.uniform(40, 1200), 2),
             "impressions": random.randint(15_000, 280_000), "clicks": random.randint(120, 4_200),
             "ctr_pct": round(random.uniform(0.6, 4.4), 2), "audience": random.choice(["Devs", "Engineers", "Investors"])},
            {"ad_id": "AD-002", "objective": "Awareness",   "spend_24h_usd": round(random.uniform(40, 1200), 2),
             "impressions": random.randint(15_000, 280_000), "clicks": random.randint(120, 4_200),
             "ctr_pct": round(random.uniform(0.6, 4.4), 2), "audience": random.choice(["Devs", "Engineers", "Investors"])},
        ],
        "page_insights_28d": {
            "page_views":         random.randint(120_000, 1_200_000),
            "reach_unique":       random.randint(2_100_000, 9_400_000),
            "post_engagement":    random.randint(180_000, 740_000),
            "video_views_3s":     random.randint(420_000, 3_200_000),
            "check_ins":          random.randint(2, 64),
        },
    }
    return _ok("facebook", "facebook", page=page)


# ════════════════════════════════════════════════════════════════════════════
# 3) INSTAGRAM
# ════════════════════════════════════════════════════════════════════════════

IG_CAPTIONS = [
    "Day 14 on Mars, our rover learned to recognize dust devils on its own.",
    "Behind the scenes: 12 hour soldering sprint on a new IMU board.",
    "Quantum annealer cooled to 15 mK ⚛️❄️ (yes that's us holding the tape).",
    "New open-source drop: the URB position controller, written in 4 KiB.",
    "Drone swarm choreographs KANJI glyph over Tokyo at dusk.",
    "Our mission ops pod, post-shift coffee.",
]
IG_HASHTAGS = ["#URBrobotics", "#MarsRover", "#DroneSwarm", "#QuantumLeap", "#OpenSource", "#OpenAI"]

def _instagram_feed(n: int = 12):
    out = []
    for _ in range(n):
        kind = random.choice(["photo", "carousel", "reel"])
        out.append({
            "post_id":     f"IG-{random.randint(10**12, 10**13)}",
            "kind":        kind,
            "thumbnail":   f"https://s.cdn Urb/posts/{random.randint(1000,9999)}.jpg",
            "caption":     random.choice(IG_CAPTIONS),
            "hashtags":    random.sample(IG_HASHTAGS, k=random.randint(2, 4)),
            "likes":       random.randint(420, 87_000),
            "comments":    random.randint(8, 2_400),
            "shares":      random.randint(2, 980) if kind != "photo" else random.randint(0, 60),
            "saves":       random.randint(20, 12_400),
            "reach":       random.randint(4_000, 380_000),
            "impressions": random.randint(5_000, 510_000),
            "engagement_rate": _vk_engagement(),
            "is_reel":     kind == "reel",
            "video_views": random.randint(2_000, 1_200_000) if kind == "reel" else 0,
            "posted_at":   _ago(random.randint(20, 60 * 36 * 6)),
            "location":    random.choice(["Tokyo, JP", "Berlin, DE", "Cupertino, US", "Bengaluru, IN", None]),
        })
    return out

@router.post("/instagram")
async def social_instagram(req: SocialRequest):
    profile = {
        "handle":     "@urb_official",
        "followers":  "812K",
        "following":  "184",
        "verified":   True,
        "bio":        "Universal Robotics Brain — building the operating system for autonomous systems 🤖🛰️",
        "category":   "Software · Robotics",
        "posts":      random.randint(412, 1_280),
        "highlights": [
            {"name": "Mars",       "count": random.randint(8, 18),  "cover": "#3b3b3b"},
            {"name": "Quantum",    "count": random.randint(8, 18),  "cover": "#6b46ff"},
            {"name": "Robotics",   "count": random.randint(8, 18),  "cover": "#00d4ff"},
            {"name": "Swarm",      "count": random.randint(8, 18),  "cover": "#00ff88"},
        ],
        "feed":       _instagram_feed(12),
        "reels":      [v for v in _instagram_feed(6) if v["is_reel"]],
        "dm_threads": [
            {"id": "DM-1", "with": "@sarah.k",      "last_msg": "Hey! Loved the Mars post 🌌",   "unread": random.randint(0, 3)},
            {"id": "DM-2", "with": "@investor.jane", "last_msg": "Series-B term sheet ready?", "unread": random.randint(0, 3)},
            {"id": "DM-3", "with": "@press",         "last_msg": "Press kit attached",         "unread": random.randint(0, 3)},
        ],
        "story_views":   random.randint(8_400, 64_000),
        "audience_top_countries": [
            {"country": "United States", "pct": round(random.uniform(18, 32), 1)},
            {"country": "India",         "pct": round(random.uniform(10, 22), 1)},
            {"country": "Germany",       "pct": round(random.uniform(6, 14), 1)},
            {"country": "Japan",         "pct": round(random.uniform(4, 10), 1)},
        ],
    }
    return _ok("instagram", "instagram", profile=profile)


# ════════════════════════════════════════════════════════════════════════════
# 4) TIKTOK
# ════════════════════════════════════════════════════════════════════════════

TT_SOUNDS = ["original - urb_studio", "Quantum Choir", "Drone Pilot 128bpm", "Mars Rover Lullaby", "Open Source Anthem"]
TT_CAPTIONS = [
    "POV: your drone learned obstacle avoidance overnight",
    "Would you trust a 6-axis arm to make your morning coffee? 🦾☕",
    "Quantum error correction explained in 22 seconds",
    "How a swarm of 200 drones renders Kanji in mid-air",
    "Day-in-the-life of a robotics intern",
    "We gave Mars rover music taste — here's what happened.",
]

def _tiktok_videos(n: int = 9):
    out = []
    for _ in range(n):
        out.append({
            "video_id":   f"TT-{random.randint(10**12, 10**13)}",
            "creator":    "@urb_studio",
            "thumbnail":  f"https://p16.tiktokcdn URB/{random.randint(1000,9999)}.jpg",
            "caption":    random.choice(TT_CAPTIONS),
            "hashtags":   ["#URBrobotics", "#TechTok", "#Robotics", "#AI", "#STEM"][:random.randint(2, 5)],
            "sound":      random.choice(TT_SOUNDS),
            "duration":   f"{random.randint(8, 60)}s",
            "plays":      random.randint(48_000, 28_000_000),
            "likes":      random.randint(2_400, 2_400_000),
            "comments":   random.randint(48, 28_000),
            "shares":     random.randint(120, 180_000),
            "saves":      random.randint(80, 64_000),
            "engagement": _vk_engagement(),
            "is_viral":   random.random() < 0.18,
            "is_duet":    random.random() < 0.10,
            "posted_at":  _ago(random.randint(30, 60 * 60 * 8)),
        })
    return out

@router.post("/tiktok")
async def social_tiktok(req: SocialRequest):
    out = {
        "account": {
            "handle":   "@urb_studio",
            "followers": "1.18M",
            "following":  "112",
            "verified": True,
            "bio":      "Tech that's sentient, but kind about it 🌊🤖",
        },
        "for_you_feed": _tiktok_videos(9),
        "trending_hashtags": [
            {"tag": "#URBrobotics",  "views": f"{random.randint(8, 42)}M"},
            {"tag": "#DroneSwarm",   "views": f"{random.randint(8, 42)}M"},
            {"tag": "#MarsRover",    "views": f"{random.randint(8, 42)}M"},
            {"tag": "#QuantumTok",   "views": f"{random.randint(8, 42)}M"},
            {"tag": "#OpenSource",   "views": f"{random.randint(8, 42)}M"},
        ],
        "sounds_rising": [TT_SOUNDS[:2] + TT_SOUNDS[2:]][:3],
        "creator_analytics": {
            "avg_watch_time_s":    round(random.uniform(11, 25), 1),
            "completion_rate":     round(random.uniform(0.62, 0.92), 3),
            "trailing_engagement": round(random.uniform(0.06, 0.21), 3),
            "vpm_area_score":      round(random.uniform(72, 98), 1),
            "live_followers":      random.randint(120, 4_800),
        },
    }
    return _ok("tiktok", "tiktok", **out)


# ════════════════════════════════════════════════════════════════════════════
# 5) TWITTER (X)
# ════════════════════════════════════════════════════════════════════════════

TW_PROMPTS = [
    "Just hit a 99.97% fidelity on the 1024-qubit entanglement run.",
    "Open-sourcing the URB coordinate frame today. PRs welcome 🦾",
    "Hiring: Senior Robotics Engineers (mission ops, Tokyo / remote).",
    "Mars rover now self-correlating dust-devil predictions 4s ahead.",
    "Should we open a community Discord? RT 👍 for yes",
    "Live: drone swarm rehearsal over Tokyo bay — watch below ⬇️",
]
TW_TRENDS = ["#URBrobotics", "#MarsMission", "#DroneSwarm", "#OpenSource", "#QuantumComputing", "#AGI"]

def _twitter_tweets(n: int = 8):
    out = []
    for i in range(n):
        retweets = random.randint(0, 12_400)
        quoted   = random.random() < 0.2
        out.append({
            "tweet_id":       f"TW-{random.randint(10**15, 10**16)}",
            "author":         "@URBRobotics",
            "author_avatar":  f"#{''.join(random.choices('0123456789abcdef', k=6))}",
            "text":           random.choice(TW_PROMPTS),
            "media":          "image" if random.random() < 0.4 else None,
            "likes":          random.randint(120, 84_000),
            "retweets":       retweets,
            "replies":        random.randint(2, 2_400),
            "quotes":         random.randint(0, 980) if quoted else 0,
            "views":          random.randint(2_400, 1_400_000),
            "is_thread_root": (i == 0),
            "thread_length":  random.randint(0, 8),
            "has_spaces":     random.random() < 0.10,
            "posted_at":      _ago(random.randint(2, 60 * 18)),
        })
    return out

@router.post("/twitter")
async def social_twitter(req: SocialRequest):
    out = {
        "account": {
            "handle":       "@URBRobotics",
            "display_name": "Universal Robotics Brain",
            "followers":    "212K",
            "following":    "184",
            "verified":     True,
            "blue_verified": True,
            "bio":          "Building the operating system for autonomous systems. 🤖🛰️",
            "location":     "Multiverse",
        },
        "home_timeline":      _twitter_tweets(8),
        "trending_worldwide": TW_TRENDS,
        "spaces_live": [
            {"space_id": "S-1", "title": "Drone swarm Q&A",     "host": "@URBRobotics", "listening": random.randint(120, 6_400)},
            {"space_id": "S-2", "title": "Open-source AMA",     "host": "@URBRobotics", "listening": random.randint(120, 6_400)},
        ],
        "dms": [
            {"id": "DM-1", "with": "@investor.jane",  "preview": "term sheet",  "unread": random.randint(0, 3)},
            {"id": "DM-2", "with": "@press",           "preview": "press kit",   "unread": random.randint(0, 3)},
            {"id": "DM-3", "with": "@sarah.k",         "preview": "calendar OK", "unread": random.randint(0, 3)},
        ],
        "analytics_28d": {
            "impressions_m":       round(random.uniform(2.4, 12.4), 1),
            "engagement_rate":     round(random.uniform(0.018, 0.12), 3),
            "profile_visits_28d":  random.randint(48_000, 410_000),
            "mentions":            random.randint(420, 4_800),
            "followers_gained_28d": random.randint(800, 18_400),
        }
    }
    return _ok("twitter", "twitter", **out)


# ════════════════════════════════════════════════════════════════════════════
# 6) SLACK
# ════════════════════════════════════════════════════════════════════════════

SLACK_CHANNELS = [
    {"id": "C-mission",  "name": "#mission-control",  "topic": "URB live ops",       "members": 120, "unread_total": 42, "is_private": False, "kind": "channel"},
    {"id": "C-eng",      "name": "#engineering",      "topic": "Build & deploy",      "members": 84,  "unread_total": 18, "is_private": False, "kind": "channel"},
    {"id": "C-quantum",  "name": "#quantum-lab",      "topic": "Quantum runs",        "members": 36,  "unread_total": 8,  "is_private": True,  "kind": "channel"},
    {"id": "C-swarm",    "name": "#swarm-ops",        "topic": "Drone rehearsals",    "members": 22,  "unread_total": 6,  "is_private": False, "kind": "channel"},
    {"id": "C-incs",     "name": "#incidents",        "topic": "Postmortems only",    "members": 14,  "unread_total": 3,  "is_private": False, "kind": "channel"},
    {"id": "D-sarah",    "name": "@sarah.kim",        "topic": "DM",                  "members": 2,   "unread_total": 2,  "is_private": True,  "kind": "im"},
    {"id": "D-press",    "name": "@press-team",       "topic": "DM",                  "members": 2,   "unread_total": 0,  "is_private": True,  "kind": "im"},
]

SLACK_THREAD = [
    {"author": "@mission.bot", "ts": _ago(120), "text": "🟢 Fleet heartbeat OK across 247 units.", "reactions": ["🚦:4", "✅:2"]},
    {"author": "@sarah.kim",   "ts": _ago(95),  "text": "Quantum run #47 is up — looks clean.",     "reactions": ["🧪:3"]},
    {"author": "@alex.chen",   "ts": _ago(60),  "text": "Deploying firmware 4.2.1 to staging now.", "reactions": ["🚀:5", "👀:2"]},
    {"author": "@mission.bot", "ts": _ago(20),  "text": "[ALERT] Battery anomaly on swarm-12, paging on-call.", "reactions": ["⚠️:7"]},
    {"author": "@ops.nakamura","ts": _ago(8),   "text": "Paged. Investigating.", "reactions": ["🔧:2"]},
]

@router.post("/slack")
async def social_slack(req: SocialRequest):
    workspace = {
        "workspace":      "URB HQ",
        "user":           "@you",
        "status":         random.choice(["🟢 Online", "🟡 In meeting", "🔴 DND"]),
        "channels":       SLACK_CHANNELS,
        "active_thread":  {
            "channel":  "#mission-control",
            "messages": SLACK_THREAD,
            "pinned_count": random.randint(0, 7),
        },
        "unreads_by_channel": {ch["name"]: ch["unread_total"] for ch in SLACK_CHANNELS},
        "huddle_running": random.choice([None, {"call_id": "H-42", "with": ["@sarah", "@alex"], "duration_s": random.randint(120, 1800)}]),
        "canvases": random.randint(2, 18),
        "files_shared_24h": random.randint(4, 84),
        "workflows": [
            {"name": "Deploy-bot",      "runs_24h": random.randint(8, 42),  "ok_pct": round(random.uniform(0.92, 1.0), 3)},
            {"name": "Standup-bot",     "runs_24h": 1,                     "ok_pct": 1.0},
            {"name": "Heartbeat-bot",   "runs_24h": random.randint(280, 1440), "ok_pct": round(random.uniform(0.985, 1.0), 3)},
        ],
    }
    return _ok("slack", "slack", workspace=workspace)


# ════════════════════════════════════════════════════════════════════════════
# 7) MICROSOFT TEAMS
# ════════════════════════════════════════════════════════════════════════════

@router.post("/teams")
async def social_teams(req: SocialRequest):
    out = {
        "tenant":          "URB Org",
        "user":            "Alex Chen",
        "status":          random.choice(["Available", "Busy", "In a call", "Away"]),
        "teams": [
            {"id": "T-Mission", "name": "Mission Command",  "channels": 12, "members": 64},
            {"id": "T-Eng",     "name": "Engineering",       "channels": 28, "members": 142},
            {"id": "T-Quant",   "name": "Quantum Research",  "channels": 6,  "members": 22},
        ],
        "channels": [
            {"id": "G-1", "name": "General",     "team": "Mission Command", "unread": random.randint(0, 9)},
            {"id": "G-2", "name": "Postmortems", "team": "Mission Command", "unread": random.randint(0, 9)},
            {"id": "G-3", "name": "Standups",    "team": "Engineering",     "unread": random.randint(0, 9)},
            {"id": "G-4", "name": "Releases",    "team": "Engineering",     "unread": random.randint(0, 9)},
        ],
        "meetings_today": [
            {"id": "M-1", "title": "Daily Standup",          "time": "09:00", "duration_min": 15, "attendees": random.randint(4, 24)},
            {"id": "M-2", "title": "Quantum Run Review",     "time": "11:00", "duration_min": 45, "attendees": random.randint(4, 24)},
            {"id": "M-3", "title": "Mission Replay",         "time": "15:00", "duration_min": 60, "attendees": random.randint(4, 24)},
        ],
        "calls_recent": [
            {"id": "C-1", "with": "Sarah Kim", "kind": "video", "duration_min": random.randint(5, 60), "missed": False},
            {"id": "C-2", "with": "James W.",  "kind": "audio", "duration_min": random.randint(5, 60), "missed": True},
        ],
        "files_recent": [
            {"id": "F-1", "name": "Q3-mission-report.pptx", "size_kb": random.randint(120, 8_000), "shared_by": "@sarah"},
            {"id": "F-2", "name": "Quantum_results.xlsx",   "size_kb": random.randint(120, 8_000), "shared_by": "@alex"},
            {"id": "F-3", "name": "Firmware_release.pdf",   "size_kb": random.randint(120, 8_000), "shared_by": "@ops"},
        ],
        "activity_feed": [
            {"kind": "mention",  "where": "Mission Command > Postmortems", "by": "@sarah", "minutes_ago": random.randint(2, 60)},
            {"kind": "reaction", "where": "Engineering > Releases",        "by": "@alex",  "minutes_ago": random.randint(2, 60)},
            {"kind": "file",     "where": "Quantum Research > Results",     "by": "@alex",  "minutes_ago": random.randint(2, 60)},
        ],
    }
    return _ok("teams", "teams", **out)


# ════════════════════════════════════════════════════════════════════════════
# 8) SKYPE
# ════════════════════════════════════════════════════════════════════════════

@router.post("/skype")
async def social_skype(req: SocialRequest):
    out = {
        "user": "@urb_skype",
        "status": random.choice(["🟢 Online", "🔵 Away", "🟡 Do not disturb", "⚫ Invisible"]),
        "balance_usd": round(random.uniform(2.5, 18.0), 2),
        "chats": [
            {"id": "C-1", "with": "Maria Santos",     "last_msg": "Sent the deck",     "unread": random.randint(0, 4)},
            {"id": "C-2", "with": "Dr. Patel",        "last_msg": "Quantum fidelity ✅","unread": random.randint(0, 4)},
            {"id": "C-3", "with": "Mission Control",  "last_msg": "Acquisition OK",    "unread": random.randint(0, 4)},
        ],
        "contacts": [
            {"id": "P-1", "name": "Dr. Patel",        "status": "online"},
            {"id": "P-2", "name": "Maria Santos",     "status": "busy"},
            {"id": "P-3", "name": "James Wright",     "status": "online"},
            {"id": "P-4", "name": "Dr. Nakamura",     "status": "offline"},
            {"id": "P-5", "name": "Press desk",       "status": "online"},
        ],
        "calls_recent": [
            {"id": "C-1", "with": "Dr. Patel",        "kind": "video", "direction": "outgoing", "duration_sec": random.randint(60, 4_200), "minutes_ago": random.randint(2, 600)},
            {"id": "C-2", "with": "James Wright",     "kind": "voice", "direction": "incoming", "duration_sec": random.randint(60, 4_200), "minutes_ago": random.randint(2, 600)},
            {"id": "C-3", "with": "Maria Santos",     "kind": "missed", "direction": "missed",   "duration_sec": 0,                       "minutes_ago": random.randint(2, 600)},
        ],
        "voicemail_count": random.randint(0, 4),
        "credits_sip_min_left": random.randint(20, 1_500),
    }
    return _ok("skype", "skype", **out)


# ════════════════════════════════════════════════════════════════════════════
# 9) DISCORD
# ════════════════════════════════════════════════════════════════════════════

@router.post("/discord")
async def social_discord(req: SocialRequest):
    out = {
        "user":   "@alex.chen",
        "servers": [
            {"id": "S-URB", "name": "URB Community",   "members": random.randint(8_000, 42_000), "online": random.randint(800, 6_400),
             "channels": random.randint(8, 32), "boosts": random.randint(2, 30)},
            {"id": "S-DEV", "name": "URB Devs",         "members": random.randint(1_200, 8_400), "online": random.randint(120, 2_400),
             "channels": random.randint(8, 32), "boosts": random.randint(2, 30)},
            {"id": "S-OPN", "name": "Open Source Guild","members": random.randint(800, 4_800),   "online": random.randint(80, 1_200),
             "channels": random.randint(8, 32), "boosts": random.randint(2, 30)},
        ],
        "channels": [
            {"id": "C-1", "server": "URB Community", "name": "#general",      "unread": random.randint(0, 9), "kind": "text"},
            {"id": "C-2", "server": "URB Community", "name": "#releases",     "unread": random.randint(0, 9), "kind": "text"},
            {"id": "C-3", "server": "URB Community", "name": "#quantum",      "unread": random.randint(0, 9), "kind": "text"},
            {"id": "C-4", "server": "URB Devs",      "name": "#dev-log",      "unread": random.randint(0, 9), "kind": "text"},
            {"id": "C-5", "server": "URB Devs",      "name": "🔊 voice · war-room", "unread": 0,                "kind": "voice"},
        ],
        "active_voice": [
            {"channel": "🔊 war-room", "members": ["@alex", "@sarah", "@mission.bot"], "listeners": random.randint(80, 1_200)},
        ],
        "events_upcoming": [
            {"id": "E-1", "name": "Open Office Hours",       "starts_in_min": random.randint(15, 480), "interested": random.randint(80, 1_200)},
            {"id": "E-2", "name": "Community Show & Tell",   "starts_in_min": random.randint(15, 480), "interested": random.randint(80, 1_200)},
        ],
        "bot_apps": [
            {"name": "MissionBot",       "calls_24h": random.randint(800, 9_400)},
            {"name": "Moderation AI v9", "calls_24h": random.randint(80,  1_200)},
            {"name": "CaptionGen",       "calls_24h": random.randint(8,   420)},
        ],
    }
    return _ok("discord", "discord", **out)


# ════════════════════════════════════════════════════════════════════════════
# 10) WHATSAPP
# ════════════════════════════════════════════════════════════════════════════

@router.post("/whatsapp")
async def social_whatsapp(req: SocialRequest):
    out = {
        "business_account":       "URB Business",
        "verified_green_tick":    True,
        "status_business_text":   "🟢 Available · Reply within 1h",
        "chats": [
            {"id": "CH-1", "with": "Sarah Kim",        "last_msg": "Quantum fidelity ✅",           "unread": random.randint(0, 3),       "minutes_ago": random.randint(1, 600)},
            {"id": "CH-2", "with": "Mission Control",  "last_msg": "Battery swap completed",          "unread": random.randint(0, 3),       "minutes_ago": random.randint(1, 600)},
            {"id": "CH-3", "with": "Press Desk",        "last_msg": "Press kit PDF sent 📎",         "unread": random.randint(0, 3),       "minutes_ago": random.randint(1, 600)},
            {"id": "GR-1", "with": "Engineering Pod",   "last_msg": "Standup at 09:00",              "unread": random.randint(0, 12),      "minutes_ago": random.randint(1, 600), "kind": "group"},
        ],
        "broadcast_lists": [
            {"id": "BL-1", "name": "Investors",     "subscribers": random.randint(80, 480)},
            {"id": "BL-2", "name": "Press",         "subscribers": random.randint(80, 480)},
            {"id": "BL-3", "name": "Early-access",  "subscribers": random.randint(80, 480)},
        ],
        "business_inbox_24h": {
            "received":  random.randint(20, 280),
            "resolved":  random.randint(15, 240),
            "pending":   random.randint(0, 40),
            "avg_first_reply_min": round(random.uniform(2, 28), 1),
        },
        "catalog_items": [
            {"id": "P-1", "name": "URB Position Controller SDK", "price_usd": 0,    "category": "Open Source"},
            {"id": "P-2", "name": "URB Robotics Tee",            "price_usd": 24,   "category": "Merch"},
            {"id": "P-3", "name": "URB Annual Subscription",     "price_usd": 199,  "category": "Service"},
        ],
    }
    return _ok("whatsapp", "whatsapp", **out)


# ════════════════════════════════════════════════════════════════════════════
# 11) TELEGRAM
# ════════════════════════════════════════════════════════════════════════════

@router.post("/telegram")
async def social_telegram(req: SocialRequest):
    out = {
        "bot":     "@URBro_bot",
        "bot_id":  "@URBro_bot",
        "user":    "Alex Chen",
        "chats": [
            {"id": "C-1", "type": "private",    "name": "Sarah Kim",      "last_msg": "ack",          "unread": random.randint(0, 3)},
            {"id": "C-2", "type": "private",    "name": "Mission Bot",    "last_msg": "[alert] 🌡️",   "unread": random.randint(0, 3)},
            {"id": "C-3", "type": "group",      "name": "URB Eng Pod",     "last_msg": "deploy ok 🚀",  "unread": random.randint(0, 12)},
            {"id": "C-4", "type": "channel",    "name": "URB Official",    "last_msg": "New release v4.2.1",  "subscribers": random.randint(2_400, 84_000)},
        ],
        "channels_owned": [
            {"id": "CH-1", "name": "URB Releases",   "subscribers": random.randint(2_400, 84_000), "posts_24h": random.randint(0, 6)},
            {"id": "CH-2", "name": "URB MissionOps", "subscribers": random.randint(2_400, 84_000), "posts_24h": random.randint(0, 6)},
        ],
        "bot_analytics_24h": {
            "active_users":   random.randint(120, 6_800),
            "messages_in":    random.randint(800, 24_000),
            "messages_out":   random.randint(800, 24_000),
            "commands_run":   random.randint(80, 4_800),
            "funcs_used":     [{"name": "/start", "calls": random.randint(2, 240)},
                               {"name": "/deploy", "calls": random.randint(2, 240)},
                               {"name": "/status", "calls": random.randint(2, 240)}],
            "uptime_pct":     round(random.uniform(0.985, 1.0), 4),
        },
        "stickers_packs_top": ["URB-Robots-v1", "Quantum-Cool", "Mars-Rover-Mood"],
    }
    return _ok("telegram", "telegram", **out)

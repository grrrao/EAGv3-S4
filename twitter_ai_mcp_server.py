"""
AI Voices MCP Server — companion to TwitterAIVoicesAgent.py.

Fetches recent posts from top AI voices via their RSS/Atom feeds
(Substack, personal blogs, org blogs) instead of scraping Twitter.

Tools:
  get_top_ai_voices          — return a curated list of top AI voices with RSS feed URLs
  save_voices_to_file        — persist the list to ai_top_voices.txt
  fetch_recent_posts         — pull posts from each feed published in the last N days
  generate_and_serve_timeline — build a Prefab timeline app and start the dev server
  save_selected_posts        — write chosen posts (1-based indices) to saved_posts.txt
  stop_timeline_server       — kill the running Prefab server process

Intermediate files (written to same directory as this script):
  ai_voices_raw.json         — curated voice/feed list
  ai_top_voices.txt          — human-readable voice list
  scraped_posts.json         — all fetched posts
  twitter_timeline_app.py    — generated Prefab app
  saved_posts.txt            — user-saved posts

Run (stdio — the agent launches this automatically):
  python twitter_ai_mcp_server.py

Dependencies:
  pip install "mcp[cli]" feedparser prefab-ui python-dotenv
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("AIVoicesServer")

HERE       = Path(__file__).parent
VOICES_RAW = HERE / "ai_voices_raw.json"
VOICES_TXT = HERE / "ai_top_voices.txt"
POSTS_JSON = HERE / "scraped_posts.json"
TIMELINE   = HERE / "twitter_timeline_app.py"
SAVED_TXT  = HERE / "saved_posts.txt"
PREFAB_LOG = HERE / "prefab_timeline.log"

_pserver: subprocess.Popen | None = None
_plog = None

# ---------------------------------------------------------------------------
# Curated RSS source list
# Edit this list to add / remove sources.
# ---------------------------------------------------------------------------

_VOICES = [
    {
        "name":        "Ethan Mollick",
        "handle":      "emollick",
        "feed_url":    "https://www.oneusefulthing.org/feed",
        "description": "Wharton professor — practical AI in work and education (Substack)",
    },
    {
        "name":        "Latent Space (swyx & Alessio)",
        "handle":      "swyx",
        "feed_url":    "https://www.latent.space/feed",
        "description": "AI engineer podcast and newsletter — trends and deep dives (Substack)",
    },
    {
        "name":        "Sebastian Raschka",
        "handle":      "rasbt",
        "feed_url":    "https://magazine.sebastianraschka.com/feed",
        "description": "ML researcher — practical deep learning and LLM tutorials (Substack)",
    },
    {
        "name":        "Gary Marcus",
        "handle":      "GaryMarcus",
        "feed_url":    "https://garymarcus.substack.com/feed",
        "description": "NYU professor — AI criticism and neurosymbolic approaches (Substack)",
    },
    {
        "name":        "The Batch — Andrew Ng",
        "handle":      "AndrewYNg",
        "feed_url":    "https://www.deeplearning.ai/the-batch/feed/",
        "description": "Weekly AI news digest from deeplearning.ai",
    },
    {
        "name":        "Simon Willison",
        "handle":      "simonw",
        "feed_url":    "https://simonwillison.net/atom/everything/",
        "description": "Developer and tool builder — hands-on LLM exploration and TILs",
    },
    {
        "name":        "Import AI — Jack Clark",
        "handle":      "jackclark",
        "feed_url":    "https://jack-clark.net/feed/",
        "description": "Weekly AI research digest from former OpenAI policy head",
    },
    {
        "name":        "The Gradient",
        "handle":      "thegradient",
        "feed_url":    "https://thegradient.pub/rss/",
        "description": "Long-form AI research commentary and interviews",
    },
    {
        "name":        "HuggingFace Blog",
        "handle":      "huggingface",
        "feed_url":    "https://huggingface.co/blog/feed.xml",
        "description": "Open-source ML tools, model releases, and research from HuggingFace",
    },
    {
        "name":        "Google DeepMind Blog",
        "handle":      "deepmind",
        "feed_url":    "https://deepmind.google/blog/rss.xml",
        "description": "Research updates and announcements from Google DeepMind",
    },
    {
        "name":        "MIT Technology Review — AI",
        "handle":      "technologyreview",
        "feed_url":    "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
        "description": "Mainstream AI coverage, policy, and societal impact",
    },
    {
        "name":        "Ben's Bites",
        "handle":      "bensbites",
        "feed_url":    "https://bensbites.beehiiv.com/feed",
        "description": "Daily AI news digest — products, research, and industry moves",
    },
    {
        "name":        "Last Week in AI",
        "handle":      "lastweekinai",
        "feed_url":    "https://lastweekinai.substack.com/feed",
        "description": "Curated weekly AI news and paper summaries (Substack)",
    },
    {
        "name":        "Ahead of AI — Sebastian Raschka",
        "handle":      "aheadofai",
        "feed_url":    "https://magazine.sebastianraschka.com/feed",
        "description": "In-depth ML research paper reviews and tutorials",
    },
    {
        "name":        "Interconnects — Nathan Lambert",
        "handle":      "natolambert",
        "feed_url":    "https://www.interconnects.ai/feed",
        "description": "RLHF, alignment, and LLM research commentary (Substack)",
    },
]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _strip_html(text: str) -> str:
    """Remove HTML tags and normalise whitespace."""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _parse_struct_time(st) -> datetime | None:
    """Convert a feedparser time_struct (UTC) to a timezone-aware datetime."""
    if st is None:
        return None
    try:
        return datetime(*st[:6], tzinfo=timezone.utc)
    except Exception:
        return None


def _fetch_feed(source: dict, days: int) -> list[dict]:
    """Pull entries from one RSS/Atom feed published within the last `days` days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    try:
        feed = feedparser.parse(source["feed_url"])
    except Exception:
        return []

    # bozo == True means the feed had parse errors — still try entries if any exist
    posts: list[dict] = []
    for entry in feed.entries:
        pub_st = entry.get("published_parsed") or entry.get("updated_parsed")
        dt = _parse_struct_time(pub_st)
        if dt and dt < cutoff:
            continue  # older than the window — skip

        title   = _strip_html(entry.get("title", ""))
        summary = _strip_html(entry.get("summary", entry.get("content", [{}])[0].get("value", "")))[:400]
        text    = f"{title}\n{summary}".strip() if summary else title

        posts.append({
            "handle":   source["handle"],
            "name":     source["name"],
            "text":     text,
            "date":     entry.get("published", entry.get("updated", "")),
            "url":      entry.get("link", source["feed_url"]),
            # RSS feeds don't carry engagement metrics
            "likes":    "—",
            "retweets": "—",
            "comments": "—",
        })

    return posts


def _build_timeline_source(posts: list[dict]) -> str:
    """Generate a Prefab Python app that renders the RSS post timeline."""

    def esc(s: str) -> str:
        return (
            str(s)
            .replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", " ")
            .replace("\r", "")
        )

    initial_state = {f"saved_{i}": False for i in range(len(posts))}

    lines = [
        "from prefab_ui.app import PrefabApp",
        "from prefab_ui.components import (",
        "    Badge, Card, CardContent, CardHeader, CardTitle,",
        "    Checkbox, Column, Muted, Row, H3, Text,",
        ")",
        "",
        f"initial_state = {initial_state!r}",
        "",
        'with PrefabApp(state=initial_state, css_class="max-w-3xl mx-auto p-4") as app:',
        "    with Card():",
        "        with CardHeader():",
        '            CardTitle("AI Voices — Recent Posts")',
        f'            Muted("Last 3 days — {len(posts)} posts from RSS feeds · check boxes to mark for saving")',
        "        with CardContent():",
        "            with Column(gap=4):",
    ]

    if not posts:
        lines += [
            '                Muted("No posts found in the last 3 days — feeds may be slow to update.")',
            '                Muted("Press Enter in the terminal to skip saving.")',
        ]
    else:
        for i, post in enumerate(posts):
            name   = esc(post.get("name",   post.get("handle", "")))
            text   = esc(post.get("text",   ""))[:300]
            date   = esc(post.get("date",   ""))[:40]
            url    = esc(post.get("url",    ""))

            lines += [
                f"                # Post {i + 1}",
                "                with Card():",
                "                    with CardContent():",
                "                        with Column(gap=2):",
                "                            with Row(gap=3):",
                f'                                H3("#{i + 1}  {name}")',
                f'                                Badge("{date}", variant="default")',
                f'                            Text("{text}")',
                f'                            Muted("{url}")',
                "                            with Row(gap=2):",
                f'                                Checkbox(name="saved_{i}")',
                '                                Muted("Mark to save")',
            ]

    return "\n".join(lines) + "\n"


def _stop_server() -> None:
    global _pserver, _plog
    if _pserver is not None:
        _pserver.terminate()
        try:
            _pserver.wait(timeout=3)
        except subprocess.TimeoutExpired:
            _pserver.kill()
            _pserver.wait()
        _pserver = None
    if _plog is not None:
        _plog.close()
        _plog = None


# ---------------------------------------------------------------------------
# MCP tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_top_ai_voices() -> str:
    """Return a curated list of top AI voices with their RSS feed URLs.
    Saves the list to ai_voices_raw.json. No LLM call — instant.
    Edit the _VOICES constant in this file to customise the list.
    """
    VOICES_RAW.write_text(json.dumps(_VOICES, indent=2), encoding="utf-8")
    preview = ", ".join(v["name"] for v in _VOICES[:4])
    return (
        f"Loaded {len(_VOICES)} curated AI voices: {preview} and "
        f"{len(_VOICES) - 4} more. Saved to {VOICES_RAW.name}."
    )


@mcp.tool()
def save_voices_to_file() -> str:
    """Write the voices list from ai_voices_raw.json to ai_top_voices.txt in a readable format."""
    voices = json.loads(VOICES_RAW.read_text(encoding="utf-8"))
    header = (
        f"Top AI Voices — RSS Feed List\n"
        f"{'=' * 40}\n"
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
    )
    body = "".join(
        f"{i:2}. {v['name']}\n"
        f"    {v['description']}\n"
        f"    Feed: {v['feed_url']}\n\n"
        for i, v in enumerate(voices, 1)
    )
    VOICES_TXT.write_text(header + body, encoding="utf-8")
    return f"Saved {len(voices)} voices to {VOICES_TXT.name}."


@mcp.tool()
def fetch_recent_posts(days: int = 3) -> str:
    """Fetch posts published in the last `days` days from all RSS feeds in ai_voices_raw.json.
    Saves results to scraped_posts.json.
    """
    voices    = json.loads(VOICES_RAW.read_text(encoding="utf-8"))
    all_posts: list[dict] = []
    ok: list[str]         = []
    failed: list[str]     = []

    for source in voices:
        try:
            posts = _fetch_feed(source, days)
            all_posts.extend(posts)
            ok.append(source["name"])
        except Exception as e:
            failed.append(f"{source['name']}: {e}")

    POSTS_JSON.write_text(json.dumps(all_posts, indent=2), encoding="utf-8")
    msg = (
        f"Fetched {len(all_posts)} posts from {len(ok)}/{len(voices)} feeds "
        f"(last {days} days). Saved to {POSTS_JSON.name}."
    )
    if failed:
        msg += f" {len(failed)} feeds failed."
    return msg


@mcp.tool()
def generate_and_serve_timeline() -> str:
    """Build a Prefab timeline app from scraped_posts.json and start the dev server.
    The app is viewable at http://127.0.0.1:5175.
    """
    global _pserver, _plog

    posts = json.loads(POSTS_JSON.read_text(encoding="utf-8"))

    _stop_server()  # kill any previous run

    source = _build_timeline_source(posts)
    TIMELINE.write_text(source, encoding="utf-8")
    compile(source, "<twitter_timeline_app>", "exec")  # syntax-check before serving

    _plog    = open(PREFAB_LOG, "w", encoding="utf-8")
    _pserver = subprocess.Popen(
        ["prefab", "serve", str(TIMELINE)],
        cwd=HERE,
        stdout=_plog,
        stderr=subprocess.STDOUT,
    )
    time.sleep(2.0)  # give the server time to start

    return (
        f"Timeline generated with {len(posts)} posts. "
        f"Server running at http://127.0.0.1:5175 — open in your browser. "
        f"Use post numbers in the terminal to save."
    )


@mcp.tool()
def save_selected_posts(indices: str) -> str:
    """Save posts to saved_posts.txt.

    Args:
        indices: comma-separated 1-based post numbers (e.g. '1,3,5'),
                 'all' to save every post, or 'skip' / '' to save nothing.
    """
    posts = json.loads(POSTS_JSON.read_text(encoding="utf-8"))

    indices = indices.strip()
    if not indices or indices.lower() == "skip":
        return "No posts saved (skipped by user)."

    if indices.lower() == "all":
        selected = posts
    else:
        selected = []
        for token in indices.split(","):
            token = token.strip()
            if not token:
                continue
            try:
                idx = int(token) - 1  # 1-based → 0-based
                if 0 <= idx < len(posts):
                    selected.append(posts[idx])
            except ValueError:
                pass

    if not selected:
        return "No valid indices found — nothing saved."

    sep      = "\n" + "─" * 60 + "\n"
    existing = SAVED_TXT.read_text(encoding="utf-8").rstrip() if SAVED_TXT.exists() else ""
    entries  = []
    for p in selected:
        entries.append(
            f"{p.get('name', p.get('handle', '?'))} — {p.get('date', '')}\n"
            f"{p.get('text', '')}\n"
            f"URL: {p.get('url', '')}"
        )

    combined = sep.join(filter(None, [existing] + entries))
    SAVED_TXT.write_text(combined + "\n", encoding="utf-8")
    return f"Saved {len(selected)} post(s) to {SAVED_TXT.name}."


@mcp.tool()
def stop_timeline_server() -> str:
    """Stop the running Prefab timeline server."""
    if _pserver is None:
        return "No timeline server is currently running."
    _stop_server()
    return "Timeline server stopped."


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("AI Voices MCP Server starting (stdio)...", file=sys.stderr)
    mcp.run(transport="stdio")

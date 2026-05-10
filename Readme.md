# AI Voices Agent

An agentic system that tracks the top AI voices via their RSS feeds and newsletters, displays recent posts in an interactive Prefab timeline UI, and lets you save posts of interest to a local file — all orchestrated by a local Ollama LLM.

---

## Architecture

```
TwitterAIVoicesAgent.py          ←  you run this
        │
        │  stdio (MCP protocol)
        ▼
twitter_ai_mcp_server.py         ←  companion MCP server (auto-launched)
        │
        ├── Ollama (local LLM)   ←  routing agent decisions only
        ├── RSS/Atom feeds       ←  Substack, blogs, org blogs (no scraping)
        └── prefab serve         ←  renders the timeline UI in the browser
```

The agent follows the same **FUNCTION_CALL / FINAL_ANSWER** loop introduced in `AgenticMCPUsageOllama.py`. The only router is Ollama — no cloud LLM is required.

---

## Files

| File | Role |
|---|---|
| `TwitterAIVoicesAgent.py` | Agentic loop — connects to the MCP server, routes each step through Ollama |
| `twitter_ai_mcp_server.py` | MCP server — exposes 6 tools covering discovery, fetching, UI, and saving |
| `ai_voices_raw.json` | *(auto-created)* Curated JSON list of top AI voices with feed URLs |
| `ai_top_voices.txt` | *(auto-created)* Human-readable list of voices with descriptions and feed URLs |
| `scraped_posts.json` | *(auto-created)* All fetched posts from the last 3 days |
| `twitter_timeline_app.py` | *(auto-created)* Generated Prefab app rendered in the browser |
| `saved_posts.txt` | *(auto-created)* Posts you chose to save |
| `prefab_timeline.log` | *(auto-created)* Prefab server stdout/stderr log |

---

## Setup

```bash
# 1. Activate your virtual environment
pygo

# 2. Install dependencies
pip install "mcp[cli]" feedparser prefab-ui python-dotenv

# 3. Start Ollama (in a separate terminal)
ollama serve

# 4. Pull the model (first time only)
ollama pull gemma4:26b
```

Optional — create a `.env` file to override defaults:

```
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=gemma4:26b
```

---

## Running

```bash
python TwitterAIVoicesAgent.py
```

---

## Execution Flow

The agent runs autonomously through steps 1–4, then pauses to ask you which posts to save.

```
Step 1  get_top_ai_voices
        └─ Loads curated _VOICES list from the server (no LLM call, instant)
           Saves to ai_voices_raw.json

Step 2  save_voices_to_file
        └─ Formats and writes ai_top_voices.txt (names, descriptions, feed URLs)

Step 3  fetch_recent_posts (days=3)
        └─ Calls feedparser on each RSS/Atom feed URL
           Filters to entries published in the last 3 days
           Strips HTML from summaries
           Saves all posts to scraped_posts.json

Step 4  generate_and_serve_timeline
        └─ Generates twitter_timeline_app.py (Prefab DSL)
           Starts: prefab serve twitter_timeline_app.py
           Opens at: http://127.0.0.1:5175

--- PAUSE: agent asks you which posts to save ---
        └─ A numbered list of posts is printed in the terminal
           Enter: 1,3,5  (specific posts)  |  all  |  Enter (skip)

Step 5  save_selected_posts
        └─ Appends chosen posts to saved_posts.txt

Step 6  stop_timeline_server
        └─ Kills the Prefab process

Step 7  FINAL_ANSWER — agent summarises what it did
```

---

## MCP Server Tools

### `get_top_ai_voices()`
Returns a hardcoded curated list of 15 top AI voices — no LLM call, runs instantly. Each entry has `name`, `handle`, `feed_url`, and `description`. Saves to `ai_voices_raw.json`. Edit the `_VOICES` constant in `twitter_ai_mcp_server.py` to add or swap sources.

### `save_voices_to_file()`
Reads `ai_voices_raw.json` and writes a numbered, formatted list (including feed URLs) to `ai_top_voices.txt`.

### `fetch_recent_posts(days: int = 3)`
For each source in `ai_voices_raw.json`, calls `feedparser.parse(feed_url)` and filters entries to those published within the cutoff window. Strips HTML from summaries. Saves to `scraped_posts.json`. Failed feeds are skipped silently.

Current RSS sources (edit `_VOICES` in the server to change):

| Source | Feed |
|---|---|
| Ethan Mollick (One Useful Thing) | Substack |
| Latent Space (swyx) | Substack |
| Sebastian Raschka | Substack |
| Gary Marcus | Substack |
| The Batch — Andrew Ng | deeplearning.ai |
| Simon Willison | simonwillison.net |
| Import AI — Jack Clark | jack-clark.net |
| The Gradient | thegradient.pub |
| HuggingFace Blog | huggingface.co |
| Google DeepMind Blog | deepmind.google |
| MIT Technology Review AI | technologyreview.com |
| Ben's Bites | Beehiiv |
| Last Week in AI | Substack |
| Interconnects — Nathan Lambert | Substack |

### `generate_and_serve_timeline()`
Generates `twitter_timeline_app.py` — a Prefab UI where each post is a card showing:
- Post number, source name, and date badge
- Article title + summary excerpt (up to 300 chars, HTML stripped)
- Article URL
- A checkbox to mark the post (client-side state via Prefab's `SetState`)

Starts `prefab serve` as a subprocess on port 5175.

### `save_selected_posts(indices: str)`
Accepts a comma-separated string of 1-based post numbers (e.g. `"1,3,5"`), `"all"`, or `"skip"`. Appends the selected posts to `saved_posts.txt` with a visual separator between entries.

### `stop_timeline_server()`
Terminates the `prefab serve` subprocess cleanly.

---

## Prefab Timeline UI

The browser UI at `http://127.0.0.1:5175` shows:

```
┌──────────────────────────────────────────────┐
│  AI Voices — Recent Posts                    │
│  Last 3 days — N posts from RSS feeds        │
├──────────────────────────────────────────────┤
│  #1  Ethan Mollick        May 8, 2026        │
│  The surprising way AI changes…              │
│  https://oneusefulthing.org/p/...            │
│  ☐ Mark to save                              │
├──────────────────────────────────────────────┤
│  #2  Simon Willison       May 7, 2026        │
│  ...                                         │
└──────────────────────────────────────────────┘
```

Checkboxes are interactive (Prefab client-side state) but **actual saving is done via the terminal** — type the post numbers when prompted.

---

## Notes & Caveats

**RSS feed reliability** — Most Substack and blog RSS feeds are stable and publicly available. A few sources (e.g. DeepMind, MIT Tech Review) may require cookie consent or redirect. Failed feeds are skipped silently; the pipeline continues with whatever was fetched.

**No engagement metrics** — RSS feeds don't carry likes, retweets, or view counts. Those fields show `—` in the timeline.

**Adding sources** — Edit the `_VOICES` list in `twitter_ai_mcp_server.py`. Any valid RSS or Atom feed URL works. Substack feeds follow the pattern `https://<name>.substack.com/feed`.

**Model choice** — Tested with `gemma4:26b`. Smaller models may not reliably follow the `FUNCTION_CALL: tool_name|arg` protocol. If you see unexpected output, try a larger or instruction-tuned model.

**Saved posts are appended** — Each run appends to `saved_posts.txt` rather than overwriting it, so you accumulate posts across sessions. Delete the file to start fresh.

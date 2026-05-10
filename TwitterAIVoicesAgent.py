"""
AI Voices Agent — powered by Ollama (local LLM).

What it does:
  1. Loads a curated list of top AI voices (blogs, newsletters, Substacks)
  2. Saves the list to ai_top_voices.txt
  3. Fetches their posts from the last 3 days via RSS/Atom feeds
  4. Renders a Prefab timeline app at http://127.0.0.1:5175
  5. Asks you which posts to save, then writes them to saved_posts.txt

Same agentic-loop structure as AgenticMCPUsageOllama.py.
The companion MCP server is twitter_ai_mcp_server.py.

Setup:
  pip install "mcp[cli]" feedparser prefab-ui python-dotenv
  ollama serve
  ollama pull gemma4:26b   # or set OLLAMA_MODEL in .env

Run (from the s4_code directory):
  python TwitterAIVoicesAgent.py

Optional .env keys:
  OLLAMA_HOST=http://localhost:11434
  OLLAMA_MODEL=gemma4:26b
"""

import asyncio
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE       = Path(__file__).parent
POSTS_JSON = HERE / "scraped_posts.json"

load_dotenv(dotenv_path=HERE / ".env")

OLLAMA_HOST  = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma2:9b")

MAX_ITERATIONS = 12
LLM_TIMEOUT    = 180


# ---------------------------------------------------------------------------
# LLM call (blocking → run in executor so the event loop stays free)
# ---------------------------------------------------------------------------

def call_ollama(prompt: str) -> str:
    try:
        r = requests.post(
            f"{OLLAMA_HOST}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1},
            },
            timeout=LLM_TIMEOUT,
        )
        r.raise_for_status()
        return r.json()["response"]
    except requests.ConnectionError:
        raise RuntimeError(
            f"Cannot reach Ollama at {OLLAMA_HOST}. "
            "Is the server running? Try: ollama serve"
        )
    except requests.HTTPError as e:
        raise RuntimeError(
            f"Ollama API error: {e}. "
            f"Did you pull the model? Try: ollama pull {OLLAMA_MODEL}"
        )


async def generate(prompt: str) -> str:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, call_ollama, prompt)


# ---------------------------------------------------------------------------
# Tool introspection helpers
# ---------------------------------------------------------------------------

def describe_tools(tools) -> str:
    lines = []
    for i, t in enumerate(tools, 1):
        props  = (t.inputSchema or {}).get("properties", {})
        params = (
            ", ".join(f"{n}: {p.get('type', '?')}" for n, p in props.items())
            or "no params"
        )
        lines.append(f"{i}. {t.name}({params}) — {t.description or ''}")
    return "\n".join(lines)


def coerce(value: str, schema_type: str):
    # Strip 'key=' prefix if the LLM uses keyword syntax (e.g. 'days=3' → '3')
    if "=" in value:
        value = value.split("=", 1)[1].strip()
    if schema_type == "integer":
        return int(value)
    if schema_type == "number":
        return float(value)
    if schema_type == "boolean":
        return value.lower() in ("true", "1", "yes")
    return value


def first_directive(text: str) -> str:
    """Extract the first FUNCTION_CALL or FINAL_ANSWER line from model output.
    Local models sometimes pad with extra prose — this keeps parsing robust.
    """
    for line in (text or "").splitlines():
        s = line.strip().lstrip("`").lstrip()
        if s.startswith("FUNCTION_CALL:") or s.startswith("FINAL_ANSWER:"):
            return s
    return (text or "").strip()


# ---------------------------------------------------------------------------
# User interaction helpers
# ---------------------------------------------------------------------------

def _print_posts_for_selection() -> None:
    """Print the scraped posts numbered so the user can choose which to save."""
    if not POSTS_JSON.exists():
        print("(scraped_posts.json not found)")
        return
    posts = json.loads(POSTS_JSON.read_text(encoding="utf-8"))
    if not posts:
        print("(no posts were scraped)")
        return

    print(f"\n{'─' * 64}")
    print(f"  {len(posts)} POSTS AVAILABLE — choose which to save")
    print(f"{'─' * 64}")
    for i, p in enumerate(posts, 1):
        preview = (p.get("text") or "")[:90].replace("\n", " ")
        print(f"  [{i:2}] @{p.get('handle', '?'):<20} {preview}")
    print(f"{'─' * 64}\n")


def _ask_user_selection() -> str:
    """Prompt the user for post selection after the timeline is shown."""
    print("=" * 64)
    print("  Timeline open at http://127.0.0.1:5175")
    print("  Browse posts above or in your browser.")
    print()
    print("  Enter post numbers to save (e.g.  1,3,5 )")
    print("  or 'all' to save everything, or press Enter to skip:")
    print("=" * 64)
    try:
        choice = input("  Your selection: ").strip()
    except (EOFError, KeyboardInterrupt):
        choice = "skip"
    return choice or "skip"


# ---------------------------------------------------------------------------
# Main agentic loop
# ---------------------------------------------------------------------------

async def main() -> None:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["twitter_ai_mcp_server.py"],
        cwd=str(HERE),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print(f"Connected to twitter_ai_mcp_server — routing via Ollama ({OLLAMA_MODEL})")

            tools      = (await session.list_tools()).tools
            tools_desc = describe_tools(tools)
            print(f"Loaded {len(tools)} tools\n")

            system_prompt = f"""You are an AI research agent that tracks top voices in AI via their RSS feeds and newsletters.

Solve the task by calling tools ONE AT A TIME and observing their results.

Available tools:
{tools_desc}

Respond with EXACTLY ONE line in one of these two formats:
  FUNCTION_CALL: tool_name|arg1|arg2|...
  FINAL_ANSWER: <short natural-language summary of what you accomplished>

Rules:
- Output only the single directive line — no prose, no markdown, no code fences.
- Provide arguments in the exact order listed in the tool signature.
- Do not invent tools that are not listed above.
- After each FUNCTION_CALL you receive the tool result; use it to decide the next step.

The correct execution order is:
  1. get_top_ai_voices
  2. save_voices_to_file
  3. fetch_recent_posts   (pass days=3)
  4. generate_and_serve_timeline
  [The agent harness will collect the user's post selection here]
  5. save_selected_posts   (pass the user's selection string, e.g. "1,3,5" or "skip")
  6. stop_timeline_server
  7. FINAL_ANSWER

When the task is fully done, emit FINAL_ANSWER with a brief summary.
"""

            task = (
                "Load the top AI voices list, save it to a file, "
                "fetch their posts from the last 3 days via RSS feeds, show a Prefab timeline UI "
                "so the user can browse them, then save the posts the user selects."
            )

            history: list[str] = []
            user_selection: str = ""  # filled after timeline is shown

            for iteration in range(1, MAX_ITERATIONS + 1):
                print(f"\n--- Iteration {iteration} ---")

                context = "\n".join(history) if history else "(no prior steps)"
                selection_hint = (
                    f"\nUser post selection for save_selected_posts: {user_selection!r}\n"
                    if user_selection else ""
                )

                prompt = (
                    f"{system_prompt}\n"
                    f"Task: {task}\n\n"
                    f"Previous steps:\n{context}\n"
                    f"{selection_hint}\n"
                    f"What is your next single action?"
                )

                try:
                    raw = await generate(prompt)
                except Exception as e:
                    print(f"Ollama error: {e}")
                    break

                text = first_directive(raw)
                print(f"LLM: {text}")

                if text.startswith("FINAL_ANSWER:"):
                    print("\n=== Agent complete ===")
                    print(text)
                    break

                if not text.startswith("FUNCTION_CALL:"):
                    print("Unexpected response format — stopping.")
                    print(f"Raw model output:\n{raw}")
                    break

                _, call  = text.split(":", 1)
                parts    = [p.strip() for p in call.split("|")]
                func_name, raw_args = parts[0], parts[1:]
                
                # Strip trailing parentheses if the LLM mistakenly includes them
                func_name = func_name.split("(")[0].strip()

                tool = next((t for t in tools if t.name == func_name), None)
                if tool is None:
                    msg = f"Unknown tool: {func_name!r}"
                    print(msg)
                    history.append(f"Iteration {iteration}: {msg}")
                    continue

                props = (tool.inputSchema or {}).get("properties", {})

                # Build arguments — support both positional ('3') and named ('days=3') arg formats
                arguments: dict = {}
                named_args: dict[str, str] = {}   # key=value pairs from LLM
                positional_args: list[str] = []   # bare values from LLM

                for raw in raw_args:
                    if "=" in raw:
                        k, v = raw.split("=", 1)
                        named_args[k.strip()] = v.strip()
                    else:
                        positional_args.append(raw)

                pos_iter = iter(positional_args)
                for name, info in props.items():
                    if name in named_args:
                        arguments[name] = coerce(named_args[name], info.get("type", "string"))
                    else:
                        val = next(pos_iter, None)
                        if val is not None:
                            arguments[name] = coerce(val, info.get("type", "string"))

                print(f"→ {func_name}({arguments})")
                try:
                    result  = await session.call_tool(func_name, arguments=arguments)
                    payload = (
                        result.content[0].text
                        if result.content and hasattr(result.content[0], "text")
                        else str(result)
                    )
                except Exception as e:
                    payload = f"ERROR: {e}"

                print(f"← {payload}")
                history.append(
                    f"Iteration {iteration}: called {func_name}({arguments}) → {payload}"
                )

                # After the timeline server starts, pause for user interaction
                if func_name == "generate_and_serve_timeline" and "127.0.0.1" in payload:
                    _print_posts_for_selection()
                    user_selection = _ask_user_selection()
                    print(f"\nNoted: will save '{user_selection}'")
                    history.append(f"[User] Post selection: {user_selection!r}")

            else:
                print("\nReached MAX_ITERATIONS without FINAL_ANSWER.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except* Exception as eg:
        # Python 3.14 + anyio wraps task-group failures in ExceptionGroup.
        # Unwrap and print each inner exception cleanly.
        for exc in eg.exceptions:
            inner = exc
            while isinstance(inner, BaseExceptionGroup):
                inner = inner.exceptions[0]
            print(f"\n[FATAL] {type(inner).__name__}: {inner}")
        raise SystemExit(1)

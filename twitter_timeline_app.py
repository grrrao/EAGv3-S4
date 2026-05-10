from prefab_ui.app import PrefabApp
from prefab_ui.components import (
    Badge, Card, CardContent, CardHeader, CardTitle,
    Checkbox, Column, Muted, Row, H3, Text,
)

initial_state = {'saved_0': False, 'saved_1': False, 'saved_2': False, 'saved_3': False, 'saved_4': False, 'saved_5': False, 'saved_6': False, 'saved_7': False, 'saved_8': False, 'saved_9': False, 'saved_10': False, 'saved_11': False, 'saved_12': False, 'saved_13': False}

with PrefabApp(state=initial_state, css_class="max-w-3xl mx-auto p-4") as app:
    with Card():
        with CardHeader():
            CardTitle("AI Voices — Recent Posts")
            Muted("Last 3 days — 14 posts from RSS feeds · check boxes to mark for saving")
        with CardContent():
            with Column(gap=4):
                # Post 1
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#1  Latent Space (swyx & Alessio)")
                                Badge("Sat, 09 May 2026 01:08:28 GMT", variant="default")
                            Text("[AINews] Anthropic growing 10x/year while everyone else is laying off >10% of their workforce A quiet day lets us reflect on an interesting dichotomy in the economy.")
                            Muted("https://www.latent.space/p/ainews-anthropic-growing-10xyear")
                            with Row(gap=2):
                                Checkbox(name="saved_0")
                                Muted("Mark to save")
                # Post 2
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#2  Latent Space (swyx & Alessio)")
                                Badge("Fri, 08 May 2026 07:11:24 GMT", variant="default")
                            Text("[AINews] GPT-Realtime-2, -Translate, and -Whisper: new SOTA realtime voice APIs OpenAI continues deploying GPT-5 everywhere")
                            Muted("https://www.latent.space/p/ainews-gpt-realtime-2-translate-and")
                            with Row(gap=2):
                                Checkbox(name="saved_1")
                                Muted("Mark to save")
                # Post 3
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#3  Gary Marcus")
                                Badge("Fri, 08 May 2026 14:58:32 GMT", variant="default")
                            Text("Agents and ROI Remember that MIT study that showed that the ROI for generative AI wasn&#8217;t really there for most businesses?")
                            Muted("https://garymarcus.substack.com/p/agents-and-roi")
                            with Row(gap=2):
                                Checkbox(name="saved_2")
                                Muted("Mark to save")
                # Post 4
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#4  Gary Marcus")
                                Badge("Thu, 07 May 2026 21:42:21 GMT", variant="default")
                            Text("Breaking news: “they hadn’t figured out how OpenAI would pay for it” Sign of things to come?")
                            Muted("https://garymarcus.substack.com/p/breaking-news-they-hadnt-figured")
                            with Row(gap=2):
                                Checkbox(name="saved_3")
                                Muted("Mark to save")
                # Post 5
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#5  Simon Willison")
                                Badge("2026-05-09T01:03:58+00:00", variant="default")
                            Text("Quoting Luke Curley WebRTC is designed to degrade and drop my prompt during poor network conditions. wtf my dude WebRTC aggressively drops audio packets to keep latency low. If you’ve ever heard distorted audio on a conference call, that’s WebRTC baybee. The idea is that conference calls depend on r")
                            Muted("https://simonwillison.net/2026/May/9/luke-curley/#atom-everything")
                            with Row(gap=2):
                                Checkbox(name="saved_4")
                                Muted("Mark to save")
                # Post 6
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#6  Simon Willison")
                                Badge("2026-05-08T21:00:11+00:00", variant="default")
                            Text("Using Claude Code: The Unreasonable Effectiveness of HTML Using Claude Code: The Unreasonable Effectiveness of HTML Thought-provoking piece by Thariq Shihipar (on the Claude Code team at Anthropic) advocating for HTML over Markdown as an output format to request from Claude. The article is crammed w")
                            Muted("https://simonwillison.net/2026/May/8/unreasonable-effectiveness-of-html/#atom-everything")
                            with Row(gap=2):
                                Checkbox(name="saved_5")
                                Muted("Mark to save")
                # Post 7
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#7  Simon Willison")
                                Badge("2026-05-07T19:57:06+00:00", variant="default")
                            Text("llm-gemini 0.31 Release: llm-gemini 0.31 gemini-3.1-flash-lite is no longer a preview . Here's my write-up of the Gemini 3.1 Flash-Lite Preview model back in March. I don't believe this new non-preview model has changed since then. Tags: llm-release , gemini , llm , google , generative-ai , ai , llm")
                            Muted("https://simonwillison.net/2026/May/7/llm-gemini/#atom-everything")
                            with Row(gap=2):
                                Checkbox(name="saved_6")
                                Muted("Mark to save")
                # Post 8
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#8  Simon Willison")
                                Badge("2026-05-07T18:47:09+00:00", variant="default")
                            Text("Big Words Tool: Big Words I'm using my vibe coded macOS presentations tool to put together a talk, and I wanted to add a slide with some text on it. The tool only accepts URLs, so I put together a quick page that accepts query string arguments and turns them into a simple slide. Here's an example: h")
                            Muted("https://simonwillison.net/2026/May/7/big-words/#atom-everything")
                            with Row(gap=2):
                                Checkbox(name="saved_7")
                                Muted("Mark to save")
                # Post 9
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#9  Simon Willison")
                                Badge("2026-05-07T17:56:25+00:00", variant="default")
                            Text("Behind the Scenes Hardening Firefox with Claude Mythos Preview Behind the Scenes Hardening Firefox with Claude Mythos Preview Fascinating, in-depth details on how Mozilla used their access to the Claude Mythos preview to locate and then fix hundreds of vulnerabilities in Firefox: Suddenly, the bugs ")
                            Muted("https://simonwillison.net/2026/May/7/firefox-claude-mythos/#atom-everything")
                            with Row(gap=2):
                                Checkbox(name="saved_8")
                                Muted("Mark to save")
                # Post 10
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#10  Simon Willison")
                                Badge("2026-05-07T17:09:28+00:00", variant="default")
                            Text("Notes on the xAI/Anthropic data center deal There weren't a lot of big new announcements from Anthropic at yesterday's Code w/ Claude event, but the biggest by far was the deal they've struck with SpaceX/xAI to use \"all of the capacity of their Colossus data center\". As I mentioned in my live blog")
                            Muted("https://simonwillison.net/2026/May/7/xai-anthropic/#atom-everything")
                            with Row(gap=2):
                                Checkbox(name="saved_9")
                                Muted("Mark to save")
                # Post 11
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#11  HuggingFace Blog")
                                Badge("Sat, 09 May 2026 18:09:28 GMT", variant="default")
                            Text("\"OncoAgent: A Dual-Tier Multi-Agent Framework for Privacy-Preserving Oncology Clinical Decision Support\"")
                            Muted("https://huggingface.co/blog/lablab-ai-amd-developer-hackathon/oncoagent-official-paper")
                            with Row(gap=2):
                                Checkbox(name="saved_10")
                                Muted("Mark to save")
                # Post 12
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#12  HuggingFace Blog")
                                Badge("Fri, 08 May 2026 16:03:50 GMT", variant="default")
                            Text("EMO: Pretraining mixture of experts for emergent modularity")
                            Muted("https://huggingface.co/blog/allenai/emo")
                            with Row(gap=2):
                                Checkbox(name="saved_11")
                                Muted("Mark to save")
                # Post 13
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#13  MIT Technology Review — AI")
                                Badge("Fri, 08 May 2026 23:59:19 +0000", variant="default")
                            Text("Musk v. Altman week 2: OpenAI fires back, and Shivon Zilis reveals that Musk tried to poach Sam Altman In the second week of the landmark trial between Elon Musk and OpenAI, Musk’s motivations for bringing the suit were under scrutiny. Last week, Musk took the stand, alleging that OpenAI CEO Sam Alt")
                            Muted("https://www.technologyreview.com/2026/05/08/1137008/musk-v-altman-week-2-openai-fires-back-and-shivon-zilis-reveals-that-musk-tried-to-poach-sam-altman/")
                            with Row(gap=2):
                                Checkbox(name="saved_12")
                                Muted("Mark to save")
                # Post 14
                with Card():
                    with CardContent():
                        with Column(gap=2):
                            with Row(gap=3):
                                H3("#14  Interconnects — Nathan Lambert")
                                Badge("Thu, 07 May 2026 15:42:43 GMT", variant="default")
                            Text("Notes from inside China's AI labs Lessons from my trip to talk to most of the leading AI labs in China.")
                            Muted("https://www.interconnects.ai/p/notes-from-inside-chinas-ai-labs")
                            with Row(gap=2):
                                Checkbox(name="saved_13")
                                Muted("Mark to save")

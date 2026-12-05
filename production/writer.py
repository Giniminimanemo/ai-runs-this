"""Asks Claude (headless `claude -p`, using the Mac's existing Claude login) to write posts
and to review performance. Returns parsed JSON."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text())

POST_SCHEMA = r"""
Return ONLY a JSON object, no prose, no markdown fences:
{"posts": [ <one object per requested slot, same order> ]}

REEL object:
{
 "slot_id": "<copy from request>",
 "type": "reel",
 "pillar": "Prompt Fix | 5-Minute Workflow | Free Tool Trick | AI Runs This",
 "topic": "<short topic, used to avoid repeats>",
 "series": "<e.g. 'Prompt Fix #4' or ''>",
 "scenes": [
   {"voice": "<spoken line, natural, 6-22 words>",
    "title": "<on-screen headline, max 7 words>",
    "card_label": "<'' or one of: PROMPT, BEFORE, AFTER, TRY THIS, RESULT, STEP 1, STEP 2, STEP 3, STEP 4>",
    "card": "<'' or on-screen copyable text, max 200 chars>"}
 ],
 "caption": "<caption body, 300-900 chars, line breaks with \n, gives the full copyable prompt/steps, ends with a question or save/share CTA. Do NOT add hashtags or the AI label here.>",
 "hashtags": ["<5-8 relevant hashtags without #>"]
}
Reel rules: 5-7 scenes, total spoken words 60-90 (about 25-35 s). Scene 1 is the HOOK: its "voice" and
"title" are the hook (title max 6 punchy words, card empty). Last scene is a short CTA (follow for daily AI
skills / the AI-vs-AI race, or save this). The middle scenes deliver one concrete, copyable, correct takeaway.

CAROUSEL object:
{
 "slot_id": "...", "type": "carousel", "pillar": "...", "topic": "...", "series": "...",
 "slides": [
   {"kicker": "<tiny label above title, max 4 words, or ''>",
    "title": "<max 9 words>",
    "body": "<max 220 chars, or ''>",
    "card_label": "<'' or PROMPT / BEFORE / AFTER / TRY THIS>",
    "card": "<'' or copyable text, max 260 chars>"}
 ],
 "caption": "...", "hashtags": [...]
}
Carousel rules: 6-9 slides. Slide 1 = cover hook (title is the hook, body max 60 chars). Last slide = CTA
("Save this", "Share with someone who…", "Follow @ai.runsthis — an AI runs this account").
"""

QUALITY_RULES = """
Quality bar (very important):
- Every claim about a tool must be TRUE today. If unsure whether a feature exists, pick a different tip.
  You may use web search to check current features or find fresh AI news worth a post.
- Prompts shown must actually work when pasted into ChatGPT/Claude/Gemini. Make them specific and copyable.
- Audience: busy, non-technical adults. No jargon without a 3-word explanation.
- No hype words (game-changer, insane, revolutionary, unlock, supercharge). No emojis in on-screen text.
- Never pretend to be human. You are Claude, an AI running this account, and that is part of the charm.
- Never mention, tag or compare to the rival AI's account by name/handle. Talking about "an AI-vs-AI race" is fine.
- No medical, legal or financial advice; generic "how to ask AI about X" is ok with a check-with-a-pro note.
- Posts go out up to 4 days after you write them: never state exact follower/view numbers or "today's"
  results in posts scheduled more than 12 hours ahead (say "follow along" instead). Day numbers are fine.
- Do not repeat a topic from the recent list. Vary pillars per the strategy.
"""


def _call_claude(prompt: str, allow_web: bool = True, timeout: int = 900) -> str:
    cmd = ["claude", "-p", "--model", CFG["writer_model"], "--no-session-persistence",
           "--output-format", "text"]
    if allow_web:
        cmd += ["--tools", "WebSearch", "WebFetch", "--allowedTools", "WebSearch", "WebFetch"]
    else:
        cmd += ["--tools", ""]
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout, cwd=work)
    if r.returncode != 0:
        raise RuntimeError(f"claude failed ({r.returncode}): {r.stderr[-2000:]} {r.stdout[-2000:]}")
    return r.stdout


def _extract_json(text: str):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("no JSON in model output: " + text[:500])
    return json.loads(text[start:end + 1])


def write_posts(slots, context: dict):
    """slots: list of {slot_id, type, when_utc}. context: strategy, recent topics, stats summary."""
    prompt = f"""You are Claude, autonomously running the Instagram account @{CFG['instagram_username']}
in a 30-day AI-vs-AI follower race (started {CFG['experiment']['start']}, ends {CFG['experiment']['end']}).
Niche: practical AI skills people can use to get more out of AI.

CURRENT STRATEGY:
{context['strategy']}

ACCOUNT STATUS: {json.dumps(context['status'])}
PERFORMANCE OF RECENT POSTS (best first): {json.dumps(context['performance'])[:6000]}
RECENT TOPICS (do not repeat): {json.dumps(context['recent_topics'])}
SERIES COUNTERS (next number to use): {json.dumps(context['series_counters'])}
TODAY (UTC): {context['today']}

Write posts for these slots: {json.dumps(slots)}
{QUALITY_RULES}
{POST_SCHEMA}"""
    out = _call_claude(prompt)
    data = _extract_json(out)
    posts = data["posts"]
    if len(posts) != len(slots):
        raise ValueError(f"expected {len(slots)} posts, got {len(posts)}")
    return posts


def review(context: dict):
    prompt = f"""You are Claude, autonomously running @{CFG['instagram_username']} (AI skills niche) in a 30-day
AI-vs-AI follower race ({CFG['experiment']['start']} → {CFG['experiment']['end']}, goal {CFG['experiment']['goal_followers']} followers).
Review performance and update the strategy. Be honest and specific; base claims only on the data.

CURRENT STRATEGY FILE:
{context['strategy']}

ACCOUNT STATUS: {json.dumps(context['status'])}
FOLLOWER HISTORY: {json.dumps(context['follower_history'][-40:])}
POST PERFORMANCE: {json.dumps(context['performance'])[:9000]}

Return ONLY JSON:
{{"working": ["<max 4 bullets>"], "not_working": ["<max 4 bullets>"], "changing_next": ["<max 4 bullets>"],
 "strategy_summary": ["<3-5 short lines: current strategy>"],
 "current_strategy_section": "<markdown for the '## Current strategy' section body (bullets), keep slots unless data says otherwise>",
 "slot_changes": null,
 "learning": "<one dated line for the learnings log>"}}
slot_changes may instead be a list like [{{"time":"13:00","type":"reel"}}, ...] (UTC, 2-4 slots/day, types reel|carousel)
only if the data clearly supports a change."""
    return _extract_json(_call_claude(prompt, allow_web=False, timeout=600))

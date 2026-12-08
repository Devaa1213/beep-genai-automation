"""One tiny LLM client for both modes. Configure with environment variables (no secrets in code):

  Free / cheap OpenAI-compatible endpoint (Groq, OpenRouter ':free', Gemini OpenAI-compat, Ollama, ...):
      LLM_BASE_URL=https://api.groq.com/openai/v1   LLM_API_KEY=...   LLM_MODEL=openai/gpt-oss-20b
  Anthropic (default if LLM_BASE_URL is unset):
      ANTHROPIC_API_KEY=...   [LLM_MODEL=claude-haiku-5-5]
Uses only the standard library for the OpenAI-compatible path (no extra dependency).
"""
import json, os, re, sys, time, urllib.request, urllib.error

BASE_URL = os.environ.get("LLM_BASE_URL", "").rstrip("/")
PROVIDER = "openai-compatible" if BASE_URL else "anthropic"
MODEL = os.environ.get("LLM_MODEL") or ("claude-haiku-5-5" if PROVIDER == "anthropic" else "")
API_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("ANTHROPIC_API_KEY", "")


def require_config():
    if not API_KEY and "localhost" not in BASE_URL and "127.0.0.1" not in BASE_URL:
        sys.exit("No API key: set LLM_API_KEY (or ANTHROPIC_API_KEY). Use --mode offline otherwise.")
    if not MODEL:
        sys.exit("Set LLM_MODEL when using LLM_BASE_URL (e.g. openai/gpt-oss-20b on Groq).")


def new_usage():
    return {"provider": PROVIDER, "model": MODEL, "input_tokens": 0, "output_tokens": 0, "calls": 0}


def chat(system: str, user: str, usage: dict, max_tokens: int = 4000) -> str:
    require_config()
    usage["calls"] += 1
    if PROVIDER == "anthropic":
        import anthropic
        r = anthropic.Anthropic(api_key=API_KEY).messages.create(
            model=MODEL, max_tokens=max_tokens, system=system, messages=[{"role": "user", "content": user}])
        usage["input_tokens"] += r.usage.input_tokens; usage["output_tokens"] += r.usage.output_tokens
        return "".join(b.text for b in r.content if b.type == "text")
    body = json.dumps({"model": MODEL, "temperature": 0, "max_tokens": max_tokens,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(f"{BASE_URL}/chat/completions", data=body,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"})
    for attempt in range(5):  # free tiers rate-limit: back off on 429/5xx
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                d = json.load(resp)
            u = d.get("usage") or {}
            usage["input_tokens"] += u.get("prompt_tokens", 0); usage["output_tokens"] += u.get("completion_tokens", 0)
            return d["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 4:
                time.sleep(2 ** attempt * 3); continue
            sys.exit(f"LLM HTTP error {e.code}: {e.read()[:200]!r}")
    sys.exit("LLM request failed after retries")


def parse_json(text: str):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()  # some free reasoning models emit this
    text = re.sub(r"^```(json)?|```$", "", text, flags=re.M).strip()
    return json.loads(text)

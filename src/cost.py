"""Cost ESTIMATE (no metered API run was made in this build).

If output/usage_log_*.json exist (written by --mode api runs) the MEASURED token counts are used;
otherwise tokens are estimated from character counts at CHARS_PER_TOKEN.
Price source: Anthropic published pricing for claude-haiku-5-5, prompts <=100K tokens:
USD 0.10 / MTok input, USD 0.50 / MTok output (checked 2026-12-08 on anthropic.com/claude-haiku-5-5).
Prices change - re-check before relying on this. No prompt caching or batch discount assumed.
"""
import json
from common import OUT, PROMPTS, read_messages

MODEL = "claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.10, 0.50          # USD per 1M tokens
CHARS_PER_TOKEN = 3.5                      # conservative (Hinglish/JSON tokenise worse than English prose)
BATCH = 50


def tok(s: str) -> int:
    return round(len(s) / CHARS_PER_TOKEN)


def estimate():
    rows = read_messages(); n = len(rows)
    sys1 = tok((PROMPTS / "classification_prompt.md").read_text(encoding="utf-8"))
    sys2 = tok((PROMPTS / "review_prompt.md").read_text(encoding="utf-8"))
    sysr = tok((PROMPTS / "reply_generation_prompt.md").read_text(encoding="utf-8"))
    in_msg = sum(tok(json.dumps({"message_id": r["message_id"], "message": r["message"]})) for r in rows) / n
    in_msg2 = in_msg + tok(', "proposed_intent": "certificate_not_received"')
    out_msg1 = tok('{"message_id": "M001", "intent": "certificate_not_received"}, ')
    out_msg2 = out_msg1 + tok(', "ambiguous": false')
    replies = json.load(open(OUT / "replies.json", encoding="utf-8"))
    n_rep = len(replies)
    rep_in = sysr + 60  # system prompt + ~60 tokens of payload
    rep_out = sum(tok(json.dumps({"message_id": k, "draft_reply": v}, ensure_ascii=False)) for k, v in replies.items()) / n_rep

    def per(n_msgs, n_replies):
        batches = -(-n_msgs // BATCH)
        i = batches * (sys1 + sys2) + n_msgs * (in_msg + in_msg2) + n_replies * rep_in
        o = n_msgs * (out_msg1 + out_msg2) + n_replies * rep_out
        return round(i), round(o), i * PRICE_IN / 1e6 + o * PRICE_OUT / 1e6

    r200, r1000 = per(n, n_rep), per(1000, round(1000 * n_rep / n))
    r1000_all = per(1000, 1000)
    return {"model": MODEL, "n": n, "n_replies": n_rep, "chars_per_token": CHARS_PER_TOKEN,
            "n200": r200, "n1000": r1000, "n1000_all_replies": r1000_all,
            "sys_tokens": (sys1, sys2, sysr), "in_msg": in_msg, "out_msg": (out_msg1, out_msg2), "rep_out": rep_out}


def measured_section():
    """If an api-mode run logged real usage, report it (cost only when a price is supplied via env)."""
    import os
    fs = [OUT / "usage_log_classify.json", OUT / "usage_log_replies.json"]
    if not all(f.exists() for f in fs):
        return ""
    c = json.load(open(fs[0])); r = json.load(open(fs[1]))
    tin = c["classification"]["input_tokens"] + c["review"]["input_tokens"] + r["input_tokens"]
    tout = c["classification"]["output_tokens"] + c["review"]["output_tokens"] + r["output_tokens"]
    pin, pout = os.environ.get("COST_PRICE_IN"), os.environ.get("COST_PRICE_OUT")
    line = f"- MEASURED api run (model `{r['model']}`): {tin:,} input + {tout:,} output tokens for 200 messages."
    if pin and pout:
        usd = tin * float(pin) / 1e6 + tout * float(pout) / 1e6
        line += f" At USD {pin}/{pout} per MTok = USD {usd:.4f} per 200, USD {usd*5:.4f} per 1,000 (replies scaled 5x)."
    else:
        line += " Set COST_PRICE_IN / COST_PRICE_OUT (USD per MTok) to convert to dollars; free tiers cost USD 0."
    return "\n## Measured usage (from output/usage_log_*.json)\n\n" + line + "\n"


FREE_NOTE = """
## Cheapest / free options
- **Free tier (USD 0):** this job is only ~18 requests (4 classification + 4 review batches + 10 replies), far below typical free-tier
  request limits (e.g. Groq or Gemini AI Studio publish limits in the tens of requests/minute and hundreds-thousands/day; limits change, verify).
  Run with an OpenAI-compatible endpoint: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (see README). Not benchmarked here: check the
  validator and the validation report after a run, since smaller free models may mislabel the ambiguous wordings.
- **Free-tier caveat:** some providers may use free-tier prompts for training. These are fictional messages, but do not send real customer data.
- **Cheapest paid (this estimate):** `claude-haiku-5-5` at about USD 0.03 per 1,000 messages (above).
"""


def markdown():
    e = estimate()
    i2, o2, c2 = e["n200"]; i1, o1, c1 = e["n1000"]; ia, oa, ca = e["n1000_all_replies"]
    return f"""## Cost estimate (ESTIMATE - no metered API run was made)

- Model assumed: `{e['model']}`; price USD {PRICE_IN}/MTok input, USD {PRICE_OUT}/MTok output (published rate for prompts <=100K tokens; no caching/batch discount).
- Token estimate: characters / {CHARS_PER_TOKEN} (assumption, not measured; real tokenizer will differ).
- Workflow per run: pass-1 LLM classification + pass-2 LLM review in batches of {BATCH}, plus one call per drafted reply.
- Calculation, 200 messages ({e['n_replies']} replies): {i2:,} input tok x {PRICE_IN}/1e6 + {o2:,} output tok x {PRICE_OUT}/1e6 = **USD {c2:.4f}**.
- Calculation, 1,000 messages (same 5% reply ratio = {round(1000*e['n_replies']/e['n'])} replies): {i1:,} in + {o1:,} out = **USD {c1:.4f} per 1,000 messages**.
- Upper bound if EVERY message also got a drafted reply: {ia:,} in + {oa:,} out = USD {ca:.4f} per 1,000.
- This build's actual labels/replies were produced in a chat session, not through the API, so no measured usage exists. Running `--mode api` writes `output/usage_log_*.json` with exact token counts to replace this estimate.
- Scaling limits: rate limits and the 100K-token pricing tier (batches stay far below it); 40 distinct templates here means real traffic will be noisier and may need more review/human QA; costs of human review are excluded.
""" + FREE_NOTE + measured_section()


if __name__ == "__main__":
    print(markdown())

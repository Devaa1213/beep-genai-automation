"""Two-pass intent classification.

Pass 1 (primary): LLM labels.
  --mode offline : uses data/pass1_template_labels.json, labels assigned by Claude (in-chat LLM
                   session) per distinct normalised message text, then applied to all occurrences.
  --mode api     : calls the Anthropic API (configure via env vars, see llm.py) with prompts/classification_prompt.md.
Pass 2 (independent review): a deliberately different method - ordered phrase rules written
  separately from the pass-1 labels - so disagreements are informative. With --mode api,
  --pass 2 uses an LLM auditor instead (prompts/review_prompt.md).

Outputs: output/pass1_labels.csv, output/pass2_labels.csv, output/usage_log.json (api mode only)
"""
import argparse, csv, json, re, sys
from common import INTENTS, OUT, PROMPTS, DATA, normalise, read_messages
import llm

# ---- independent rule-based reviewer (pass 2) -------------------------------------------------
# Ordered: first match wins. Order encodes the tie-break rules from the brief.
RULES = [
    ("stop_messages", r"\b(stop|unsubscribe|remove my number|mat bhejo)\b"),
    # money gone / pending after paying => payment problem, unless the customer asks for a refund
    ("refund_request", r"\brefund\b|cancel my order|return my money"),
    ("payment_failed", r"payment failed|transaction failed|amount (gone|deducted)|paisa kat|money debited|payment pending"),
    ("certificate_not_received", r"certificate"),
    ("job_guarantee_question", r"\bjob\b|placement|internship|compan(y|ies)"),
    ("price_question", r"\bprice\b|discount|\bemi\b|mehenga|expensive|\bcost\b"),
    ("login_issue", r"\botp\b|password|user not found|login|logout|logged out"),
    ("course_access", r"locked|not loading|audio|video|khul nahi|purchased course|course"),
]
# Messages every rule-set struggles with; flagged as ambiguous in the report (not ground truth).
AMBIGUOUS_NORMALISED = {
    "paisa kat gaya but course nahi khula": "payment_failed vs course_access",
    "i paid 249 but it shows payment pending": "payment_failed vs course_access",
    "refund process kya hai? 3 din pehle liya tha": "refund_request (info question) vs refund eligibility",
    "please cancel my order and return my money": "refund_request vs payment_failed (no debit issue stated)",
    "where do i find my purchased course": "course_access vs login_issue",
    "after certificate will companies call me": "job_guarantee_question vs certificate_not_received",
    "upi se pay kiya, amount deducted, access nahi mila": "payment_failed vs course_access",
}


def rule_label(msg: str) -> str:
    m = msg.lower()
    for intent, pat in RULES:
        if re.search(pat, m):
            return intent
    raise ValueError(f"no rule matched: {msg!r}")


def pass1_offline(rows):
    table = json.load(open(DATA / "pass1_template_labels.json", encoding="utf-8"))
    out = []
    for r in rows:
        key = normalise(r["message"])
        if key not in table:
            sys.exit(f"No pass-1 label for normalised message {key!r} ({r['message_id']}). "
                     "Add it to data/pass1_template_labels.json or use --mode api.")
        out.append((r["message_id"], table[key]))
    return out


def llm_pass(rows, prompt_file, extra=None):
    llm.require_config()
    system = open(PROMPTS / prompt_file, encoding="utf-8").read()
    usage = llm.new_usage()
    out = {}
    for i in range(0, len(rows), 50):
        batch = [{"message_id": r["message_id"], "message": r["message"],
                  **({"proposed_intent": extra[r["message_id"]]} if extra else {})} for r in rows[i:i + 50]]
        for item in llm.parse_json(llm.chat(system, json.dumps(batch, ensure_ascii=False), usage))["results"]:
            if item["intent"] not in INTENTS:
                sys.exit(f"Model returned illegal intent {item['intent']!r}")
            out[item["message_id"]] = item["intent"]
    missing = [r["message_id"] for r in rows if r["message_id"] not in out]
    if missing:
        sys.exit(f"Model omitted ids: {missing}")
    return [(r["message_id"], out[r["message_id"]]) for r in rows], usage


def write(path, pairs):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["message_id", "intent"]); w.writerows(pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["offline", "api"], default="offline")
    a = ap.parse_args()
    rows = read_messages(); OUT.mkdir(exist_ok=True)
    if a.mode == "offline":
        p1 = pass1_offline(rows)
        p2 = [(r["message_id"], rule_label(r["message"])) for r in rows]
        write(OUT / "pass1_labels.csv", p1); write(OUT / "pass2_labels.csv", p2)
    else:
        p1, u1 = llm_pass(rows, "classification_prompt.md")
        p2, u2 = llm_pass(rows, "review_prompt.md", extra=dict(p1))
        write(OUT / "pass1_labels.csv", p1); write(OUT / "pass2_labels.csv", p2)
        json.dump({"classification": u1, "review": u2}, open(OUT / "usage_log_classify.json", "w"), indent=1)
    print(f"classified {len(rows)} messages (mode={a.mode})")


if __name__ == "__main__":
    main()

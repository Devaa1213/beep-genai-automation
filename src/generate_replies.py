"""Draft replies for the 10 selected messages -> output/replies.json

--mode offline : loads data/drafted_replies.json (drafted by Claude in-chat from the policy).
--mode api     : drafts each reply via the Anthropic API using prompts/reply_generation_prompt.md.
Selected ids live in data/selected_ids.json (>=1 per intent + 2 extra scenarios).
"""
import argparse, csv, json, sys
from common import DATA, OUT, PROMPTS, read_messages
import llm


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", choices=["offline", "api"], default="offline")
    a = ap.parse_args()
    ids = json.load(open(DATA / "selected_ids.json"))
    msgs = {r["message_id"]: r["message"] for r in read_messages()}
    if a.mode == "offline":
        replies = json.load(open(DATA / "drafted_replies.json", encoding="utf-8"))
        if set(replies) != set(ids):
            sys.exit("data/drafted_replies.json ids differ from data/selected_ids.json")
    else:
        llm.require_config()
        system = open(PROMPTS / "reply_generation_prompt.md", encoding="utf-8").read()
        intents = {r["message_id"]: r["intent"] for r in csv.DictReader(open(OUT / "pass1_labels.csv"))}
        replies, usage = {}, llm.new_usage()
        for i in ids:
            payload = {"message_id": i, "intent": intents[i], "message": msgs[i]}
            text = llm.chat(system, json.dumps(payload, ensure_ascii=False), usage, max_tokens=400)
            replies[i] = llm.parse_json(text)["draft_reply"]
        json.dump(usage, open(OUT / "usage_log_replies.json", "w"), indent=1)
    json.dump(replies, open(OUT / "replies.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"drafted {len(replies)} replies (mode={a.mode})")


if __name__ == "__main__":
    main()

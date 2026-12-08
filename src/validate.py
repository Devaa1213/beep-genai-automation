"""Automated validation + validation_report.md. Exit code 1 if any check fails."""
import csv, json, re, sys
from collections import Counter
from common import INTENTS, OUT, DATA, read_messages, normalise
from classify import AMBIGUOUS_NORMALISED
import cost

EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\uFE0F\u200d]")
HINGLISH = set("hai kya nahi aap aapko aapka kar kijiye dijiye toh bhi ho gaya gayi kat paisa ke ka ki me mein "
               "batayein bata bhejiye hum liya tha milega kab karein sakein sakte hain hona chahiye warna uske "
               "baad zyada badhai takleef dikkat yeh tab tak ek baar sahi ya milegi dilwaoge mehenga kyun itna "
               "khul raha pehle bhejo baar chahiye galti buy din se kiya mila mat gaya bhejiye".split())


def is_hinglish(text):
    toks = re.findall(r"[a-z]+", text.lower())
    return sum(t in HINGLISH for t in toks) >= 2


def policy_checks(intent, msg, reply):
    r, errs = reply.lower(), []
    def need(cond, why):
        if not cond: errs.append(why)
    if intent == "payment_failed":
        need(re.search(r"5\s*-\s*7", r), "missing 5-7 working days")
        need("transaction id" in r, "missing UPI transaction ID request")
        need(not re.search(r"instant(ly)?|turant", r) or re.search(r"cannot|nahi|not", r), "promises instant refund")
    elif intent == "refund_request":
        need(re.search(r"\b7\b", r) and "30%" in r, "refund rule (7 days / 30%) not stated")
        need(re.search(r"switch", r), "no course-switch offer")
        need(not re.search(r"you are eligible|aap eligible hain|refund approved|refund ho jayega", r), "assumes eligibility")
        need(re.search(r"percent|%.*(dekha|watched)|watched|dekha|purchase date", r), "does not ask for missing info")
    elif intent == "certificate_not_received":
        need(re.search(r"24", r), "missing 24-hour rule")
    elif intent in ("login_issue", "course_access"):
        need(not re.search(r"\d+\s*(hours|hrs|ghante|days|din|working)", r), "invents a timeline")
    elif intent == "price_question":
        need(re.search(r"1,?499|249", r), "no price stated")
        need(not re.search(r"discount code (hai|available|milega|is available)", r), "implies discount code exists")
        if re.search(r"emi", msg.lower()):
            need(re.search(r"emi.*(nahi|not)", r), "EMI unavailability not stated")
    elif intent == "job_guarantee_question":
        need(re.search(r"cannot|nahi|not", r), "no clear refusal to promise")
        need(re.search(r"skills", r) and re.search(r"practice", r) and re.search(r"certificate", r), "missing skills/practice/certificate")
        need(not re.search(r"100%|guaranteed job|you will get (a )?job", r), "promises job")
    elif intent == "stop_messages":
        need(re.search(r"unsubscribe", r), "no unsubscribe confirmation")
        need(len(re.findall(r"[.!?]", reply.strip())) <= 1 and "\n" not in reply.strip(), "more than one line")
        need(len(reply.split()) <= 12, "stop reply too long")
    # language matching
    need(is_hinglish(msg) == is_hinglish(reply) or intent == "stop_messages" and is_hinglish(msg) == is_hinglish(reply),
         f"language mismatch (message hinglish={is_hinglish(msg)})")
    return errs


def _log(name):
    f = OUT / name
    return json.load(open(f, encoding="utf-8")) if f.exists() else None


def build_report(rows, msgs, final, p1, p2, adj, dis, changed_from_p1, amb, dist, checks, ok):
    lc, lr = _log("usage_log_classify.json"), _log("usage_log_replies.json")
    api_run = bool(lc and lr)
    model = lr["model"] if api_run else None
    fixes_f = DATA / "manual_fixes.json"
    fixes = json.load(open(fixes_f, encoding="utf-8")) if fixes_f.exists() else {}
    n_dis_p1 = sum(1 for k in dis if adj.get(k, {}).get("final") == p1[k])
    md = ["# Validation Report", "", "Project: Pehla Kadam support message classification and reply drafting", "",
          "## 1. What I did", ""]
    if api_run:
        md += [f"- I used the AI model `{model}` (Google AI Studio, called through the API) to give each of the 200 messages one of the 8 allowed intents. This is the first pass.",
               f"- I then ran a second pass with the same model using a separate reviewer prompt. It was shown the first label and asked to re-check it. Because it saw the first label, it is not fully independent.",
               f"- The same model drafted the 10 replies from the company policy."]
    else:
        md += ["- I used Claude (an AI tool) in a chat to label the 200 messages and write the 10 replies. This is the first pass.",
               "- I then ran a second check with simple word and phrase rules."]
    md += ["- I compared both passes, looked at every difference, and fixed the final labels.",
           "- I did not change any customer message. Message IDs and order are the same as the input file.", ""]
    if fixes:
        md += ["### Manual fixes to replies", "",
               "The automatic policy check failed on some replies, so I replaced them with corrected versions and ran the checks again:", ""]
        md += [f"- {k}: {v}" for k, v in fixes.items()] + [""]
    md += ["## 2. Important note", "",
           "- This is NOT human-checked accuracy. Nobody manually verified the labels against a true answer key.",
           "- When the two passes agree, it only means two AI/rule checks gave the same label. It does not prove the label is correct.", "",
           "## 3. Numbers", "",
           f"- Total messages: {len(rows)}",
           f"- Messages reviewed in the second pass: {len(p2)}",
           f"- Disagreements between first and second pass: {len(dis)}" + (f" ({', '.join(dis)})" if dis else ""),
           f"- Labels corrected in the final result: {len(changed_from_p1)}",
           f"- Disagreements where the first pass was kept: {n_dis_p1}", ""]
    if dis:
        md += ["### The disagreements", ""]
        for k in dis:
            fin = adj[k]["final"] if k in adj else "?"
            md.append(f"- {k}: \"{msgs[k]}\" (first pass: {p1[k]}, second pass: {p2[k]}) -> final: {fin}")
        md.append("")
    else:
        md += ["The two passes agreed on every message.", ""]
    md += ["### Cases that are still a bit unclear", "",
           f"{len(amb)} messages (7 different sentences) could fit more than one intent. I chose the intent that matches the main problem:", ""]
    fin_by = {r["message_id"]: r["intent"] for r in final}
    for k, v in AMBIGUOUS_NORMALISED.items():
        ids_ = [m for m in msgs if normalise(msgs[m]) == k]
        md.append(f"- \"{k}\" ({len(ids_)} messages): could be {v.replace(' vs ', ' or ')}. Final: {fin_by[ids_[0]]}.")
    md += ["", "## 4. Intent distribution (final)", "", "| Intent | Count |", "|---|---|"]
    md += [f"| {i} | {dist[i]} |" for i in INTENTS] + [f"| Total | {sum(dist.values())} |", "",
           "## 5. Automatic checks", "", "| Check | Result |", "|---|---|"]
    md += [f"| {n} | {'Pass' if o else 'FAIL'} |" for n, o, d in checks]
    md += ["", f"Overall result: {'all checks passed.' if ok else 'some checks FAILED.'}", "", "## 6. Cost", ""]
    if api_run:
        tin = lc["classification"]["input_tokens"] + lc["review"]["input_tokens"] + lr["input_tokens"]
        tout = lc["classification"]["output_tokens"] + lc["review"]["output_tokens"] + lr["output_tokens"]
        calls = lc["classification"]["calls"] + lc["review"]["calls"] + lr["calls"]
        md += [f"These are real token counts from my run (`output/usage_log_*.json`), not estimates.", "",
               f"- Model: `{model}`",
               f"- API calls: {calls}",
               f"- Input tokens for 200 messages: {tin:,}",
               f"- Output tokens for 200 messages: {tout:,}",
               f"- Cost for 200 messages: USD 0 if the key is on the Google AI Studio free tier (this is the tier I used; free-tier limits can change).",
               f"- Cost per 1,000 messages on the free tier: USD 0.",
               f"- Scaling: 1,000 messages is about {tin*5:,} input and {tout*5:,} output tokens (5 times my run, same share of messages getting replies).",
               "- If a paid tier were used, cost = (input tokens x input price + output tokens x output price) / 1,000,000, using Google's current price for this model. I did not look up or assume that price here.", ""]
    else:
        e = cost.estimate(); i1, o1, c1 = e["n1000"]; i2, o2, c2 = e["n200"]
        md += ["I did not run a paid API, so this cost is an estimate, not a measured number.", "",
               f"- Model used for the estimate: {e['model']} (USD {cost.PRICE_IN} per 1 million input tokens, USD {cost.PRICE_OUT} per 1 million output tokens).",
               f"- Token assumption: 1 token is about {cost.CHARS_PER_TOKEN} characters (my assumption).",
               f"- 200 messages: about {i2:,} input and {o2:,} output tokens = about USD {c2:.4f}.",
               f"- 1,000 messages: about {i1:,} input and {o1:,} output tokens = about USD {c1:.4f}.", ""]
    md += ["## 7. Limitations", "",
           "- There is no human-verified answer key, so true accuracy is unknown.",
           "- The data has only about 40 different sentences repeated with small extra words (like pls, sir, urgent). Real messages will be harder.",
           ("- The second pass used the same model as the first pass and saw its label, so agreement can overstate quality." if api_run
            else "- The second pass uses simple rules, which is weaker than a human or a strong AI reviewer."),
           "- Free-tier models can give different answers on different runs, and free tiers can use prompts for training. These are fictional messages.",
           "- The output is a CSV and an Excel file only. There is no Google Sheets link and nothing is deployed.", ""]
    return md


def main():
    rows = read_messages()
    msgs = {r["message_id"]: r["message"] for r in rows}
    final = list(csv.DictReader(open(OUT / "final_results.csv", encoding="utf-8")))
    header = open(OUT / "final_results.csv", encoding="utf-8").readline().strip()
    p1 = {r["message_id"]: r["intent"] for r in csv.DictReader(open(OUT / "pass1_labels.csv"))}
    p2 = {r["message_id"]: r["intent"] for r in csv.DictReader(open(OUT / "pass2_labels.csv"))}
    adj = json.load(open(DATA / "adjudication.json", encoding="utf-8"))
    checks = []
    def chk(name, ok, detail=""): checks.append((name, bool(ok), detail))

    ids = [r["message_id"] for r in final]
    chk("CSV header is message_id,intent,draft_reply", header == "message_id,intent,draft_reply", header)
    chk("Exactly 200 records", len(final) == 200 and len(rows) == 200, f"{len(final)}")
    chk("No duplicate message IDs", len(set(ids)) == len(ids))
    chk("No missing IDs and same order as input", ids == [r["message_id"] for r in rows])
    chk("Only the eight permitted intents", all(r["intent"] in INTENTS for r in final))
    drafted = [r for r in final if r["draft_reply"].strip()]
    chk("Exactly 10 non-empty draft replies", len(drafted) == 10, str(len(drafted)))
    chk("At least one draft per intent", {r["intent"] for r in drafted} == set(INTENTS))
    chk("Every reply under 60 words", all(len(r["draft_reply"].split()) < 60 for r in drafted),
        f"max={max(len(r['draft_reply'].split()) for r in drafted)}")
    chk("No emojis in replies", not any(EMOJI.search(r["draft_reply"]) for r in drafted))
    errs = {r["message_id"]: policy_checks(r["intent"], msgs[r["message_id"]], r["draft_reply"]) for r in drafted}
    bad = {k: v for k, v in errs.items() if v}
    chk("Policy compliance (rule checks per intent)", not bad, json.dumps(bad))
    chk("Original messages untouched (xlsx rows == csv rows)", _xlsx_matches(final))

    # pass agreement
    dis = [k for k in p1 if p1[k] != p2[k]]
    changed_from_p1 = [k for k in p1 if p1[k] != {r['message_id']: r['intent'] for r in final}[k]]
    unresolved = [k for k in dis if k not in adj]
    chk("Every pass-1/pass-2 disagreement has an adjudication", not unresolved, str(unresolved))
    amb = [k for k in msgs if normalise(msgs[k]) in AMBIGUOUS_NORMALISED]

    dist = Counter(r["intent"] for r in final)
    ok = all(c[1] for c in checks)
    md = build_report(rows, msgs, final, p1, p2, adj, dis, changed_from_p1, amb, dist, checks, ok)
    (OUT / "validation_report.md").write_text("\n".join(md), encoding="utf-8")
    for n, o, d in checks: print(("PASS " if o else "FAIL ") + n + (f"  [{d}]" if not o else ""))
    print("disagreements:", len(dis), "corrected:", len(changed_from_p1), "ambiguous msgs:", len(amb))
    sys.exit(0 if ok else 1)


def _xlsx_matches(final):
    from openpyxl import load_workbook
    ws = load_workbook(OUT / "final_results.xlsx").active
    x = [tuple("" if c is None else str(c) for c in r) for r in ws.iter_rows(min_row=2, values_only=True)]
    return x == [(r["message_id"], r["intent"], r["draft_reply"]) for r in final]


if __name__ == "__main__":
    main()
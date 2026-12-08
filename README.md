# Pehla Kadam - support classification & reply drafting (Beep Gen AI assignment)

## Problem
200 fictional support messages (`data/support_messages_200.csv`) must each get exactly one of 8 intents;
10 selected messages get policy-compliant draft replies (`data/reply_policy.txt`); results are exported to CSV + XLSX
with validation and a cost-per-1,000 figure.

## Architecture
```
support_messages_200.csv -> classify.py (pass 1 LLM labels + pass 2 independent reviewer)
   -> generate_replies.py (10 replies) -> export_results.py (merge + adjudication -> CSV/XLSX) -> validate.py (checks + report + cost)
```
Stack: Python 3, openpyxl; LLM calls go through `src/llm.py` (stdlib HTTP for any OpenAI-compatible endpoint, or the optional `anthropic` SDK).

## Two execution modes - read this
- **offline (what produced the delivered outputs):** no API key was available. Pass-1 labels (`data/pass1_template_labels.json`,
  one label per distinct normalised wording, 40 wordings) and the 10 replies (`data/drafted_replies.json`) were written by Claude
  in a chat session. The scripts apply them deterministically, so reruns reproduce the outputs exactly. This is **not** an automated LLM pipeline.
- **api:** `--mode api` calls an LLM with the prompts in `prompts/` and logs real token usage. Provider and model come from env vars (below). It was tested here only against an in-process mock (including 429 retry), **not against a real provider**.

## Methodology
- **Classification:** primary problem, not keywords; decision rules in `prompts/classification_prompt.md`.
- **Validation:** pass 2 is a different method (ordered phrase rules in `classify.py`). Disagreements are listed and adjudicated in
  `data/adjudication.json` (by Claude, not a human). Reported figures are *model agreement*, never ground-truth accuracy.
- **Replies:** policy copied verbatim into the prompt; for login/course-access (no policy) replies only ask for details and give no timelines.
- **Automated checks** (`validate.py`): 200 rows, unique/ordered IDs, 8 intents only, exactly 10 replies, one per intent, <60 words,
  no emojis, per-intent policy regexes, language match (Hinglish vs English), XLSX equals CSV. Exit code 1 on any failure.
- **Cost:** see the last section of `output/validation_report.md`. It is an estimate (chars/3.5 tokens; claude-haiku-5-5 list price
  USD 0.10 / 0.50 per MTok in/out; verify current pricing). API mode replaces it with measured usage.

## Setup and run
```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run_all.sh offline                       # reproduces delivered outputs, no key needed

# Free / cheapest: any OpenAI-compatible endpoint, e.g. Groq or Google AI Studio free tier or OpenRouter ':free' models
export LLM_BASE_URL=https://api.groq.com/openai/v1  LLM_API_KEY=...  LLM_MODEL=openai/gpt-oss-20b
./run_all.sh api
# Cheapest paid Anthropic option (default when LLM_BASE_URL is unset): export ANTHROPIC_API_KEY=...  (model claude-haiku-5-5)
```
Check model names/limits with the provider first; free tiers change. The job is ~18 requests. After any api run read
`output/validation_report.md`: a smaller model may disagree with the stored labels on the ambiguous wordings, and the validator
will show it. Do not send real customer data to free tiers that train on prompts.
Never commit keys; `.env` is git-ignored.

## Limitations
No human-labelled ground truth; only ~40 distinct wordings in the data; API mode not tested against a real provider; cost is an estimate;
XLSX only (no Google Sheets); nothing deployed; rule-based pass 2 is weaker than an LLM auditor.

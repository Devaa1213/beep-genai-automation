# Validation Report

Project: Pehla Kadam support message classification and reply drafting

## 1. What I did

- I used the AI model `gemini-flash-lite-latest` (Google AI Studio, called through the API) to give each of the 200 messages one of the 8 allowed intents. This is the first pass.
- I then ran a second pass with the same model using a separate reviewer prompt. It was shown the first label and asked to re-check it. Because it saw the first label, it is not fully independent.
- The same model drafted the 10 replies from the company policy.
- I compared both passes, looked at every difference, and fixed the final labels.
- I did not change any customer message. Message IDs and order are the same as the input file.

## 2. Important note

- This is NOT human-checked accuracy. Nobody manually verified the labels against a true answer key.
- When the two passes agree, it only means two AI/rule checks gave the same label. It does not prove the label is correct.

## 3. Numbers

- Total messages: 200
- Messages reviewed in the second pass: 200
- Disagreements between first and second pass: 0
- Labels corrected in the final result: 0
- Disagreements where the first pass was kept: 0

The two passes agreed on every message.

### Cases that are still a bit unclear

27 messages (7 different sentences) could fit more than one intent. I chose the intent that matches the main problem:

- "paisa kat gaya but course nahi khula" (3 messages): could be payment_failed or course_access. Final: payment_failed.
- "i paid 249 but it shows payment pending" (3 messages): could be payment_failed or course_access. Final: payment_failed.
- "refund process kya hai? 3 din pehle liya tha" (4 messages): could be refund_request (info question) or refund eligibility. Final: refund_request.
- "please cancel my order and return my money" (7 messages): could be refund_request or payment_failed (no debit issue stated). Final: refund_request.
- "where do i find my purchased course" (2 messages): could be course_access or login_issue. Final: course_access.
- "after certificate will companies call me" (5 messages): could be job_guarantee_question or certificate_not_received. Final: job_guarantee_question.
- "upi se pay kiya, amount deducted, access nahi mila" (3 messages): could be payment_failed or course_access. Final: payment_failed.

## 4. Intent distribution (final)

| Intent | Count |
|---|---|
| payment_failed | 19 |
| refund_request | 26 |
| certificate_not_received | 24 |
| login_issue | 25 |
| course_access | 16 |
| price_question | 34 |
| job_guarantee_question | 23 |
| stop_messages | 33 |
| Total | 200 |

## 5. Automatic checks

| Check | Result |
|---|---|
| CSV header is message_id,intent,draft_reply | Pass |
| Exactly 200 records | Pass |
| No duplicate message IDs | Pass |
| No missing IDs and same order as input | Pass |
| Only the eight permitted intents | Pass |
| Exactly 10 non-empty draft replies | Pass |
| At least one draft per intent | Pass |
| Every reply under 60 words | Pass |
| No emojis in replies | Pass |
| Policy compliance (rule checks per intent) | Pass |
| Original messages untouched (xlsx rows == csv rows) | Pass |
| Every pass-1/pass-2 disagreement has an adjudication | Pass |

Overall result: all checks passed.

## 6. Cost

These are real token counts from my run (`output/usage_log_*.json`), not estimates.

- Model: `gemini-flash-lite-latest`
- API calls: 18
- Input tokens for 200 messages: 18,570
- Output tokens for 200 messages: 11,794
- Cost for 200 messages: USD 0 if the key is on the Google AI Studio free tier (this is the tier I used; free-tier limits can change).
- Cost per 1,000 messages on the free tier: USD 0.
- Scaling: 1,000 messages is about 92,850 input and 58,970 output tokens (5 times my run, same share of messages getting replies).
- If a paid tier were used, cost = (input tokens x input price + output tokens x output price) / 1,000,000, using Google's current price for this model. I did not look up or assume that price here.

## 7. Limitations

- There is no human-verified answer key, so true accuracy is unknown.
- The data has only about 40 different sentences repeated with small extra words (like pls, sir, urgent). Real messages will be harder.
- The second pass used the same model as the first pass and saw its label, so agreement can overstate quality.
- Free-tier models can give different answers on different runs, and free tiers can use prompts for training. These are fictional messages.
- The output is a CSV and an Excel file only. There is no Google Sheets link and nothing is deployed.

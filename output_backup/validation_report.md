# Validation Report

Project: Pehla Kadam support message classification and reply drafting

## 1. What I did

- I read all 200 messages and gave each one exactly one of the 8 allowed intents.
- I used Claude (an AI tool) to help with the labels and the 10 replies. The labels came from the first pass.
- Then I did a second check using a different method: simple rules based on words and phrases.
- I compared both results, looked at every difference, and fixed the final labels.
- I did not change any customer message, and message IDs and order are the same as the input file.

## 2. Important note

- This is NOT human-checked accuracy. Nobody manually verified the labels against a true answer key.
- When I say the two passes agree, it only means the two methods gave the same label. It does not prove the label is correct.

## 3. Numbers

- Total messages: 200
- Messages reviewed in the second pass: 200
- Disagreements between first and second pass: 5 (M022, M050, M115, M123, M200)
- Labels corrected in the final result: 0
- Disagreements where the first pass was right and the second pass was wrong: 5

### The disagreements

All of them are the same type of message: "after certificate will companies call me". The second pass saw the word "certificate" and chose certificate_not_received. But the customer is asking if companies will hire or call them, so the right label is job_guarantee_question. I kept job_guarantee_question for these messages.

- M022: "after certificate will companies call me ?" -> final: job_guarantee_question
- M050: "Please help. after certificate will companies call me" -> final: job_guarantee_question
- M115: "after certificate will companies call me pls" -> final: job_guarantee_question
- M123: "after certificate will companies call me" -> final: job_guarantee_question
- M200: "hello sir, after certificate will companies call me ?" -> final: job_guarantee_question

### Cases that are still a bit unclear

27 messages (7 different sentences) could fit more than one intent. I picked the one that matches the main problem:

- "paisa kat gaya but course nahi khula" (3 messages): could be payment_failed or course_access. I chose payment_failed.
- "i paid 249 but it shows payment pending" (3 messages): could be payment_failed or course_access. I chose payment_failed.
- "refund process kya hai? 3 din pehle liya tha" (4 messages): could be refund_request (info question) or refund eligibility. I chose refund_request.
- "please cancel my order and return my money" (7 messages): could be refund_request or payment_failed (no debit issue stated). I chose refund_request.
- "where do i find my purchased course" (2 messages): could be course_access or login_issue. I chose course_access.
- "after certificate will companies call me" (5 messages): could be job_guarantee_question or certificate_not_received. I chose job_guarantee_question.
- "upi se pay kiya, amount deducted, access nahi mila" (3 messages): could be payment_failed or course_access. I chose payment_failed.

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

I did not run a paid API, so this cost is an estimate, not a measured number.

- Model used for the estimate: claude-haiku-5-5 (price: USD 0.1 per 1 million input tokens, USD 0.5 per 1 million output tokens).
- Token assumption: 1 token is about 3.5 characters. This is my assumption, not a measured value.
- For 200 messages: about 18,976 input tokens and 9,059 output tokens = about USD 0.0064.
- For 1,000 messages: about 94,880 input tokens and 45,295 output tokens = about USD 0.0321.
- Calculation: (input tokens x 0.10 / 1,000,000) + (output tokens x 0.50 / 1,000,000).
- The estimate counts the first pass, the second pass and the replies. In my run the second pass used simple rules, so it cost nothing.
- Free options (like Groq or Google AI Studio free tiers) could make the cost USD 0 because this job is only about 18 requests. Limits can change, so check before using.

## 7. Limitations

- There is no human-verified answer key, so true accuracy is unknown.
- The data has only about 40 different sentences repeated with small extra words (like pls, sir, urgent). Real messages will be harder.
- The second pass uses simple rules, which is weaker than a human or a strong AI reviewer.
- The output is a CSV and an Excel file only. There is no Google Sheets link and nothing is deployed.
- The API mode code was tested only with a fake (mock) server, not with a real provider.
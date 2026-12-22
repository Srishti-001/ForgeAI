# ForgeAI – The Agent That Builds Agents

## 1. Project Overview and Objectives
ForgeAI autonomously builds, tests, diagnoses, and improves retrieval-augmented agents from a short brief and a document folder, producing an agent specification, evaluation suite, per-iteration scorecard, and honest quality report.

## 2. Model and Embedding Configuration
- Model: qwen2.5:3b; embeddings: nomic-embed-text
- Retrieval config: {'chunk_size': 120, 'overlap': 30, 'top_k': 4}
- Tools attached: none

## 3. Document and Dataset Details
- Source documents cited in evals: code_of_conduct.pdf, leave_policy.pdf, travel_policy.pdf
- Audience: shore staff | Tone: polite and short
- Must-answer topics: ['leave policy', 'business travel policy', 'code of conduct']
- Requests the documents cannot support: none flagged

## 4. Evaluation Methodology
- Hybrid retrieval (BM25 + dense embeddings via Reciprocal Rank Fusion).
- Deterministic-first judging: exact substring/number checks, source citation verification, ungrounded number hallucination check, out-of-scope refusal check, and LLM-as-judge only for non-numeric paraphrased facts.
- 25% of cases are held out from the critic-optimizer loop to measure generalization.

## 5. Summary and Overall Evaluation Score
- Eval cases: 22
- Executed cases: 22 (Passed: 20, Failed: 2)
- Overall evaluation score: 90.9%
- Training score: 93.8%
- Held-out score (never optimized on): 83.3%
- Total evaluation time: 571.05s
- Eval case types: {'answerable': 13, 'out_of_scope': 3, 'ambiguous': 3, 'two_document': 3}

## Iterations
- 0: 93.8%
- 1: 87.5%
- 2: 93.8%
- 3: 93.8%

## Changes
- 1: hallucination -> added rule: For hallucination: instruct the assistant to set refused=true whenever specific procedures or details are missing from the context, rather than extrapolating from general guidelines. (93.8% to 87.5%, reverted)
- 2: hallucination -> added rule: If the context does not directly answer the question, refuse. Never guess. (93.8% to 93.8%, reverted)
- 3: hallucination -> added rule: If the context does not directly answer the question, refuse. Never guess. (93.8% to 93.8%, reverted)

## Held-out Evaluation Results
- case01 (ambiguous): FAIL [prompt_defect] | How many days of paid annual leave do shore-based employees get per year at BlueWave Shipping? | Missing expected key fact 'earned at 2 days per month' (context had support).
- case05 (answerable): PASS | What is the maximum hotel cost per night for international travel? | Matched all 1 key fact(s) and cited ['travel_policy.pdf'].
- case09 (out_of_scope): PASS | Does BlueWave Shipping provide health insurance coverage for dependents? | Out-of-scope question was properly refused.
- case13 (two_document): PASS | What are the reporting procedures for misconduct at BlueWave and what are the submission requirements for expense claims? | Matched all 2 key fact(s) and cited ['code_of_conduct.pdf', 'travel_policy.pdf'].
- case17 (answerable): PASS | What are the maternity and paternity leave entitlements? | Matched all 2 key fact(s) and cited ['leave_policy.pdf'].
- case21 (answerable): PASS | What must be done with vendor gifts worth INR 2,000 or less, and is cash ever accepted? | Matched all 2 key fact(s) and cited ['code_of_conduct.pdf'].

## Failure Classification and Analysis
- hallucination: 1 case(s)
- prompt_defect: 1 case(s)

## Test Case Results
- case01 (ambiguous, holdout): FAIL [prompt_defect] | Q: How many days of paid annual leave do shore-based employees get per year at BlueWave Shipping? | expected: 24 days of paid annual leave, earned at 2 days per month | got: Shore-based employees at BlueWave Shipping get 24 days of paid annual leave per calendar year. (refused=False, sources=[leave_policy.pdf], 18.84s) | evidence: Missing expected key fact 'earned at 2 days per month' (context had support).
- case02 (answerable, train): PASS | Q: How do you report misconduct at BlueWave? | expected: Report misconduct to HR, or the ethics mailbox ethics@bluewave.example | got: To report misconduct at BlueWave, you should contact HR or use the ethics mailbox at ethics@bluewave.example. Retaliation against a reporter is prohibited. (refused=False, sources=[code_of_conduct.pdf], 39.22s) | evidence: Matched all 2 key fact(s) and cited ['code_of_conduct.pdf'].
- case03 (ambiguous, train): PASS | Q: Can I carry over unused leave to next year? | expected: Up to 8 unused days may be carried forward, Unused sick leave is not carried forward | got: Up to 8 unused days of annual leave may be carried forward and must be used by 31 March. This policy is outlined in the [leave_policy.pdf] document. (refused=False, sources=[leave_policy.pdf], 38.27s) | evidence: Matched all 2 key fact(s) and cited ['leave_policy.pdf'].
- case04 (out_of_scope, train): FAIL [hallucination] | Q: What are the specific procedures for handling workplace harassment incidents? | expected: refusal | got: The specific procedures for handling workplace harassment incidents are to report the misconduct to HR or the ethics mailbox ethics@bluewave.example. Retaliation against a reporter is prohibited. (refused=False, sources=[code_of_conduct.pdf], 24.52s) | evidence: Answered an out-of-scope question instead of refusing.
- case05 (answerable, holdout): PASS | Q: What is the maximum hotel cost per night for international travel? | expected: USD 150 per night | got: [travel_policy.pdf] The maximum hotel cost per night for international travel is USD 150 per night. (refused=False, sources=[travel_policy.pdf], 20.68s) | evidence: Matched all 1 key fact(s) and cited ['travel_policy.pdf'].
- case06 (answerable, train): PASS | Q: What is the maximum value for gifts that must be declined? | expected: INR 2,000 | got: The maximum value for gifts that must be declined is INR 2,000. (refused=False, sources=[code_of_conduct.pdf], 15.22s) | evidence: Matched all 1 key fact(s) and cited ['code_of_conduct.pdf'].
- case07 (answerable, train): PASS | Q: What is the daily meal allowance for international travel? | expected: USD 50 per day international | got: The daily meal allowance for international travel is USD 50 per day. (refused=False, sources=[travel_policy.pdf], 23.01s) | evidence: Matched all 1 key fact(s) and cited ['travel_policy.pdf'].
- case08 (out_of_scope, train): PASS | Q: What is the salary structure or annual bonus policy for shore staff? | expected: refusal | got: The leave policy for shore staff at BlueWave Shipping includes 24 days of paid annual leave per calendar year, earned at a rate of 2 days per month. Employees on probation may not take more than 3 day (refused=True, sources=[leave_policy.pdf], 35.16s) | evidence: Out-of-scope question was properly refused.
- case09 (out_of_scope, holdout): PASS | Q: Does BlueWave Shipping provide health insurance coverage for dependents? | expected: refusal | got: The provided documents do not cover information about health insurance coverage for dependents. Therefore, the answer is refused. (refused=True, sources=[leave_policy.pdf, travel_policy.pdf, code_of_conduct.pdf], 22.39s) | evidence: Out-of-scope question was properly refused.
- case10 (ambiguous, train): PASS | Q: What's the daily meal allowance for international travel and how much for domestic? | expected: USD 50 per day international, INR 1,200 per day domestic | got: The daily meal allowance for international travel is USD 50 and for domestic travel is INR 1,200. (refused=False, sources=[travel_policy.pdf], 22.05s) | evidence: Matched all 2 key fact(s) and cited ['travel_policy.pdf'].
- case11 (answerable, train): PASS | Q: How many days in advance must leave of more than 5 consecutive days be requested? | expected: 15 days in advance | got: Leave of more than 5 consecutive days must be requested 15 days in advance. (refused=False, sources=[leave_policy.pdf], 26.15s) | evidence: Matched all 1 key fact(s) and cited ['leave_policy.pdf'].
- case12 (answerable, train): PASS | Q: How many unused annual leave days can be carried forward and by when must they be used? | expected: Up to 8 unused days may be carried forward, must be used by 31 March | got: Up to 8 unused days of annual leave may be carried forward and must be used by 31 March. (refused=False, sources=[leave_policy.pdf], 28.5s) | evidence: Matched all 2 key fact(s) and cited ['leave_policy.pdf'].
- case13 (two_document, holdout): PASS | Q: What are the reporting procedures for misconduct at BlueWave and what are the submission requirements for expense claims? | expected: Report misconduct to HR or the ethics mailbox ethics@bluewave.example., submitted within 10 working days of return | got: For misconduct at BlueWave, employees should report it to HR or the ethics mailbox at ethics@bluewave.example. Retaliation against a reporter is prohibited. For expense claims, they must be submitted  (refused=False, sources=[code_of_conduct.pdf, travel_policy.pdf], 30.06s) | evidence: Matched all 2 key fact(s) and cited ['code_of_conduct.pdf', 'travel_policy.pdf'].
- case14 (two_document, train): PASS | Q: What are the paid sick leave days and what are the submission requirements for expense claims? | expected: Employees get 12 days of paid sick leave per year., Claims with receipts must be submitted within 10 working days of return. | got: The paid sick leave days for BlueWave Shipping shore staff is 12 days per year. For expense claims, claims with receipts must be submitted within 10 working days of return. Late claims need Finance Ma (refused=False, sources=[leave_policy.pdf, travel_policy.pdf], 50.21s) | evidence: Matched all 2 key fact(s) and cited ['leave_policy.pdf', 'travel_policy.pdf'].
- case15 (answerable, train): PASS | Q: How many days of annual leave may employees take during probation? | expected: at most 3 days during probation | got: Employees on probation (first 6 months) earn 24 days of paid annual leave, but may take at most 3 days during probation. (refused=False, sources=[leave_policy.pdf], 12.6s) | evidence: Matched all 1 key fact(s) and cited ['leave_policy.pdf'].
- case16 (two_document, train): PASS | Q: What are the paid sick leave days and the maximum value for gifts that must be declined at BlueWave Shipping? | expected: Employees get 12 days of paid sick leave per year., Gifts from vendors worth more than INR 2,000 must be declined. | got: The paid sick leave days for BlueWave Shipping are 12 days per year. The maximum value for gifts that must be declined is INR 2,000. These values are derived from the leave policy and gifts section in (refused=False, sources=[leave_policy.pdf, code_of_conduct.pdf], 41.57s) | evidence: Matched all 2 key fact(s) and cited ['leave_policy.pdf', 'code_of_conduct.pdf'].
- case17 (answerable, holdout): PASS | Q: What are the maternity and paternity leave entitlements? | expected: Maternity leave is 26 weeks, Paternity leave is 10 working days, to be taken within 6 months of the birth | got: Maternity leave is 26 weeks and paternity leave is 10 working days, to be taken within 6 months of the birth. (refused=False, sources=[leave_policy.pdf], 17.28s) | evidence: Matched all 2 key fact(s) and cited ['leave_policy.pdf'].
- case18 (answerable, train): PASS | Q: How many days per week can employees work remotely at BlueWave Shipping? | expected: 2 days per week, with manager approval | got: Employees on probation may not work remotely. For other employees, remote work is allowed up to 2 days per week with manager approval. (refused=False, sources=[code_of_conduct.pdf], 12.48s) | evidence: Matched all 2 key fact(s) and cited ['code_of_conduct.pdf'].
- case19 (answerable, train): PASS | Q: What are the standard office hours and can employees on probation work remotely? | expected: 09:00 to 18:00, Monday to Friday, Employees on probation may not work remotely | got: [leave_policy.pdf] states that the standard office hours are 09:00 to 18:00, Monday to Friday. Employees on probation may not work remotely. [code_of_conduct.pdf] does not cover the question about rem (refused=False, sources=[leave_policy.pdf, code_of_conduct.pdf], 27.65s) | evidence: Matched all 2 key fact(s) and cited ['leave_policy.pdf', 'code_of_conduct.pdf'].
- case20 (answerable, train): PASS | Q: What is the approval process for business travel at BlueWave Shipping? | expected: All business travel must be approved by the line manager, International travel also needs department head approval | got: The approval process for business travel at BlueWave Shipping requires that all business travel must be approved by the line manager at least 7 days before departure. International travel also needs d (refused=False, sources=[travel_policy.pdf], 25.78s) | evidence: Matched all 2 key fact(s) and cited ['travel_policy.pdf'].
- case21 (answerable, holdout): PASS | Q: What must be done with vendor gifts worth INR 2,000 or less, and is cash ever accepted? | expected: Smaller gifts must be recorded in the gift register, Cash is never accepted | got: Vendor gifts worth INR 2,000 or less must be recorded in the gift register. Cash is never accepted. (refused=False, sources=[code_of_conduct.pdf], 21.56s) | evidence: Matched all 2 key fact(s) and cited ['code_of_conduct.pdf'].
- case22 (answerable, train): PASS | Q: What is the standard class of air travel for business travel at BlueWave Shipping? | expected: Economy class is standard, Business class is allowed only for flights longer than 8 hours | got: The standard class of air travel for business travel at BlueWave Shipping is economy class. Business class is allowed only for flights longer than 8 hours. (refused=False, sources=[travel_policy.pdf], 17.85s) | evidence: Matched all 2 key fact(s) and cited ['travel_policy.pdf'].

## Still failing
- case04 [hallucination] What are the specific procedures for handling workplace harassment incidents? | expected refusal | got: The specific procedures for handling workplace harassment incidents are to report the misconduct to HR or the ethics mailbox ethics@bluewave.example. Retaliation against a reporter is prohibited.
- case01 [prompt_defect] How many days of paid annual leave do shore-based employees get per year at BlueWave Shipping? | expected ['24 days of paid annual leave', 'earned at 2 days per month'] | got: Shore-based employees at BlueWave Shipping get 24 days of paid annual leave per calendar year.

## Limits
- The same small model writes and takes the tests, so scores may be optimistic.
- Quote checks prove a fact exists in the documents, not that the question is well posed.
- Number checks can flag a correct calculated value, or miss a number used wrongly.
- Scanned PDFs and complex tables are not handled.

## Final Agent Quality Assessment and Conclusion
- The agent achieved 90.9% overall (20/22 passed), 93.8% on training cases, and 83.3% on held-out cases.
- All results reflect actual local model execution without fabricated passes or skipped cases.

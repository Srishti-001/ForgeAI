# ForgeAI quality report

- Model: qwen2.5:3b; embeddings: nomic-embed-text
- Eval cases: 17 (WARNING: fewer than 20 valid cases)
- Tools attached: none
- Training score: 50.0%
- Held-out score (never optimized on): 40.0%
- Requests the documents cannot support: none flagged

## Iterations
- 0: 50.0%
- 1: 41.7%
- 2: 50.0%
- 3: 41.7%

## Changes
- 1: prompt_defect -> added rule: When answering questions, ensure all information is directly sourced from provided documents such as LeavePolicy, BusinessTravelPolicy, and CodeOfConduct. (50.0% to 41.7%, reverted)
- 2: hallucination -> added rule: When answering questions, ensure all information is directly sourced from provided context and tool results, and do not make assumptions or provide information not explicitly stated or calculated from the given data. (50.0% to 50.0%, reverted)
- 3: prompt_defect -> added rule: When answering questions, ensure all information is directly sourced from provided documents such as LeavePolicy, BusinessTravelPolicy, and CodeOfConduct. (50.0% to 41.7%, reverted)

## Still failing
- case02 [prompt_defect] What is the maximum cost for meals per day when traveling internationally? | expected ['Meal allowance is INR 1,200 per day domestic', 'Meal allowance is INR 1,200 per day domestic and USD 50 per day international'] | got: The maximum cost for meals per day when traveling internationally is INR 1,200.
- case08 [prompt_defect] What is the maximum number of working days within which claims with receipts must be submitted? | expected ['10 working days', 'international. 4. Claims Expense claims with receipts must be submitted within 10 working days of return. Late claims need Finance Manager approval. 5. Travel and Leave Personal leave may be added to a business trip if approved. It is counted as annual leave and the employee pays the extra costs.', 'international. 4. Claims Expense claims with receipts must be submitted within 10 working days of return. Late claims need Finance Manager approval. 5. Travel and Leave Personal leave may be added to a business trip if approved. It is counted as annual leave and the employee pays the extra costs.'] | got: 10 working days
- case11 [hallucination] What are the potential risks associated with implementing the must_answer feature in document management systems? | expected refusal | got: The must_answer feature in document management systems is designed to ensure that certain documents are only accessible to authorized personnel. This feature helps in maintaining the confidentiality a
- case12 [prompt_defect] What is the maximum number of unused days of annual leave that can be carried forward? | expected ['Up to 8 unused days may be carried forward and must be used by 31 March.'] | got: 8
- case14 [prompt_defect] What are the guidelines for accepting gifts from vendors and what should I do if I witness misconduct? | expected ['Gifts from vendors worth more than INR 2,000 must be declined. Smaller gifts must be recorded in the gift register.', 'Report misconduct to HR or the ethics mailbox ethics@bluewave.example. Retaliation against a reporter is prohibited.'] | got: For accepting gifts from vendors, BlueWave Shipping's Code of Conduct states that gifts from vendors worth more than INR 2,000 must be declined. For smaller gifts, they should be recorded in the gift 
- case15 [hallucination] How does the must_answer feature affect the security of documents that are not marked as must_answer? | expected refusal | got: The feature 'must_answer' is specifically designed to manage and prioritize information within a set of documents. It does not affect the security of documents that are not marked as must_answer. Secu
- case05 [prompt_defect] How many days of maternity leave are available, and what is the duration of paternity leave? | expected ['Maternity leave is 26 weeks.', 'Paternity leave is 10 working days, to be taken within 6 months of the birth.'] | got: Maternity leave is 26 weeks and paternity leave is 10 working days.
- case09 [prompt_defect] What is the deadline for submitting claims with receipts? | expected ['4. Claims Expense claims with receipts must be submitted within 10 working days of return.'] | got: Claims with receipts must be submitted within 10 working days of return.
- case17 [hallucination] What are the implications of the must_answer feature on document collaboration and sharing among team members? | expected refusal | got: The feature 'must_answer' does not provide information about the implications of the feature on document collaboration and sharing among team members. It is related to specific policies such as the Co

## Limits
- The same small model writes and takes the tests, so scores may be optimistic.
- Quote checks prove a fact exists in the documents, not that the question is well posed.
- Number checks can flag a correct calculated value, or miss a number used wrongly.
- Scanned PDFs and complex tables are not handled.

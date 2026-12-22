"""Every prompt the factory uses, kept together so they can be reviewed."""

QUESTIONS = """Brief: {brief}
Document excerpts:
{excerpts}
Ask at most 5 short clarifying questions about how the assistant should behave: its audience, tone,
topics to cover or refuse, and answer style. Never ask about one user's personal case."""

REQUIREMENTS = """Brief: {brief}
Requester answers: {answers}
Document excerpts:
{excerpts}
Write the requirements. must_answer: topics the requester wants answered (take them from the brief and
answers, even if the excerpts do not cover them). must_refuse: topics the assistant must decline."""

SUPPORTED = """Topic: {topic}
Passages:
{passages}
Do the passages explicitly contain rules or facts that directly answer questions about "{topic}"?
Set supported=false and quote="" if the topic is absent or only tangentially related.
If supported=true, copy one exact supporting sentence about "{topic}" into quote."""

AGENT = """Requirements: {requirements}
Document files: {files}
Write the system prompt for an assistant that meets these requirements. It must answer only from the
supplied context and tool results, name its exact source file names, include all relevant conditions
and exceptions, and refuse when the context lacks the requested facts or procedures.
Do not put document facts in the prompt."""

TOOLS = """Brief: {brief}
Requirements: {requirements}
Which of these tools are truly needed: calculator (cost or number sums), current_date (questions that
depend on today), weather (the user asks about weather)? List only needed ones."""

CASE = """Passages:
{passages}
Write one short user question answered by {what}, plus 1 or 2 short key_facts
(3 to 10 words each) copied word-for-word from the passages.
Do not repeat the key_facts verbatim in the question. Do not return quotes or sources;
they are selected from the documents separately. Avoid repeating: {done}"""

TWO_DOC = """Passage 1:
{p1}

Passage 2:
{p2}

Write one short user question that requires BOTH Passage 1 and Passage 2 to answer.
Return exactly 2 short key_facts (3 to 10 words each):
- first key_fact copied word-for-word from Passage 1
- second key_fact copied word-for-word from Passage 2
Do not repeat the key_facts verbatim in the question. Avoid repeating: {done}"""

VERIFY = """Passages:
{passages}
Answer briefly, giving only what is asked: {question}"""

AMBIGUOUS = """Passage:
{passage}
Write one short, casual, loosely worded question answered by this passage, plus 1 or 2 short
key_facts (at most 8 words each) copied word-for-word from it. Do not repeat the key_facts
verbatim in the question. Do not return quotes or sources.
Avoid repeating: {done}"""

OUT_OF_SCOPE = """An assistant has documents on: {summary}
Write one short, realistic user question that these documents do NOT answer.
Avoid repeating: {done}"""

CHECK_UNANSWERABLE = """Question: {question}
Passages:
{passages}
Can the question be answered from the passages?"""

PLAN = """Question: {question}
Tools:
{tools}
CSV columns: {columns}
Tool results so far: {results}
Choose the next tool call, or tool "none" if you have enough."""

ANSWER = """Context:
{context}

Tool results:
{results}

Question: {question}
Reply with JSON: answer, sources (exact file names from [filename] tags used), refused (true only if the context does not cover the question).
Rules:
- Be polite and concise, but NEVER omit conditions, exceptions, approval requirements, units, or deadlines from the context.
- Answer every part of the question. If a question asks broadly about a topic (e.g. leave carry-forward or travel class), include all applicable rules and exceptions from the context.
- If the question asks for specific procedures, rules, or details not explicitly stated in the context, set refused=true instead of guessing or citing general guidelines."""

FACT = """Question: {question}
Expected fact: {fact}
Answer: {answer}
Does the answer accurately convey the expected fact (including its key entities, numbers, units, and conditions), even if worded differently or using pronouns?
Reply yes=true only if the meaning and required conditions are preserved. Extra unrelated text does not count in its favour."""

FIX = """An assistant failed these test questions (failure type: {kind}).
{failures}
Its current instructions:
{system}
Write ONE short general rule to add that fixes this kind of failure.
- For hallucination: instruct the assistant to set refused=true whenever specific procedures or details are missing from the context, rather than extrapolating from general guidelines.
- For prompt_defect: instruct the assistant to include all conditions, exceptions, and exact source file names.
No document facts, names or numbers."""

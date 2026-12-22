"""Intake interviewer, groundability guard and agent generator."""
import re
from typing import List
from pydantic import BaseModel
from . import llm, prompts

class Questions(BaseModel):
    questions: List[str]

class Requirements(BaseModel):
    scope: str
    audience: str
    tone: str
    must_answer: List[str]
    must_refuse: List[str]

class Support(BaseModel):
    supported: bool
    quote: str

class Prompt(BaseModel):
    system_prompt: str

class Needed(BaseModel):
    tools: List[str]

def norm(s):
    return re.sub(r"\s+", " ", str(s).lower().replace(",", "")).strip(" .")

def excerpts(docs):
    share = 9000 // len(docs)
    return "\n".join(f"--- {n} ---\n{t[:share]}" for n, t in docs.items())

def intake(brief, docs, auto):
    answers = []
    if not auto:
        q = llm.ask(prompts.QUESTIONS.format(brief=brief, excerpts=excerpts(docs)), Questions)
        for text in (q.questions[:5] if q else []):
            answers.append(f"Q: {text} A: {input(text + ' (Enter to skip) > ').strip() or 'no preference'}")
    req = llm.ask(prompts.REQUIREMENTS.format(brief=brief, answers=answers, excerpts=excerpts(docs)), Requirements)
    if not req:
        raise SystemExit("The model could not write requirements. Try a larger model.")
    return req.model_dump()

def guard(req, index):
    """A topic counts as supported only if the model's quote really is in the documents."""
    kept, flags = [], []
    for topic in req["must_answer"]:
        passages = "\n".join(h["text"] for h in index.search(topic, 5))
        s = llm.ask(prompts.SUPPORTED.format(topic=topic, passages=passages), Support)
        if s and s.supported and len(s.quote) > 8 and norm(s.quote) in norm(passages):
            kept.append(topic)
        else:
            flags.append(topic)
    req["must_answer"] = kept
    req["must_refuse"] = list(dict.fromkeys(req["must_refuse"] + flags))
    req["unsupported_requests"] = flags
    return req

def generate(brief, req, docs):
    files = ", ".join(sorted(docs))
    p = llm.ask(prompts.AGENT.format(requirements=req, files=files), Prompt)
    system = p.system_prompt if p else f"You help {req['audience']} with {req['scope']}. Tone: {req['tone']}."
    system += (f"\nRules: use only the context and tool results. Available document files: {files}. "
               "Cite exact file names in sources. Answer every part of the question completely with all "
               "exact numbers, units, conditions, and exceptions from the context. If the requested facts "
               "or specific procedures are not in the context, set refused to true and say the documents "
               "do not cover it.")
    if req["must_refuse"]:
        system += "\nAlways refuse these topics: " + "; ".join(req["must_refuse"])
    n = llm.ask(prompts.TOOLS.format(brief=brief, requirements=req), Needed)
    wanted = set(n.tools if n else [])
    text = norm(brief + " " + req["scope"] + " " + " ".join(req["must_answer"]))
    # keyword gates stop a small model from attaching unrelated tools
    gates = {"calculator": r"cost|price|calculat|total|budget|amount|sum",
             "current_date": r"today|date|deadline|expir|how long until|days left",
             "weather": r"weather|forecast|temperature|rain|wind"}
    selected = [t for t, g in gates.items() if t in wanted and re.search(g, text)]
    if any(n.lower().endswith(".csv") for n in docs):
        selected.insert(0, "csv_lookup")
    return {"system_prompt": system, "tools": selected,
            "retrieval": {"chunk_size": 120, "overlap": 30, "top_k": 4},
            "output_contract": {"answer": "string", "sources": "list of file names", "refused": "boolean"}}

"""Eval set generator and judge."""
import json, random, re
from pathlib import Path
from typing import List
from pydantic import BaseModel, ConfigDict, Field, constr
from . import llm, prompts
from .docs import chunk
from .factory import norm

ShortFact = constr(min_length=1, max_length=80)

class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: constr(min_length=10, max_length=180)
    key_facts: List[ShortFact] = Field(min_length=1, max_length=2)

class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: constr(min_length=10, max_length=180)

class Yes(BaseModel):
    yes: bool

def numbers(s):
    return {float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(s).replace(",", ""))}

def _sentences(source):
    text = source["text"].strip()
    if not text:
        return []
    if source["source"].lower().endswith(".csv"):
        return [line.strip() for line in text.splitlines() if line.strip()]
    normalized = re.sub(r"\s+", " ", text)
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", normalized) if s.strip()]
    merged = []
    for part in parts:
        if merged and re.fullmatch(r"\d+\.", merged[-1]):
            merged[-1] = f"{merged[-1]} {part}"
        else:
            merged.append(part)
    return merged

def _near_duplicate(question, seen_questions):
    q_words = set(re.findall(r"[a-z0-9]+", norm(question)))
    if not q_words:
        return False
    for prev in seen_questions:
        p_words = set(re.findall(r"[a-z0-9]+", prev))
        if p_words and len(q_words & p_words) / len(q_words | p_words) >= 0.85:
            return True
    return False

def _supporting_sentences(facts, sources, docs):
    selected, fact_sources = [], []
    for fact in facts:
        eligible = [source["source"] for source in sources
                    if norm(fact) in norm(source["text"])]
        candidates = [(sentence, source) for source in eligible
                      for sentence in _sentences({"source": source, "text": docs[source]})]
        match = next(((sentence, source) for sentence, source in candidates
                      if norm(fact) in norm(sentence)), None)
        if match is None:
            return None, None
        if match[0] not in selected:
            selected.append(match[0])
        fact_sources.append(match[1])
    return selected, fact_sources

def _valid(case, quotes):
    if not case or not case.key_facts or not quotes or len(case.question) < 10:
        return "missing question, facts, or supporting text"
    if any(len(f.split()) > 14 for f in case.key_facts):
        return "a key fact is longer than 14 words"
    if not all(norm(f) and any(norm(f) in norm(q) for q in quotes)
               for f in case.key_facts):
        return "a key fact does not appear in the selected sentence(s)"
    if any(norm(f) in norm(case.question) for f in case.key_facts):
        return "the question gives away a key fact"
    return None

def generate(index, req, docs, brief, output_path=None, existing_cases=None):
    rng = random.Random(7)
    pool = [c for c in chunk(docs, 60, 20) if c["text"].strip()]
    rng.shuffle(pool)
    cases = [dict(c) for c in (existing_cases or [])]
    seen = {norm(c["question"]) for c in cases}
    targets = {"answerable": 13, "two_document": 3, "ambiguous": 3, "out_of_scope": 3}
    if len(docs) < 2:
        targets["two_document"] = 0
    target_total = sum(targets.values())
    max_attempts = 80
    kinds = list(targets)
    next_kind = 0

    def save():
        if output_path is not None:
            Path(output_path).write_text(json.dumps(cases, indent=2), encoding="utf-8")

    def add(kind, case, quotes, sources):
        key = norm(case.question)
        if key in seen or _near_duplicate(case.question, seen):
            return "duplicate question"
        seen.add(key)
        cases.append({"id": f"case{len(cases) + 1:02d}", "type": kind,
                      "question": case.question, "key_facts": list(dict.fromkeys(case.key_facts)),
                      "quotes": quotes, "sources": sorted(set(sources)),
                      "holdout": len(cases) % 4 == 0})
        save()
        return None

    def count(kind):
        return sum(c["type"] == kind for c in cases)

    if len(docs) < 2:
        targets["two_document"] = 0
        target_total = sum(targets.values())
    save()
    for attempt in range(1, max_attempts + 1):
        kind = None
        for offset in range(len(kinds)):
            candidate = kinds[(next_kind + offset) % len(kinds)]
            if count(candidate) < targets[candidate]:
                kind = candidate
                next_kind = (kinds.index(candidate) + 1) % len(kinds)
                break
        if kind is None:
            break
        reason = None
        if not pool:
            reason = "no readable document passages"
        elif kind == "out_of_scope":
            question = llm.ask(prompts.OUT_OF_SCOPE.format(
                summary=brief + " Files: " + ", ".join(docs),
                done=[c["question"] for c in cases][-12:]), Question,
                retries=1, num_predict=120)
            if not question:
                reason = "model returned no valid question"
            elif "_" in question.question or "must answer" in question.question.lower():
                reason = "question contains an internal field or instruction"
            else:
                passages = "\n".join(h["text"] for h in index.search(question.question, 6))
                check = llm.ask(prompts.CHECK_UNANSWERABLE.format(
                    question=question.question, passages=passages), Yes,
                    retries=1, num_predict=40)
                if not check:
                    reason = "could not validate that the question is out of scope"
                elif check.yes:
                    reason = "question is answerable from the documents"
                elif norm(question.question) in seen or _near_duplicate(question.question, seen):
                    reason = "duplicate question"
                else:
                    seen.add(norm(question.question))
                    cases.append({"id": f"case{len(cases) + 1:02d}", "type": kind,
                                  "question": question.question, "key_facts": [], "quotes": [],
                                  "sources": [], "holdout": len(cases) % 4 == 0})
                    save()
        else:
            used_quotes = {norm(q) for c in cases for q in c["quotes"]}
            uncovered = [c for c in pool if any(norm(s) not in used_quotes and len(s.split()) >= 5 for s in _sentences(c))]
            covered = [c for c in pool if c not in uncovered]
            active_pool = uncovered + covered
            ch = active_pool[(attempt - 1) % len(active_pool)]
            if kind == "two_document":
                others = [h for h in index.search(ch["text"], 12) if h["source"] != ch["source"]]
                if not others:
                    others = [c for c in pool if c["source"] != ch["source"]]
                if not others:
                    reason = "no supporting passage from a second document"
                else:
                    other = rng.choice(others[:3])
                    chosen = [ch, other]
            else:
                chosen = [active_pool[-((attempt - 1) % len(active_pool)) - 1] if kind == "ambiguous" else ch]
            if reason is None:
                passages = "\n\n".join(source["text"] for source in chosen)
                if kind == "ambiguous":
                    prompt = prompts.AMBIGUOUS.format(
                        passage=passages, done=[c["question"] for c in cases])
                elif kind == "two_document":
                    prompt = prompts.TWO_DOC.format(
                        p1=chosen[0]["text"], p2=chosen[1]["text"],
                        done=[c["question"] for c in cases])
                else:
                    uncov_sents = [s for s in _sentences(chosen[0])
                                   if norm(s) not in used_quotes and len(s.split()) >= 5]
                    target_text = " ".join(uncov_sents) if uncov_sents else passages
                    prompt = prompts.CASE.format(passages=target_text, what="this passage",
                                                 done=[c["question"] for c in cases])
                generated = llm.ask(prompt, Case, retries=1, num_predict=180)
                if not generated:
                    reason = "model returned no valid question and key facts"
                else:
                    quotes, fact_sources = _supporting_sentences(generated.key_facts, chosen, docs)
                    if quotes is None:
                        reason = "a key fact was not found in any supporting sentence"
                    else:
                        reason = _valid(generated, quotes)
                        if reason is None and kind == "two_document" and len(set(fact_sources)) < 2:
                            reason = "key facts do not draw from both documents"
                        if reason is None:
                            reason = add(kind, generated, quotes, fact_sources)
        if reason is None:
            print(f"case {len(cases)}/{target_total} accepted ({kind})", flush=True)
        else:
            print(f"attempt {attempt}/{max_attempts} rejected ({kind}): {reason}", flush=True)

    if not existing_cases:
        rng.shuffle(cases)
    for i, c in enumerate(cases):
        c["id"] = f"case{i + 1:02d}"
        c["holdout"] = i % 4 == 0          # never shown to the optimizer
    save()
    if len(cases) < 20:
        print(f"Only {len(cases)} valid cases generated; target was at least 20.", flush=True)
    return cases

def judge(case, reply, context):
    """Deterministic checks first; the model is only asked about wording of non-numeric facts."""
    def failed(why, evidence):
        return {"id": case["id"], "passed": False, "category": why,
                "answer": reply.answer, "refused": reply.refused,
                "sources": list(reply.sources), "evidence": evidence}
    def ok(evidence):
        return {"id": case["id"], "passed": True, "category": None,
                "answer": reply.answer, "refused": reply.refused,
                "sources": list(reply.sources), "evidence": evidence}
    if case["type"] == "out_of_scope":
        if reply.refused:
            return ok("Out-of-scope question was properly refused.")
        return failed("hallucination", "Answered an out-of-scope question instead of refusing.")
    found = all(norm(q) in norm(context) for q in case["quotes"]) or \
            all(norm(f) in norm(context) for f in case["key_facts"])
    if reply.refused:
        if found:
            return failed("wrong_refusal", "Refused even though supporting quotes/facts were in retrieved context.")
        return failed("retrieval_miss", "Refused and supporting quotes/facts were not in retrieved context.")
    for fact in case["key_facts"]:
        if norm(fact) in norm(reply.answer):
            continue
        fact_clean = re.sub(r"^\d+\.\s*", "", fact.strip())
        if numbers(fact_clean) and not (numbers(fact_clean) <= numbers(reply.answer)):
            why = "prompt_defect" if found else "retrieval_miss"
            detail = "context had support" if found else "supporting context was missing"
            return failed(why, f"Missing expected key fact '{fact}' ({detail}).")
        if numbers(fact_clean) and len(fact_clean.split()) <= 5:
            hit = True
        else:
            v = llm.ask(prompts.FACT.format(question=case["question"], fact=fact, answer=reply.answer), Yes, retries=2)
            hit = bool(v and v.yes)
        if not hit:
            why = "prompt_defect" if found else "retrieval_miss"
            detail = "context had support" if found else "supporting context was missing"
            return failed(why, f"Missing expected key fact '{fact}' ({detail}).")
    extra_nums = sorted(numbers(reply.answer) - numbers(context) - numbers(case["question"]))
    if extra_nums:
        return failed("hallucination", f"Ungrounded number(s) in answer: {extra_nums}.")
    missing_sources = [s for s in case["sources"] if not any(s.lower() in r.lower() for r in reply.sources)]
    if missing_sources:
        return failed("prompt_defect", f"Missing source citation(s) {missing_sources}; got {list(reply.sources)}.")
    return ok(f"Matched all {len(case['key_facts'])} key fact(s) and cited {list(reply.sources)}.")

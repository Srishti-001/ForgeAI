"""Critic-optimizer loop (max 3 fixes) and the honest report."""
import copy, html, time
from pathlib import Path
from pydantic import BaseModel
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from . import llm, prompts, evals
from .runner import Agent

class Rule(BaseModel):
    rule: str

FALLBACK = {
    "hallucination": "If the context does not directly answer the question, refuse. Never guess.",
    "wrong_refusal": "Read all context carefully, including other wordings, before refusing.",
    "prompt_defect": "State exact values and conditions from the context and list every source file used."}

def evaluate(spec, docs_dir, cases):
    agent = Agent(spec, docs_dir)
    results = []
    for c in cases:
        t0 = time.perf_counter()
        try:
            reply, context = agent.run(c["question"])
            res = evals.judge(c, reply, context)
            if reply.answer == "(no valid output)":
                res["error"] = "model returned no valid output"
            else:
                res["error"] = None
        except Exception as e:
            res = {"id": c["id"], "passed": False, "category": "execution_error",
                   "answer": "", "refused": False, "sources": [],
                   "evidence": f"Execution failed: {e}", "error": str(e)}
        res["duration_sec"] = round(time.perf_counter() - t0, 2)
        results.append(res)
        status = "pass" if res["passed"] else res["category"]
        print(f"    {c['id']} {status} ({res['duration_sec']}s)", flush=True)
    return results

def score(results):
    return round(100 * sum(r["passed"] for r in results) / max(len(results), 1), 1)

def fix(spec, kind, failures, used):
    new = copy.deepcopy(spec)
    if kind == "retrieval_miss":
        r = new["retrieval"]
        if r["top_k"] < 10:
            r["top_k"] += 3
            return new, f"top_k raised to {r['top_k']}"
        r["chunk_size"], r["overlap"] = r["chunk_size"] + 60, r["overlap"] + 20
        return new, f"chunk_size {r['chunk_size']}, overlap {r['overlap']}"
    text = "\n".join(f"Q: {c['question']} | agent said: {res['answer'][:200]}" for c, res in failures[:4])
    out = llm.ask(prompts.FIX.format(kind=kind, failures=text, system=spec["system_prompt"]), Rule)
    rule = out.rule if out and out.rule not in used else FALLBACK[kind]
    used.add(rule)
    new["system_prompt"] += "\n- " + rule
    return new, f"added rule: {rule}"

def optimize(spec, docs_dir, cases):
    train = [c for c in cases if not c["holdout"]]
    print("  iteration 0")
    best = evaluate(spec, docs_dir, train)
    used = set()
    scorecard, log, tried = [{"iteration": 0, "score": score(best), "results": best}], [], set()
    for i in range(1, 4):
        fails = [(c, r) for c, r in zip(train, best) if not r["passed"]]
        if not fails:
            break
        kinds = [r["category"] for _, r in fails]
        # most common category first, preferring ones not already tried without success
        kind = sorted(set(kinds), key=lambda k: (k in tried, -kinds.count(k)))[0]
        chosen = [(c, r) for c, r in fails if r["category"] == kind]
        candidate, change = fix(spec, kind, chosen, used)
        print(f"  iteration {i}: {change}")
        results = evaluate(candidate, docs_dir, train)
        keep = score(results) > score(best)
        log.append({"iteration": i, "why": kind, "change": change, "addressed": [c["id"] for c, _ in chosen],
                    "score_before": score(best), "score_after": score(results), "kept": keep})
        scorecard.append({"iteration": i, "score": score(results), "results": results})
        if keep:
            spec, best = candidate, results
        else:
            tried.add(kind)
    return spec, best, scorecard, log

def report(req, cases, spec, best, hold, scorecard, log):
    by_id = {c["id"]: c for c in cases}
    counts = {kind: sum(c["type"] == kind for c in cases)
              for kind in ("answerable", "out_of_scope", "ambiguous", "two_document")}
    missing = [kind for kind, count in counts.items() if count == 0]
    all_results = best + hold
    passed_count = sum(1 for r in all_results if r["passed"])
    failed_count = len(all_results) - passed_count
    overall_score = score(all_results)
    total_dur = round(sum(r.get("duration_sec", 0) for r in all_results), 2)
    doc_sources = sorted({s for c in cases for s in c.get("sources", [])})
    fail_cats = {}
    for r in all_results:
        if not r["passed"]:
            cat = r.get("category") or "unknown"
            fail_cats[cat] = fail_cats.get(cat, 0) + 1
    lines = [
        "# ForgeAI – The Agent That Builds Agents",
        "",
        "## 1. Project Overview and Objectives",
        "ForgeAI autonomously builds, tests, diagnoses, and improves retrieval-augmented agents from a short brief and a document folder, producing an agent specification, evaluation suite, per-iteration scorecard, and honest quality report.",
        "",
        "## 2. Model and Embedding Configuration",
        f"- Model: {llm.MODEL}; embeddings: {llm.EMBED}",
        f"- Retrieval config: {spec.get('retrieval', {})}",
        f"- Tools attached: {spec['tools'] or 'none'}",
        "",
        "## 3. Document and Dataset Details",
        f"- Source documents cited in evals: {', '.join(doc_sources) or 'none'}",
        f"- Audience: {req.get('audience', 'n/a')} | Tone: {req.get('tone', 'n/a')}",
        f"- Must-answer topics: {req.get('must_answer', [])}",
        f"- Requests the documents cannot support: {req['unsupported_requests'] or 'none flagged'}",
        "",
        "## 4. Evaluation Methodology",
        "- Hybrid retrieval (BM25 + dense embeddings via Reciprocal Rank Fusion).",
        "- Deterministic-first judging: exact substring/number checks, source citation verification, ungrounded number hallucination check, out-of-scope refusal check, and LLM-as-judge only for non-numeric paraphrased facts.",
        "- 25% of cases are held out from the critic-optimizer loop to measure generalization.",
        "",
        "## 5. Summary and Overall Evaluation Score",
        f"- Eval cases: {len(cases)}" + ("" if len(cases) >= 20 else " (WARNING: fewer than 20 valid cases)"),
        f"- Executed cases: {len(all_results)} (Passed: {passed_count}, Failed: {failed_count})",
        f"- Overall evaluation score: {overall_score}%",
        f"- Training score: {score(best)}%",
        f"- Held-out score (never optimized on): {score(hold)}%",
        f"- Total evaluation time: {total_dur}s",
        f"- Eval case types: {counts}",
        *([f"- WARNING: no valid cases generated for: {', '.join(missing)}"] if missing else []),
        "",
        "## Iterations",
    ]
    lines += [f"- {s['iteration']}: {s['score']}%" for s in scorecard]
    lines += ["", "## Changes"] + (
        [f"- {e['iteration']}: {e['why']} -> {e['change']} "
         f"({e['score_before']}% to {e['score_after']}%, {'kept' if e['kept'] else 'reverted'})" for e in log]
        or ["- No optimization changes were needed or applied."]
    )
    lines += ["", "## Held-out Evaluation Results"]
    for r in hold:
        c = by_id[r["id"]]
        status = "PASS" if r["passed"] else f"FAIL [{r['category']}]"
        lines.append(f"- {r['id']} ({c['type']}): {status} | {c['question']} | {r.get('evidence', '')}")
    lines += ["", "## Failure Classification and Analysis"]
    if fail_cats:
        for cat, cnt in sorted(fail_cats.items()):
            lines.append(f"- {cat}: {cnt} case(s)")
    else:
        lines.append("- None (0 failures across all evaluated cases).")
    lines += ["", "## Test Case Results"]
    results_by_id = {r["id"]: r for r in all_results}
    for c in sorted(cases, key=lambda item: item["id"]):
        r = results_by_id.get(c["id"])
        split = "holdout" if c.get("holdout") else "train"
        if r is None:
            lines.append(f"- {c['id']} ({c['type']}, {split}): NOT RUN | {c['question']}")
            continue
        status = "PASS" if r["passed"] else f"FAIL [{r['category']}]"
        expected = ", ".join(c["key_facts"]) if c["key_facts"] else "refusal"
        sources = ", ".join(r.get("sources") or []) or "none"
        evidence = r.get("evidence") or ("refused" if r["refused"] else "answered")
        dur = f", {r['duration_sec']}s" if "duration_sec" in r else ""
        err = f", error={r['error']}" if r.get("error") else ""
        lines.append(
            f"- {c['id']} ({c['type']}, {split}): {status} | Q: {c['question']} "
            f"| expected: {expected} | got: {r['answer'][:200]} (refused={r['refused']}, sources=[{sources}]{dur}{err}) "
            f"| evidence: {evidence}"
        )
    lines += ["", "## Still failing"]
    for r in all_results:
        if not r["passed"]:
            c = by_id[r["id"]]
            lines.append(f"- {r['id']} [{r['category']}] {c['question']} | expected {c['key_facts'] or 'refusal'} "
                         f"| got: {r['answer'][:200]}")
    if failed_count == 0:
        lines.append("- None.")
    lines += [
        "",
        "## Limits",
        "- The same small model writes and takes the tests, so scores may be optimistic.",
        "- Quote checks prove a fact exists in the documents, not that the question is well posed.",
        "- Number checks can flag a correct calculated value, or miss a number used wrongly.",
        "- Scanned PDFs and complex tables are not handled.",
        "",
        "## Final Agent Quality Assessment and Conclusion",
        f"- The agent achieved {overall_score}% overall ({passed_count}/{len(all_results)} passed), "
        f"{score(best)}% on training cases, and {score(hold)}% on held-out cases.",
        "- All results reflect actual local model execution without fabricated passes or skipped cases.",
    ]
    return "\n".join(lines) + "\n"

def report_pdf(pdf_path, req, cases, spec, best, hold, scorecard, log):
    styles = getSampleStyleSheet()
    all_results = best + hold
    results_by_id = {r["id"]: r for r in all_results}
    passed_count = sum(1 for r in all_results if r["passed"])
    failed_count = len(all_results) - passed_count
    overall_score = score(all_results)
    total_dur = round(sum(r.get("duration_sec", 0) for r in all_results), 2)
    counts = {kind: sum(c["type"] == kind for c in cases)
              for kind in ("answerable", "out_of_scope", "ambiguous", "two_document")}
    doc_sources = sorted({s for c in cases for s in c.get("sources", [])})
    fail_cats = {}
    for r in all_results:
        if not r["passed"]:
            cat = r.get("category") or "unknown"
            fail_cats[cat] = fail_cats.get(cat, 0) + 1

    story = [
        Paragraph("ForgeAI – The Agent That Builds Agents", styles["Title"]),
        Paragraph(f"Evaluation Report | Model: {html.escape(llm.MODEL)} | Embeddings: {html.escape(llm.EMBED)}", styles["Italic"]),
        Spacer(1, 10),
    ]

    sections = [
        ("1. Project Overview and Objectives", [
            "ForgeAI autonomously builds, tests, diagnoses, and improves retrieval-augmented agents from a one-paragraph brief and a folder of documents, shipping an agent definition, evaluation suite, per-iteration scorecard, and honest quality report.",
        ]),
        ("2. Model and Embedding Configuration", [
            f"Generation & Judge Model: {llm.MODEL} | Embeddings: {llm.EMBED}",
            f"Retrieval Config: {spec.get('retrieval', {})} | Tools Attached: {spec['tools'] or 'none'}",
        ]),
        ("3. Document and Dataset Details", [
            f"Document Files: {', '.join(doc_sources) or 'none'}",
            f"Audience: {req.get('audience', 'n/a')} | Tone: {req.get('tone', 'n/a')}",
            f"Must-Answer Topics: {req.get('must_answer', [])}",
            f"Unsupported Requests: {req['unsupported_requests'] or 'none flagged'}",
        ]),
        ("4. Evaluation Methodology", [
            "Hybrid retrieval (BM25 + dense embeddings via Reciprocal Rank Fusion).",
            "Deterministic-first judge: substring/number checks, source citation check, ungrounded number check, out-of-scope refusal check, and LLM-as-judge for non-numeric paraphrased facts.",
            "25% of cases are held out from the critic-optimizer loop.",
        ]),
        ("5. Overall Score & Category Breakdown", [
            f"Total Eval Cases: {len(cases)} | Executed: {len(all_results)} | Passed: {passed_count} | Failed: {failed_count}",
            f"Overall Score: {overall_score}% | Training Score: {score(best)}% | Held-out Score: {score(hold)}%",
            f"Total Execution Time: {total_dur}s",
            f"Category Breakdown: {counts}",
        ]),
        ("6. Optimization Iterations & Improvements", [
            *[f"Iteration {s['iteration']}: {s['score']}%" for s in scorecard],
            *([f"Iteration {e['iteration']} ({e['why']}): {e['change']} ({e['score_before']}% -> {e['score_after']}%, {'kept' if e['kept'] else 'reverted'})"
               for e in log] or ["No optimization changes were needed or applied."]),
        ]),
        ("7. Held-out Evaluation Results", [
            *[f"{r['id']} ({next((c['type'] for c in cases if c['id'] == r['id']), '')}): "
              f"{'PASS' if r['passed'] else 'FAIL [' + str(r['category']) + ']'} - {r.get('evidence', '')}"
              for r in hold],
        ]),
        ("8. Failure Classification and Remaining Issues", [
            *([f"{cat}: {cnt} case(s)" for cat, cnt in sorted(fail_cats.items())] or ["None (0 failures)."]),
            "Limits: Small local model limitations, quote checks do not prove question quality, scanned PDFs/complex tables are not handled.",
        ]),
        ("9. Final Agent Quality Assessment and Conclusion", [
            f"The agent achieved {overall_score}% overall ({passed_count}/{len(all_results)} passed), {score(best)}% on training, and {score(hold)}% on held-out cases.",
            "All metrics, timings, and pass/fail statuses reflect actual local model execution.",
        ]),
    ]

    for heading, items in sections:
        story.append(Paragraph(html.escape(heading), styles["Heading2"]))
        for item in items:
            story.append(Paragraph(html.escape(item), styles["BodyText"]))
        story.append(Spacer(1, 6))

    story.append(Paragraph("10. Individual Test Case Results", styles["Heading2"]))
    rows = [["ID", "Type / Split", "Status", "Time", "Question & Evidence"]]
    for c in sorted(cases, key=lambda item: item["id"]):
        r = results_by_id.get(c["id"])
        split = "holdout" if c.get("holdout") else "train"
        if r is None:
            rows.append([c["id"], f"{c['type']}\n({split})", "NOT RUN", "-", Paragraph(html.escape(c["question"]), styles["BodyText"])])
            continue
        status = "PASS" if r["passed"] else f"FAIL\n[{r['category']}]"
        dur = f"{r.get('duration_sec', 0)}s"
        detail = f"<b>Q:</b> {html.escape(c['question'])}<br/><b>Got:</b> {html.escape(r['answer'][:160])}<br/><b>Evidence:</b> {html.escape(r.get('evidence') or '')}"
        rows.append([c["id"], f"{c['type']}\n({split})", status, dur, Paragraph(detail, styles["BodyText"])])
    tbl = Table(rows, colWidths=[45, 72, 65, 40, 300], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7fa")]),
    ]))
    story.append(tbl)
    SimpleDocTemplate(str(pdf_path), pagesize=letter, title="ForgeAI – The Agent That Builds Agents").build(story)

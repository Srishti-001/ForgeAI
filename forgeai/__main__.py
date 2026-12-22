import argparse, json, shutil
from pathlib import Path
import yaml
from . import docs, factory, evals, optimize
from .runner import Agent

def dump(path, data):
    text = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100) \
        if path.suffix == ".yaml" else json.dumps(data, indent=2)
    path.write_text(text, encoding="utf-8")

def build(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    brief = Path(a.brief).read_text(encoding="utf-8")
    docs_out = out / "docs"
    shutil.copytree(a.docs, docs_out, dirs_exist_ok=True)   # the agent ships with its documents
    data = docs.load(docs_out)
    index = docs.Index(data)
    print("1. intake");            req = factory.intake(brief, data, a.auto)
    print("2. groundability");     req = factory.guard(req, index)
    dump(out / "requirements.yaml", req)
    for t in req["unsupported_requests"]:
        print(f"   NOT IN DOCUMENTS: {t}")
    print("3. agent");             spec = factory.generate(brief, req, data)
    print("4. eval set");          cases = evals.generate(index, req, data, brief, out / "evals.json")
    print(f"   {len(cases)} cases")
    print("5-6. test and improve"); spec, best, scorecard, log = optimize.optimize(spec, docs_out, cases)
    print("  held-out cases");     hold = optimize.evaluate(spec, docs_out, [c for c in cases if c["holdout"]])
    dump(out / "agent.yaml", spec)
    dump(out / "scorecard.json", {"iterations": scorecard, "holdout": hold})
    dump(out / "iteration_log.json", log)
    (out / "report.md").write_text(optimize.report(req, cases, spec, best, hold, scorecard, log), encoding="utf-8")
    optimize.report_pdf(out / "report.pdf", req, cases, spec, best, hold, scorecard, log)
    print(f"Done. Read {out / 'report.md'}")

def run_eval(a):
    out = Path(a.run)
    docs_out = out / "docs"
    data = docs.load(docs_out)
    req = yaml.safe_load((out / "requirements.yaml").read_text(encoding="utf-8"))
    cases = json.loads((out / "evals.json").read_text(encoding="utf-8"))
    brief = Path(a.brief).read_text(encoding="utf-8") if a.brief else req.get("scope", "")
    if a.expand or len(cases) < 20:
        index = docs.Index(data)
        cases = evals.generate(index, req, data, brief, out / "evals.json", existing_cases=cases)
    agent_path = out / "agent.yaml"
    if agent_path.exists() and not a.fresh_agent:
        spec = yaml.safe_load(agent_path.read_text(encoding="utf-8"))
    else:
        spec = factory.generate(brief, req, data)
    print(f"Evaluating {len(cases)} cases in {out}", flush=True)
    spec, best, scorecard, log = optimize.optimize(spec, docs_out, cases)
    print("  held-out cases", flush=True)
    hold = optimize.evaluate(spec, docs_out, [c for c in cases if c["holdout"]])
    dump(agent_path, spec)
    dump(out / "scorecard.json", {"iterations": scorecard, "holdout": hold})
    dump(out / "iteration_log.json", log)
    (out / "report.md").write_text(optimize.report(req, cases, spec, best, hold, scorecard, log), encoding="utf-8")
    optimize.report_pdf(out / "report.pdf", req, cases, spec, best, hold, scorecard, log)
    print(f"Done. Read {out / 'report.md'} and {out / 'report.pdf'}", flush=True)

def chat(a):
    path = Path(a.agent)
    agent = Agent(yaml.safe_load(path.read_text(encoding="utf-8")), path.parent / "docs")
    print("Ask a question (or 'exit').")
    while (q := input("> ").strip()) not in ("exit", "quit"):
        if q:
            r, _ = agent.run(q)
            print(r.answer, f"\n[sources: {', '.join(r.sources) or 'none'}]")

p = argparse.ArgumentParser(prog="forgeai")
sub = p.add_subparsers(required=True)
b = sub.add_parser("build"); b.set_defaults(func=build)
for flag in ("--brief", "--docs", "--out"):
    b.add_argument(flag, required=True)
b.add_argument("--auto", action="store_true", help="ask no questions")
c = sub.add_parser("chat"); c.set_defaults(func=chat); c.add_argument("--agent", required=True)
e = sub.add_parser("eval"); e.set_defaults(func=run_eval)
e.add_argument("--run", required=True); e.add_argument("--brief", default="")
e.add_argument("--expand", action="store_true", help="expand evals.json to at least 20 cases")
e.add_argument("--fresh-agent", action="store_true", help="regenerate agent.yaml before evaluating")
args = p.parse_args()
args.func(args)

"""Runs the whole pipeline with a FAKE model. Checks the code wiring only, not quality."""
import json, re, sys, runpy, tempfile
from pathlib import Path
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from forgeai import llm

def fake_ask(prompt, schema, system="", retries=3, num_predict=700):
    n = schema.__name__
    data = {"Requirements": dict(scope="costs", audience="staff", tone="short", must_answer=["leave"], must_refuse=[]),
            "Support": dict(supported=True, quote=""), "Prompt": dict(system_prompt="Help."),
            "Needed": dict(tools=["calculator", "weather"]), "Yes": dict(yes=False),
            "ToolCall": dict(tool="none"), "Answer": dict(answer="x", sources=[], refused=True),
            "Rule": dict(rule="Be careful."), "Questions": dict(questions=[])}.get(n, {})
    if n == "Support":
        first = re.search(r"(?:Passages?:\n)(.{20,80})", prompt)
        text = first.group(1) if first else "leave"
        data["quote"] = text
    elif n == "Case":
        if "Passage 1:" in prompt and "Passage 2:" in prompt:
            p1 = re.search(r"Passage 1:\n(.*?)\n\nPassage 2:", prompt, re.S)
            p2 = re.search(r"Passage 2:\n(.*?)\n\nWrite one short", prompt, re.S)
            passages = [m.group(1).strip() for m in (p1, p2) if m]
        else:
            match = re.search(r"(?:Passages?|Passage):\n(.*?)(?:\n\nWrite one short|\Z)", prompt, re.S)
            passages = [p.strip() for p in match.group(1).split("\n\n") if p.strip()] if match else ["leave policy"]
        facts = []
        for passage in passages[:2]:
            words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", passage)
            if words:
                facts.append(" ".join(words[:2]))
        data = {"question": f"What should I know about item {abs(hash(prompt))}?",
                "key_facts": facts[:2] or ["leave policy"]}
    elif n == "Question":
        data = {"question": f"How does unrelated topic {abs(hash(prompt))} work?"}
    return schema(**data)

llm.ask = fake_ask
llm.embed = lambda texts: [[len(t) % 7 + 1, len(t) % 5 + 1, 1] for t in texts]
for demo in ("hr_demo", "spares_demo"):
    with tempfile.TemporaryDirectory() as out:
        sys.argv = ["forgeai", "build", "--brief", str(root / demo / "brief.txt"),
                    "--docs", str(root / demo / "docs"), "--out", out, "--auto"]
        runpy.run_module("forgeai", run_name="__main__")
        assert (Path(out) / "report.md").exists()
        evals = json.loads((Path(out) / "evals.json").read_text(encoding="utf-8"))
        assert all(all(any(fact.lower() in quote.lower() for quote in case["quotes"])
                       for fact in case["key_facts"]) for case in evals)
print("SMOKE TEST PASSED")

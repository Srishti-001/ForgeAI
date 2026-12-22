"""Generic agent runner: loads any agent.yaml produced by the factory."""
from typing import List
from pydantic import BaseModel
from . import llm, prompts, tools
from .docs import Index, load

class Answer(BaseModel):
    answer: str
    sources: List[str]
    refused: bool

class ToolCall(BaseModel):
    tool: str
    column: str = ""
    op: str = "contains"
    value: str = ""
    expression: str = ""
    place: str = ""

class Agent:
    def __init__(self, spec, docs_dir):
        self.spec, self.docs_dir = spec, docs_dir
        r = spec["retrieval"]
        self.index = Index(load(docs_dir), r["chunk_size"], r["overlap"])

    def run(self, question):
        results = []
        if self.spec["tools"]:
            menu = "\n".join(f"- {t}: {tools.REGISTRY[t][1]}" for t in self.spec["tools"])
            for _ in range(3):
                call = llm.ask(prompts.PLAN.format(question=question, tools=menu,
                               columns=tools.csv_columns(self.docs_dir), results=results), ToolCall)
                if not call or call.tool not in self.spec["tools"]:
                    break
                try:
                    out = tools.REGISTRY[call.tool][0](self.docs_dir, **call.model_dump(exclude={"tool"}))
                except Exception as e:   # a failing tool must not stop the run
                    out = f"tool error: {e}"
                entry = f"{call.tool}({call.value or call.expression or call.place}) -> {out}"
                if entry in results:
                    break
                results.append(entry)
        hits = self.index.search(question, self.spec["retrieval"]["top_k"])
        context = "\n\n".join(f"[{h['source']}] {h['text']}" for h in hits)
        reply = llm.ask(prompts.ANSWER.format(context=context, results="\n".join(results) or "none",
                        question=question), Answer, system=self.spec["system_prompt"])
        reply = reply or Answer(answer="(no valid output)", sources=[], refused=False)
        return reply, context + "\n" + "\n".join(results)

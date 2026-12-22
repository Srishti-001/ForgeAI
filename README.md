# ForgeAI – The Agent That Builds Agents

ForgeAI turns a short natural-language brief and a folder of reference documents into a document-grounded assistant. It interviews the requester (unless run in automatic mode), checks which requested topics the documents support, writes an agent configuration, generates evidence-backed evaluations, tests and attempts to improve the agent, and produces Markdown and PDF reports.

## Objectives and capabilities

- Build reusable document-question-answering agents from briefs and local reference files.
- Ground answers in retrieved passages, cite source file names, and refuse unsupported requests.
- Read PDF, TXT, Markdown, and CSV documents. CSV rows are preserved as individual retrieval chunks.
- Combine BM25 keyword search with Ollama dense embeddings using Reciprocal Rank Fusion (RRF).
- Attach only relevant registered tools: CSV lookup, arithmetic, current date, or weather.
- Generate answerable, ambiguous, cross-document, and out-of-scope evaluation cases, validating that supported facts appear in source text.
- Evaluate answers with deterministic fact/number/citation/refusal checks and use an LLM judge for non-numeric paraphrases.
- Try up to three targeted optimizer iterations, retaining a change only when the training score improves.
- Save the agent, generated cases, scorecard, iteration log, and Markdown/PDF evaluation reports.

Generated agents are YAML configurations run by the shared ForgeAI runtime; the factory does not generate executable Python agent code.

## How it works

1. **Load and index documents:** extract readable text, split documents into overlapping chunks (default 120 words, 30-word overlap), and compute BM25 and dense-embedding rankings.
2. **Intake and groundability:** collect requirements from the brief and optional answers. Verify requested topics against retrieved source passages and mark unsupported topics for refusal.
3. **Generate the agent:** create a system prompt, retrieval settings, and a minimal set of applicable tools.
4. **Create evaluations:** generate questions and key facts, select their supporting sentences from the actual documents, reject unsupported or duplicate cases, and mark 25% of cases as held out.
5. **Run, judge, and optimize:** retrieve context, optionally call configured tools, generate an answer, check it, then try at most three targeted changes against training cases. Held-out cases are evaluated separately.
6. **Write artifacts:** save the final `agent.yaml`, evaluation inputs and results, scorecards, iteration log, and `report.md` / `report.pdf`.

## Models and retrieval

| Component | Configuration |
| --- | --- |
| HR evaluation LLM | `qwen2.5:3b` |
| Embeddings | `nomic-embed-text` |
| Retrieval | BM25 + dense embeddings + Reciprocal Rank Fusion |
| Default retrieval parameters | 120-word chunks, 30-word overlap, top 4 results |

The saved HR report records `qwen2.5:3b`. The code's fallback generation model is `qwen2.5:7b`; set `FORGE_MODEL=qwen2.5:3b` to use the model recorded in that evaluation. The embedding model defaults to `nomic-embed-text`.

ForgeAI calls the local Ollama HTTP API at `http://localhost:11434` by default. Configuration can be set with `FORGE_MODEL`, `FORGE_EMBED`, `OLLAMA_HOST_URL`, and `OLLAMA_TIMEOUT`. The optional weather tool uses the Open-Meteo web API when it is selected.

## Project layout

```text
forgeai/
├── forgeai/                  # Python package and CLI (`python -m forgeai`)
│   ├── __main__.py           # build, eval, and chat commands
│   ├── __init__.py
│   ├── docs.py               # document loading, chunking, hybrid retrieval
│   ├── evals.py              # evaluation generation and answer judging
│   ├── factory.py            # intake, groundability guard, agent generation
│   ├── llm.py                # Ollama chat and embedding requests
│   ├── optimize.py           # evaluation loop and Markdown/PDF reports
│   ├── prompts.py            # generation, answering, judging, and fix prompts
│   ├── runner.py             # generic generated-agent runtime
│   └── tools.py              # calculator, CSV, date, and weather tools
├── hr_demo/                  # fictional BlueWave HR brief and source PDFs
├── spares_demo/              # procurement brief, CSV catalogue, and PDFs
├── runs/
│   ├── hr/                   # final HR run artifacts and copied source PDFs
│   └── hr_v1/                # earlier HR run artifacts
├── tests/
│   ├── smoke_test.py         # end-to-end pipeline wiring with a fake model
│   └── test_evals.py         # focused evaluation and report tests
├── requirements.txt
├── run_demos.bat
└── make_demo_data.py
```

The CLI entry point is `forgeai/__main__.py`; this project does not have a separate `main.py`.

## Prerequisites

- Python 3.10 or later is recommended.
- [Ollama](https://ollama.com/) installed and running locally.
- Sufficient memory and disk space for the selected Ollama models.

## Installation

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Install the required models and make sure Ollama is running:

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama serve
```

If Ollama is already running as a desktop service, leave it running rather than starting a second `ollama serve` process. To reproduce the model configuration recorded in the HR report in PowerShell:

```powershell
$env:FORGE_MODEL = "qwen2.5:3b"
$env:FORGE_EMBED = "nomic-embed-text"
```

## Run the application

Build an HR assistant in automatic mode:

```powershell
python -m forgeai build --brief hr_demo/brief.txt --docs hr_demo/docs --out runs/hr_new --auto
```

Omit `--auto` to allow the intake stage to ask clarifying questions. Use a new output directory when you want to preserve the existing evaluation artifacts.

Chat with a generated agent:

```powershell
python -m forgeai chat --agent runs/hr_new/agent.yaml
```

Run the evaluation and optimizer again using an existing run:

```powershell
python -m forgeai eval --run runs/hr_new --brief hr_demo/brief.txt
```

This command re-evaluates the cases with the configured models and updates that run's agent and report artifacts. The batch demo script builds both demo agents:

```powershell
.\run_demos.bat
```

## Tests

The unit and smoke tests use mocked model responses; they check application logic and pipeline wiring, not live model quality. No Ollama server is needed for these tests.

```powershell
python -m unittest discover -s tests -p "test_*.py"
python tests/smoke_test.py
```

## HR demo dataset and evaluation

The HR example uses fictional BlueWave Shipping documents: a leave policy, business travel policy, and code of conduct, plus a short brief for shore-staff HR questions. The PDF documents are included under `hr_demo/docs/` and copied into the generated run at `runs/hr/docs/`. The saved suite has 22 cases: 13 answerable, 3 out-of-scope, 3 ambiguous, and 3 requiring information from two documents. Six cases are held out from optimizer changes.

The final saved results in [`runs/hr/report.md`](runs/hr/report.md), [`runs/hr/scorecard.json`](runs/hr/scorecard.json), and [`runs/hr/report.pdf`](runs/hr/report.pdf) are:

| Measure | Result |
| --- | ---: |
| Total cases | 22 |
| Passed | 20 |
| Failed | 2 |
| Overall score | 90.9% |
| Training score | 93.8% |
| Held-out score | 83.3% |

The two remaining failures are recorded in the report:

1. **Case 04 — out-of-scope refusal / hallucination:** asked for specific workplace-harassment procedures, which are not covered by the documents. The agent answered with the general misconduct reporting route instead of refusing the unsupported procedural question.
2. **Case 01 — incomplete answer / prompt defect (held out):** the answer gave the annual leave entitlement of 24 days but omitted the accompanying accrual condition, 2 days per month.

These are actual recorded evaluation outcomes, not claims that the system is error-free. Scores are specific to the saved run and may vary if the models or generated evaluations change.

The `runs/hr/` artifacts include:

- `evals.json` — the 22 evaluation cases, evidence, sources, and split.
- `requirements.yaml` and `agent.yaml` — captured requirements and final agent configuration.
- `iteration_log.json` and `scorecard.json` — optimizer changes and train/held-out results.
- `report.md` and `report.pdf` — full evaluation details.
- `docs/` — copies of the source PDFs used by the generated agent.

## Limitations and future improvements

- The same small local model generates and answers evaluations, which can make measured scores optimistic; non-numeric paraphrase checks also rely on an LLM judge.
- The optimizer performs at most three training-guided changes; improvements to training performance do not guarantee better held-out results.
- Scanned PDFs are not OCR-processed, and complex tables may not be parsed reliably. Extracted PDF text also does not retain precise page-level provenance.
- Numeric checks can misclassify valid calculations or fail to catch an incorrectly used number.
- The current evaluation suite is small and based on the supplied fictional demo policies.

Potential next steps include expanding independently authored and human-reviewed evaluation sets, improving completeness and out-of-scope refusal behavior, adding OCR/table extraction and page-level citations, and testing changes across additional models and held-out datasets.

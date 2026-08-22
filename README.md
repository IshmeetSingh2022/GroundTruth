# GroundTruth 🔍

**A multi-agent research system that grounds every claim in ranked, cited evidence — and scores its own confidence.**

Ask any research question. GroundTruth plans its own sub-questions, autonomously searches and reads the web, extracts facts with source attribution, writes a cited report, audits its own draft, and revises until confident — all visible through a live activity trace.

```
python run.py "Why was the movie Satluj banned?"
```

```
• Planner created 5 sub-questions: What were the official reasons...
• Researching: What were the official reasons for the ban?
•   Tool: web_search({'query': 'Satluj movie ban official reasons'}) -> ...
•   Tool: fetch_page({'url': 'https://www.thehindu.com/...'}) -> ...
•   Saved 4 notes
• Writer: First draft written (3228 chars, from 22 notes)
• Critic: confidence 70% — 3 issue(s) found
• Writer: Revised draft written...
• Finalized: confidence 84% after 2 critic pass(es), 22 notes used.

======================================================================
CONFIDENCE: 84% — 22 sources, 8 high-weight, no contradictions
======================================================================
# Report on the Ban of the Movie Satluj ...
## Sources
[1] (news, quality 4) https://www.ndtv.com/...
```

---

## Why this is different from asking ChatGPT

A plain LLM answers from training memory — confidently, without receipts. GroundTruth:

- **Researches live** — every fact comes from a page the agent actually fetched and read, never from model memory. Search snippets are used for navigation only, never as evidence.
- **Cites everything** — every claim carries an inline `[n]` citation mapped to a real URL, validated against the set of successfully-fetched pages (no hallucinated attribution).
- **Ranks its evidence** — every source gets a 1–5 quality weight (official docs > major news > tutorials > blogs > forums). Conflicting notes are resolved in favor of higher-weight evidence, with the disagreement noted.
- **Audits itself** — a separate critic agent checks every claim against the notes, scores confidence with a stated reason, and routes the system: finalize, revise the writing, or go back and research more.
- **Knows what it doesn't know** — thin evidence produces an honest "sources were limited on this aspect," not confident padding.

## Architecture

Orchestrator-worker + evaluator-optimizer patterns, built on LangGraph:

```mermaid
graph TD
    __start__ --> planner
    planner --> researcher
    researcher --> writer
    writer --> critic
    critic -.-> finalize
    critic -.-> researcher
    critic -.-> writer
    finalize --> __end__
```

| Node | Role | Key design |
|---|---|---|
| **Planner** | Decomposes the question into 3–5 independently-researchable sub-questions | Pydantic structured output with a write-only `reasoning` field (schema-level chain-of-thought) |
| **Researcher** | One worker per sub-question runs an autonomous tool loop: search → select promising URLs → fetch → refine → stop | LLM decides every move; code only executes. Two-phase design: free exploration, then temperature-0 structured fact extraction |
| **Writer** | Synthesizes merged notes into a cited report | Notes-only rule (no training-memory facts); weight-based conflict resolution; doubles as reviser when critique is present |
| **Critic** | Audits draft against notes: grounding, coverage, evidence quality, contradictions | Adversarial prompt ("you did NOT write this"), temperature 0, structured verdict: issues + root-cause flag + confidence + reason |
| **Routing** | Plain-Python conditional edge reads the critic's diagnosis | confidence ≥ 80% → finalize · evidence gap → researcher · writing gap → writer · hard cap of 2 revisions (no infinite loops) |

## Engineering highlights (battle-tested, not theoretical)

Each of these exists because a real run failed without it:

- **Failure-free tool budgeting** — failed fetches (403s, login walls) don't consume the researcher's call budget, so transient errors can't starve research. Paired with a consecutive-failure circuit breaker (3 strikes → graceful early exit) so systematic blockage can't cause runaway cost.
- **Citation-attribution guard** — extracted facts are only accepted if their claimed source URL was actually fetched successfully. Caught a real bug where the extractor attributed facts to a LinkedIn login wall.
- **Errors as observations** — tools never raise; they return readable error strings ("403 Forbidden — try a different URL") that flow back into the agent's transcript, producing autonomous recovery with zero retry code.
- **LLM-based source classifier with persistent cache** — replaced a hardcoded domain whitelist (which scored NDTV the same as an anonymous blog) with a batched LLM classifier: unique domains rated once per lifetime against a 1–5 rubric, cached to `domain_cache.json`. Generalizes to any domain at near-zero marginal cost.
- **Junk-content detection** — login walls and JS-required pages (Instagram, paywalled news) are detected case-insensitively and converted to error observations instead of contaminating the transcript.
- **Layered observability** — a curated, user-facing activity log streams live per node (the `•` trace), while full LLM-level traces go to LangSmith for debugging and cost analysis.

## Setup

```bash
git clone <this-repo>
cd research-agent
python -m venv venv && venv\Scripts\activate   # Windows (use source venv/bin/activate on Mac/Linux)
pip install -r requirements.txt
```

Create `.env` in the project root:

```
OPENAI_API_KEY=sk-...
AGENT_MODEL=gpt-4o-mini
TAVILY_API_KEY=tvly-...        # free tier: tavily.com

# Optional — full tracing:
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_PROJECT=groundtruth
```

## Usage

```bash
python run.py "Your research question here"
python run.py                    # interactive — prompts for a question
python -m agent.graph            # print graph structure (ASCII + Mermaid + PNG)
```

Individual nodes are independently testable:

```bash
python -m agent.planner          # test question decomposition alone
python -m agent.researcher       # test one research worker alone
python -m agent.critic           # test the full researcher→writer→critic relay
```

## Project structure

```
agent/
├── state.py        # Shared graph state (TypedDict) + append-only reducers
├── llm.py          # Central model config (env-switchable)
├── planner.py      # Sub-question decomposition (structured output)
├── tools.py        # web_search (Tavily) + fetch_page (httpx/BeautifulSoup)
├── researcher.py   # Autonomous tool loop + fact extraction + guards
├── classifier.py   # LLM source-quality rating, batched + cached
├── writer.py       # Cited report synthesis + revision mode
├── critic.py       # Draft audit + confidence + routing function
└── graph.py        # LangGraph wiring (nodes, edges, conditional routing)
run.py              # Streaming CLI entry point
```

## Known limitations & roadmap

Honest findings from real runs, in priority order:

- **Critic root-cause boundary** — the evidence-gap vs writing-gap diagnosis occasionally misroutes (observed both directions); needs boundary examples in the schema description and eval coverage.
- **Cross-worker failure sharing** — each researcher has an isolated transcript, so a domain that 403'd for one worker gets retried by others. Fix: shared blocked-domains set.
- **Parallel research** — workers currently run sequentially; migrating to LangGraph's `Send` API for dynamic fan-out (the researcher is already a self-contained pure function by design, so this is a small change). Target: ~60% latency reduction, measured.
- **Evaluation harness** — test-question suite with repeated runs to measure note yield variance (observed 3–11 notes on identical questions), confidence calibration, and revision effectiveness (one run showed confidence *dropping* across revisions).
- **Planned** — FastAPI backend with SSE streaming, PostgreSQL persistence, React dashboard with live agent trace; content extraction via trafilatura; long-term memory via pgvector.

## Design decisions worth asking me about

- Why a manual tool loop instead of `ToolNode`/`tools_condition` (hint: Send-compatibility and a custom extraction phase)
- Why the researcher is a pure function, not a subgraph (hint: state-isolation for free via Python scoping; the trade-off is mid-loop checkpointing)
- Why classification happens at ingestion, not at consumption
- Why the writer may only use notes, never its own knowledge
- Why `reasoning` is a write-only field in the planner schema

---

*Built solo as a deep-dive into agentic architecture: every failure mode above was hit in a real run and fixed with a measured change.*



## Performance

| Mode | Avg Time | Runs |
|---|---|---|
| Sequential (Week 1) | ~320s | 2 runs (206s, 433s) |
| Parallel Send API (Week 2) | ~116s | 2 runs (117s, 115s) |

**64% latency reduction** via LangGraph `Send` API dynamic fan-out.
Same question, same machine, same model — only parallelism changed.

## Week 3 — Full Stack

**Backend (FastAPI + PostgreSQL):**
- SSE streaming — live agent trace in browser
- PostgreSQL persistence — reports, sources, run_events
- Async SQLAlchemy with eager loading (selectinload)
- CRUD operations with ACID transaction pattern

**Frontend (React + Tailwind):**
- ResearchPage — live SSE trace with animated indicator
- HistoryPage — all past reports
- ReportPage — full draft with markdown rendering, sources, confidence badge
- React Router — SPA navigation

**API Endpoints:**

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /research | Start research + SSE stream |
| GET | /reports | List all reports |
| GET | /reports/{id} | Report detail with sources + trace |
| GET | /evals | Aggregate stats |

## Performance

| Mode | Avg Confidence | Avg Duration | Avg Notes | Runs |
|---|---|---|---|---|
| Sequential (Week 1) | - | ~320s | - | 2 runs |
| Parallel Send API (Week 2) | - | ~116s | - | 2 runs |
| FastAPI + PostgreSQL (Week 3) | 70% | 97.5s | 58 | 2 runs |


## Week 4 Updates

**Authentication (JWT):**
- User registration + login
- JWT tokens (24hr expiry)
- Protected routes — every user sees only their own reports
- bcrypt password hashing

**Checkpointing (PostgresSaver):**
- LangGraph PostgresSaver — saves state after every node
- Auto-resume on server restart — picks up from last completed node
- thread_id per report — isolated checkpoints

**Eval Harness:**
- 2 fixed test questions
- Measures: confidence, duration, notes, revisions
- Results saved to evals/results.json
- Week 3 baseline: 70% avg confidence, 97.5s avg duration
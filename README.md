# EPC Project Intelligence Platform

An AI intelligence layer for hyperscale data centre EPC delivery — built for
the "AI Intelligence Platform for Data Centre EPC Project Delivery" brief.
It unifies specifications, procurement, schedule, supply chain, and
commissioning data into a single project model and layers five agents over
it: **Specification & Quality Compliance**, **Predictive Schedule Risk**,
**Supply Chain Visibility & Risk**, **Commissioning Quality Assurance**, and
**Project Knowledge / RFI Intelligence**.

The demo dataset is a realistic, internally-consistent snapshot of a
hyperscale data centre project as of **10 July 2026**: civil and structural
work is complete, MEP equipment installation is underway, and commissioning
hasn't started — so every module has live, non-trivial findings to show
(flagged spec deviations, a compounding generator delay, a failed IST, an
answered RFI with a similar-precedent match) rather than an empty database.

---

## Why it's built this way

**Every agent works with zero external API calls.** Compliance scoring, CPM
critical-path analysis, shipment risk scoring, and TF-IDF document retrieval
are all deterministic Python — none of that logic depends on an LLM. A Groq
(Llama 3.3 70B) call is used only as an *explanation layer* on top of
already-computed structured findings (e.g. turning a flagged deviation into
a two-sentence plain-English risk note, or synthesizing an RFI answer from
retrieved document excerpts). If `GROQ_API_KEY` isn't set, every one of
those calls falls back to a deterministic template built from the same
data, so the platform is fully functional and evaluable out of the box.
This was a deliberate choice given the brief's evaluation criteria
(compliance accuracy, lead time, coverage, hours saved) are about the
*engine*, not about prompt quality.

**Coordination effort is tracked in hours, not percentages**, per the
evaluation focus. Every automated agent action (a compliance check, an
auto-generated test record, an RFI retrieval) logs the manual-review time
it displaced against an industry rule-of-thumb baseline (documented inline
in each service file), rolled up on the dashboard as *Total Hours Saved*.

---

## Architecture

```
backend/                       FastAPI + SQLite (SQLAlchemy ORM)
  app/
    models.py                  9 tables: SpecClause, ProcurementItem, NonConformance,
                                ScheduleTask, Shipment, TestProcedure, ProjectDocument,
                                RFI, CoordinationLog
    services/
      compliance_engine.py     Agent A1 — spec matching (direct + TF-IDF fallback),
                                numeric/categorical validation, severity scoring
      schedule_engine.py       Agent A2 — CPM (networkx) + procurement/workforce/
                                weather risk join + composite scoring + mitigation gen
      supply_chain_engine.py   Agent A3 — buffer-to-need-date risk scoring, alerting,
                                procurement alternative modelling
      commissioning_engine.py  Agent A4 — guided IST sequencing, pass/fail scoring
                                against acceptance criteria, NC filing, coverage KPI
      rfi_engine.py             Agent A5 — TF-IDF RAG over project docs + past RFIs
      retrieval_service.py     Shared TF-IDF (scikit-learn) retrieval index
      llm_service.py           Groq wrapper with graceful rule-based fallback
    routers/                   One FastAPI router per agent + a dashboard router
    seed_data.py                Realistic project dataset (see below)

frontend/                      React 18 + Vite + Recharts + react-router
  src/
    pages/                     One page per agent + an executive dashboard
    components/                Sidebar, StatCard, Badge, TitleBlock
    api.js                     Typed fetch client for every backend route
```

### Why these technology choices
- **SQLite** — zero-ops, fits Render/Railway free tier, matches the
  project's document-count scale (thousands, not millions of rows).
- **TF-IDF (scikit-learn) instead of a vector DB** — the retrieval corpus
  is small enough to rebuild an in-memory index per request; this keeps the
  deployment footprint tiny. The interface (`retrieval_service.build_index`)
  is a drop-in seam for swapping in hosted embeddings + a vector store at
  production scale without touching the calling agents.
- **networkx for CPM** — a battle-tested topological-sort + forward/backward
  pass implementation rather than a hand-rolled scheduler.
- **Groq / Llama 3.3 70B** — fast, generous free tier, matches the "explain,
  don't decide" role the LLM plays here.

---

## Running it

### Backend
```bash
cd backend
python3 -m venv venv && source venv/bin/activate     # optional but recommended
pip install -r requirements.txt
cp .env.example .env        # optionally add GROQ_API_KEY to enable AI narration
python -m app.seed_data     # populates epc_platform.db with the demo project
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

### Frontend
```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173, proxies /api to :8000
```

To point the built frontend at a deployed backend instead of the dev proxy,
set `BASE` in `frontend/src/api.js` to your backend's URL before `npm run build`.

---

## Mapping to the evaluation focus

| Evaluation criterion | Where it's measured |
|---|---|
| Specification compliance detection accuracy | `GET /api/spec-compliance/summary` → `detection_rate_pct`, `average_compliance_score`. Each flagged item shows the exact clause, deviation %, and severity tier in the UI's "Explain" panel. |
| Schedule risk lead time vs. actual delays | `GET /api/schedule-risk/analysis` → `lead_time_weeks` per task (today → planned start), computed alongside CPM float, so at-risk tasks are visible weeks before their start date, not just on the day. |
| Supply chain visibility depth & alerting timeliness | `GET /api/supply-chain/shipments` → full milestone history + `buffer_days` (days between required-on-site date and current ETA), with `critical`/`at_risk`/`watch` thresholds. |
| Commissioning test automation coverage | `GET /api/commissioning/coverage` → `coverage_pct`, pass/fail counts, per-system breakdown. |
| Reduction in manual coordination effort (hours) | `GET /api/dashboard/overview` → `coordination_effort.total_hours_saved` and per-module breakdown, logged per agent action rather than estimated after the fact. |

---

## Seeded demo scenarios worth trying

- **Spec Compliance** — open the item list and click "Explain" on the
  generator fuel-tank runtime item (48 vs. 72 hrs required) or the CRAH
  redundancy item (submitted `N`, spec requires `N+1`/`2N`).
- **Schedule Risk** — the CRAH installation task (`MC-320`) is flagged
  critical: it's compounding a workforce shortfall with a late equipment
  shipment on a task feeding the commissioning critical path — click
  "Mitigate" to see the generated options.
- **Supply Chain** — the standby generator shipment (`GEN-01`) has slipped
  15 days past its required-on-site date; open "Details" to see the
  alternatives model (air freight vs. alternate vendor vs. resequencing).
- **Commissioning** — the UPS rectifier/inverter efficiency test has already
  failed (91.2% vs. ≥95% required); it's logged as a critical
  non-conformance visible on the dashboard.
- **RFI Intelligence** — ask "Does the generator fuel tank meet the 72-hour
  runtime requirement?" and note it surfaces the previously-answered
  `RFI-1001` as a similar precedent, plus the vendor submittal document.

## Notes on the demo data
All company names, project figures, and dates in the seed data are
illustrative, built to exercise every code path realistically — they are
not real project records.

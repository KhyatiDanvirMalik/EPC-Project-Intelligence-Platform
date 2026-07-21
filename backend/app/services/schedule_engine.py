"""
Predictive Schedule Risk Engine.

Multi-agent-style pipeline (implemented as composable scoring passes rather
than separate chat agents, since the risk factors are deterministic data
joins, not language tasks):

  1. Critical Path Method (CPM) pass over the task network (networkx) to get
     each task's float (slack).
  2. Procurement/shipment risk join: tasks whose linked equipment shipment
     is delayed eat into float or push the task past its planned start.
  3. Workforce availability join: trades that are short-staffed for a task.
  4. Weather exposure heuristic: outdoor trades scheduled in the Indian
     monsoon window (Jun-Sep) get an elevated exposure flag.
  5. Composite risk score + mitigation option generation.

This produces a *lead time* in weeks (today -> planned start) for every
at-risk task, directly matching the brief's "identify critical path risks
weeks in advance, generate mitigation options, not just alerts" ask.
"""
from datetime import datetime
import networkx as nx
from sqlalchemy.orm import Session
from .. import models
from . import llm_service

MONSOON_MONTHS = {6, 7, 8, 9}
WEATHER_SENSITIVE_TRADES = {"Civil", "Structural", "Roofing & Envelope", "Site Works", "Earthworks"}

TODAY = datetime(2026, 7, 10)  # project "as-of" date used for lead-time calculations


def _build_graph(tasks):
    g = nx.DiGraph()
    by_wbs = {t.wbs_code: t for t in tasks}
    for t in tasks:
        g.add_node(t.wbs_code, duration=t.duration_days)
    for t in tasks:
        if t.predecessors:
            for pred in t.predecessors.split(","):
                pred = pred.strip()
                if pred and pred in by_wbs:
                    g.add_edge(pred, t.wbs_code)
    return g, by_wbs


def _cpm(g: nx.DiGraph, by_wbs: dict):
    """Returns {wbs_code: {"ES":.., "EF":.., "LS":.., "LF":.., "float":..}}"""
    order = list(nx.topological_sort(g))
    es, ef = {}, {}
    for node in order:
        dur = by_wbs[node].duration_days
        preds = list(g.predecessors(node))
        es[node] = max((ef[p] for p in preds), default=0)
        ef[node] = es[node] + dur

    project_duration = max(ef.values()) if ef else 0
    ls, lf = {}, {}
    for node in reversed(order):
        dur = by_wbs[node].duration_days
        succs = list(g.successors(node))
        lf[node] = min((ls[s] for s in succs), default=project_duration)
        ls[node] = lf[node] - dur

    return {
        node: {
            "ES": es[node], "EF": ef[node], "LS": ls[node], "LF": lf[node],
            "float": ls[node] - es[node],
        }
        for node in order
    }


def _weather_exposure(task: models.ScheduleTask) -> bool:
    if task.trade not in WEATHER_SENSITIVE_TRADES:
        return False
    return task.planned_start.month in MONSOON_MONTHS


def _shipment_for_task(db: Session, task: models.ScheduleTask):
    if not task.linked_po_number:
        return None
    return db.query(models.Shipment).filter(models.Shipment.po_number == task.linked_po_number).first()


def _mitigations(task, shipment, workforce_gap, weather_exposed, is_critical) -> list:
    options = []
    if shipment and shipment.risk_level in ("at_risk", "critical"):
        options.append(
            f"Expedite {shipment.equipment_name} via air freight for the final leg, or activate the "
            f"qualified alternate vendor to protect the {task.name} start date."
        )
        options.append(f"Resequence downstream non-critical tasks to absorb up to the available float before escalating.")
    if workforce_gap > 0:
        options.append(
            f"Mobilise {workforce_gap} additional {task.trade} crew (agency labour or shift extension) "
            f"at least 2 weeks before the planned start to close the staffing gap."
        )
    if weather_exposed:
        options.append(
            "Pre-stage weather protection (temporary enclosures/covers) and build a 3-5 day monsoon "
            "contingency buffer into this activity's finish date."
        )
    if is_critical and not options:
        options.append("No active risk driver detected, but this task has zero float - protect it from any resequencing.")
    if not options:
        options.append("Continue standard monitoring; no corrective action required at this time.")
    return options


def analyze_schedule(db: Session) -> list:
    tasks = db.query(models.ScheduleTask).filter(models.ScheduleTask.status != "complete").all()
    if not tasks:
        return []

    g, by_wbs = _build_graph(tasks)
    cpm = _cpm(g, by_wbs)

    results = []
    for task in tasks:
        cpm_row = cpm.get(task.wbs_code, {"float": 0})
        is_critical = cpm_row["float"] <= 0
        shipment = _shipment_for_task(db, task)
        weather_exposed = _weather_exposure(task)

        workforce_gap = max(0, task.workforce_required - task.workforce_available)

        # --- composite risk score (0-100) ---
        score = 0.0
        if is_critical:
            score += 35
        else:
            score += max(0, 20 - cpm_row["float"])  # tighter float -> more risk

        if shipment:
            if shipment.risk_level == "critical":
                score += 30
            elif shipment.risk_level == "at_risk":
                score += 20
            elif shipment.risk_level == "watch":
                score += 8

        if workforce_gap > 0:
            score += min(20, workforce_gap * 4)

        if weather_exposed:
            score += 10

        score = min(100, round(score, 1))
        if score >= 65:
            risk_level = "critical"
        elif score >= 40:
            risk_level = "high"
        elif score >= 20:
            risk_level = "medium"
        else:
            risk_level = "low"

        lead_time_days = max(0, (task.planned_start - TODAY).days)
        lead_time_weeks = round(lead_time_days / 7, 1)

        mitigation_options = _mitigations(task, shipment, workforce_gap, weather_exposed, is_critical)

        row = {
            "wbs_code": task.wbs_code,
            "name": task.name,
            "trade": task.trade,
            "planned_start": task.planned_start.date().isoformat(),
            "planned_end": task.planned_end.date().isoformat(),
            "float_days": cpm_row["float"],
            "is_critical_path": is_critical,
            "shipment_risk": shipment.risk_level if shipment else None,
            "workforce_gap": workforce_gap,
            "weather_exposed": weather_exposed,
            "risk_score": score,
            "risk_level": risk_level,
            "lead_time_weeks": lead_time_weeks,
            "mitigation_options": mitigation_options,
        }
        results.append(row)

    results.sort(key=lambda r: r["risk_score"], reverse=True)
    return results


def narrate_top_risks(db: Session, top_n: int = 3) -> str:
    """Optional LLM pass that turns the top N risk rows into an exec-readable paragraph."""
    ranked = analyze_schedule(db)[:top_n]
    fallback = " ".join(
        f"{r['name']} ({r['wbs_code']}) carries {r['risk_level']} risk, {r['lead_time_weeks']} weeks out, "
        f"driven by {'critical path exposure' if r['is_critical_path'] else 'schedule pressure'}"
        + (f" and a {r['shipment_risk']} equipment shipment" if r['shipment_risk'] in ('at_risk', 'critical') else '')
        + "."
        for r in ranked
    )
    llm_out = llm_service.generate(
        system_prompt=(
            "You are a construction project controls lead briefing the project director in 3-4 sentences "
            "on the top schedule risks, in plain, decisive language."
        ),
        user_prompt=str(ranked),
        max_tokens=220,
        fallback=fallback,
    )
    return llm_out["text"]

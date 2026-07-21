from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from ..database import get_db
from .. import models
from ..services import compliance_engine, schedule_engine, supply_chain_engine, commissioning_engine

router = APIRouter(prefix="/api/dashboard", tags=["Executive Dashboard"])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    items = db.query(models.ProcurementItem).all()
    evaluated = [i for i in items if i.compliance_score is not None]
    flagged = [i for i in items if i.status == "flagged"]

    schedule_rows = schedule_engine.analyze_schedule(db)
    high_risk_tasks = [r for r in schedule_rows if r["risk_level"] in ("high", "critical")]

    shipment_rows = supply_chain_engine.refresh_all(db)
    shipment_alerts = [r for r in shipment_rows if r["risk_level"] in ("critical", "at_risk")]

    coverage = commissioning_engine.coverage_summary(db)

    open_ncs = db.query(models.NonConformance).filter(models.NonConformance.status == "open").count()

    total_hours_saved = db.query(models.CoordinationLog).all()
    hours_saved_sum = round(sum(h.hours_saved for h in total_hours_saved), 1)
    hours_by_module = {}
    for h in total_hours_saved:
        hours_by_module[h.module] = round(hours_by_module.get(h.module, 0) + h.hours_saved, 1)

    return {
        "spec_compliance": {
            "items_reviewed": len(evaluated),
            "items_flagged": len(flagged),
            "detection_rate_pct": round(100 * len(flagged) / len(evaluated), 1) if evaluated else 0,
            "avg_compliance_score": round(sum(i.compliance_score for i in evaluated) / len(evaluated), 1) if evaluated else None,
        },
        "schedule_risk": {
            "tasks_tracked": len(schedule_rows),
            "high_or_critical_risk_tasks": len(high_risk_tasks),
            "avg_lead_time_weeks": round(
                sum(r["lead_time_weeks"] for r in high_risk_tasks) / len(high_risk_tasks), 1
            ) if high_risk_tasks else None,
        },
        "supply_chain": {
            "shipments_tracked": len(shipment_rows),
            "active_alerts": len(shipment_alerts),
            "critical_alerts": len([r for r in shipment_alerts if r["risk_level"] == "critical"]),
        },
        "commissioning": coverage,
        "quality": {
            "open_non_conformances": open_ncs,
        },
        "coordination_effort": {
            "total_hours_saved": hours_saved_sum,
            "hours_saved_by_module": hours_by_module,
            "note": "Estimated manual-effort hours displaced by automated agent actions logged to date, "
                    "based on industry-standard per-task review time benchmarks (see README).",
        },
    }


@router.get("/non-conformances")
def all_non_conformances(db: Session = Depends(get_db)):
    ncs = db.query(models.NonConformance).order_by(models.NonConformance.created_at.desc()).all()
    return [
        {
            "id": n.id, "source_module": n.source_module, "spec_code": n.spec_code,
            "title": n.title, "description": n.description, "severity": n.severity,
            "status": n.status, "created_at": n.created_at.isoformat(),
        }
        for n in ncs
    ]

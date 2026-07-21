"""
Supply Chain Visibility & Risk Agent.

Tracks long-lead critical equipment (UPS systems, generators, cooling
towers, switchgear) across manufacturing -> port -> transit -> customs ->
last-mile stages, and scores delivery risk against the date the site
schedule actually needs the equipment (required_on_site_date), not just
the vendor's promised delivery date. This distinction is what lets the
agent alert on procurement risk *before* it becomes a critical-path issue,
per the brief.
"""
import json
from datetime import datetime
from sqlalchemy.orm import Session
from .. import models

TODAY = datetime(2026, 7, 10)

STAGE_ORDER = ["manufacturing", "port_out", "in_transit", "port_in", "customs", "last_mile", "delivered"]


def _recompute_risk(shipment: models.Shipment) -> dict:
    effective_delivery = shipment.revised_delivery or shipment.planned_delivery
    buffer_days = (shipment.required_on_site_date - effective_delivery).days
    slip_days = (effective_delivery - shipment.planned_delivery).days

    if shipment.current_stage == "delivered":
        risk_level = "on_track"
    elif buffer_days < 0:
        risk_level = "critical"
    elif buffer_days <= 7:
        risk_level = "at_risk"
    elif buffer_days <= 21:
        risk_level = "watch"
    else:
        risk_level = "on_track"

    return {
        "buffer_days": buffer_days,
        "slip_days": slip_days,
        "risk_level": risk_level,
        "days_until_required": (shipment.required_on_site_date - TODAY).days,
    }


def refresh_all(db: Session) -> list:
    shipments = db.query(models.Shipment).all()
    output = []
    for s in shipments:
        calc = _recompute_risk(s)
        s.risk_level = calc["risk_level"]
        db.add(s)

        try:
            milestones = json.loads(s.milestones_json or "[]")
        except json.JSONDecodeError:
            milestones = []

        output.append({
            "id": s.id,
            "po_number": s.po_number,
            "equipment_name": s.equipment_name,
            "category": s.category,
            "origin": s.origin,
            "destination": s.destination,
            "mode": s.mode,
            "current_stage": s.current_stage,
            "stage_progress_pct": s.stage_progress_pct,
            "planned_delivery": s.planned_delivery.date().isoformat(),
            "revised_delivery": s.revised_delivery.date().isoformat() if s.revised_delivery else None,
            "required_on_site_date": s.required_on_site_date.date().isoformat(),
            "linked_task_wbs": s.linked_task_wbs,
            "milestones": milestones,
            **calc,
        })
    db.commit()
    output.sort(key=lambda r: {"critical": 0, "at_risk": 1, "watch": 2, "on_track": 3}[r["risk_level"]])
    return output


def alerts(db: Session) -> list:
    all_rows = refresh_all(db)
    return [r for r in all_rows if r["risk_level"] in ("critical", "at_risk")]


def procurement_alternatives(db: Session, shipment_id: int) -> dict:
    """Rule-based 'what if we switch vendor / mode' modelling for an at-risk shipment."""
    s = db.query(models.Shipment).filter(models.Shipment.id == shipment_id).first()
    if not s:
        return {"error": "shipment not found"}

    calc = _recompute_risk(s)
    options = []
    if s.mode in ("sea", "rail"):
        options.append({
            "option": "Air freight final leg",
            "estimated_days_saved": 12,
            "estimated_cost_impact": "High (~3-5x freight cost for this shipment)",
            "recommendation": "Use only if buffer is negative or single-digit days.",
        })
    options.append({
        "option": "Alternate pre-qualified vendor (if available for this equipment category)",
        "estimated_days_saved": "Varies - typically resets lead time to vendor's current stock position",
        "estimated_cost_impact": "Medium; may require expedited spec re-approval",
        "recommendation": "Only viable if vendor is pre-qualified against the same spec clause.",
    })
    options.append({
        "option": "Resequence dependent site task within available float",
        "estimated_days_saved": "Up to the linked task's float, at zero cost",
        "estimated_cost_impact": "None",
        "recommendation": "Always evaluate first before paying for expediting.",
    })
    return {"shipment": s.equipment_name, "current_risk": calc, "options": options}

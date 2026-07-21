from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional
from ..database import get_db
from .. import models
from ..services import compliance_engine

router = APIRouter(prefix="/api/spec-compliance", tags=["Spec & Quality Compliance Agent"])


class ProcurementItemIn(BaseModel):
    po_number: str
    item_name: str
    category: str
    vendor: str
    spec_code: Optional[str] = None
    submitted_value: str
    unit: Optional[str] = None


@router.get("/spec-clauses")
def list_spec_clauses(db: Session = Depends(get_db)):
    clauses = db.query(models.SpecClause).all()
    return [
        {
            "spec_code": c.spec_code, "standard_ref": c.standard_ref, "discipline": c.discipline,
            "equipment_category": c.equipment_category, "parameter_name": c.parameter_name,
            "parameter_unit": c.parameter_unit, "min_value": c.min_value, "max_value": c.max_value,
            "allowed_values": c.allowed_values, "clause_text": c.clause_text,
        }
        for c in clauses
    ]


@router.get("/items")
def list_items(db: Session = Depends(get_db)):
    items = db.query(models.ProcurementItem).order_by(models.ProcurementItem.id.desc()).all()
    return [
        {
            "id": i.id, "po_number": i.po_number, "item_name": i.item_name, "category": i.category,
            "vendor": i.vendor, "spec_code": i.spec_code, "submitted_value": i.submitted_value,
            "unit": i.unit, "status": i.status, "compliance_score": i.compliance_score,
            "submittal_date": i.submittal_date.isoformat() if i.submittal_date else None,
        }
        for i in items
    ]


@router.post("/items")
def create_item(payload: ProcurementItemIn, db: Session = Depends(get_db)):
    item = models.ProcurementItem(**payload.dict())
    db.add(item)
    db.commit()
    db.refresh(item)
    result = compliance_engine.evaluate_item(db, item)
    return result


@router.post("/items/{item_id}/evaluate")
def evaluate_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(models.ProcurementItem).filter(models.ProcurementItem.id == item_id).first()
    if not item:
        raise HTTPException(404, "Procurement item not found")
    return compliance_engine.evaluate_item(db, item)


@router.post("/evaluate-all-pending")
def evaluate_all_pending(db: Session = Depends(get_db)):
    return compliance_engine.evaluate_all_pending(db)


@router.get("/non-conformances")
def list_non_conformances(db: Session = Depends(get_db)):
    ncs = (
        db.query(models.NonConformance)
        .filter(models.NonConformance.source_module == "spec_compliance")
        .order_by(models.NonConformance.created_at.desc())
        .all()
    )
    return [
        {
            "id": n.id, "spec_code": n.spec_code, "title": n.title, "description": n.description,
            "severity": n.severity, "status": n.status, "created_at": n.created_at.isoformat(),
        }
        for n in ncs
    ]


@router.get("/summary")
def compliance_summary(db: Session = Depends(get_db)):
    items = db.query(models.ProcurementItem).all()
    evaluated = [i for i in items if i.compliance_score is not None]
    flagged = [i for i in items if i.status == "flagged"]
    avg_score = round(sum(i.compliance_score for i in evaluated) / len(evaluated), 1) if evaluated else None
    return {
        "total_items": len(items),
        "evaluated_items": len(evaluated),
        "flagged_items": len(flagged),
        "average_compliance_score": avg_score,
        "detection_rate_pct": round(100 * len(flagged) / len(evaluated), 1) if evaluated else None,
    }

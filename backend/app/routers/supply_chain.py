from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import supply_chain_engine

router = APIRouter(prefix="/api/supply-chain", tags=["Supply Chain Visibility & Risk Agent"])


@router.get("/shipments")
def get_shipments(db: Session = Depends(get_db)):
    return supply_chain_engine.refresh_all(db)


@router.get("/alerts")
def get_alerts(db: Session = Depends(get_db)):
    return supply_chain_engine.alerts(db)


@router.get("/shipments/{shipment_id}/alternatives")
def alternatives(shipment_id: int, db: Session = Depends(get_db)):
    return supply_chain_engine.procurement_alternatives(db, shipment_id)


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    rows = supply_chain_engine.refresh_all(db)
    by_level = {}
    for r in rows:
        by_level[r["risk_level"]] = by_level.get(r["risk_level"], 0) + 1
    return {
        "total_shipments": len(rows),
        "by_risk_level": by_level,
        "critical_alerts": by_level.get("critical", 0),
        "at_risk_alerts": by_level.get("at_risk", 0),
    }

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import schedule_engine

router = APIRouter(prefix="/api/schedule-risk", tags=["Predictive Schedule Risk Engine"])


@router.get("/analysis")
def get_analysis(db: Session = Depends(get_db)):
    return schedule_engine.analyze_schedule(db)


@router.get("/top-risks")
def top_risks(limit: int = 5, db: Session = Depends(get_db)):
    return schedule_engine.analyze_schedule(db)[:limit]


@router.get("/briefing")
def briefing(db: Session = Depends(get_db)):
    return {"narrative": schedule_engine.narrate_top_risks(db)}


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    rows = schedule_engine.analyze_schedule(db)
    if not rows:
        return {"total_tasks": 0}
    by_level = {}
    for r in rows:
        by_level[r["risk_level"]] = by_level.get(r["risk_level"], 0) + 1
    critical_path_tasks = len([r for r in rows if r["is_critical_path"]])
    avg_lead_time = round(sum(r["lead_time_weeks"] for r in rows if r["risk_level"] in ("high", "critical")) /
                           max(1, by_level.get("high", 0) + by_level.get("critical", 0)), 1)
    return {
        "total_tasks": len(rows),
        "by_risk_level": by_level,
        "critical_path_tasks": critical_path_tasks,
        "avg_lead_time_weeks_for_at_risk_tasks": avg_lead_time,
    }

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import commissioning_engine

router = APIRouter(prefix="/api/commissioning", tags=["Commissioning Quality Assurance Copilot"])


class TestResultIn(BaseModel):
    measured_value: float
    tested_by: str


@router.get("/systems")
def systems(db: Session = Depends(get_db)):
    return commissioning_engine.list_systems(db)


@router.get("/systems/{system}/sequence")
def sequence(system: str, db: Session = Depends(get_db)):
    return commissioning_engine.get_sequence(db, system)


@router.get("/systems/{system}/next-test")
def next_test(system: str, db: Session = Depends(get_db)):
    return commissioning_engine.next_test(db, system) or {}


@router.post("/tests/{test_id}/record-result")
def record_result(test_id: int, payload: TestResultIn, db: Session = Depends(get_db)):
    return commissioning_engine.record_result(db, test_id, payload.measured_value, payload.tested_by)


@router.get("/coverage")
def coverage(db: Session = Depends(get_db)):
    return commissioning_engine.coverage_summary(db)


@router.get("/systems/{system}/report")
def report(system: str, db: Session = Depends(get_db)):
    return {
        "system": system,
        "summary": commissioning_engine.generate_as_commissioned_summary(db, system),
        "tests": commissioning_engine.get_sequence(db, system),
    }

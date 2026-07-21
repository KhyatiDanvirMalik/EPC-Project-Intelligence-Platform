from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import rfi_engine

router = APIRouter(prefix="/api/rfi", tags=["Project Knowledge & RFI Intelligence Agent"])


class AskIn(BaseModel):
    question: str
    discipline: Optional[str] = None


class RFIIn(BaseModel):
    subject: str
    question: str
    discipline: str
    submitted_by: str


@router.post("/ask")
def ask(payload: AskIn, db: Session = Depends(get_db)):
    return rfi_engine.ask(db, payload.question, payload.discipline)


@router.post("/submit")
def submit(payload: RFIIn, db: Session = Depends(get_db)):
    return rfi_engine.submit_rfi(db, payload.subject, payload.question, payload.discipline, payload.submitted_by)


@router.get("/list")
def list_rfis(db: Session = Depends(get_db)):
    return rfi_engine.list_rfis(db)

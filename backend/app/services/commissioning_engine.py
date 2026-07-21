"""
Commissioning Quality Assurance Copilot.

Guides engineers through Integrated System Test (IST) sequences referencing
TIA-942, BICSI, and Uptime Institute Tier standards, records measured
results against acceptance criteria, auto-flags non-conformances, and
assembles the as-commissioned documentation package + coverage KPI.
"""
from datetime import datetime
from sqlalchemy.orm import Session
from .. import models
from . import llm_service

TODAY = datetime(2026, 7, 10)


def list_systems(db: Session) -> list:
    systems = db.query(models.TestProcedure.system).distinct().all()
    return [s[0] for s in systems]


def get_sequence(db: Session, system: str) -> list:
    procs = (
        db.query(models.TestProcedure)
        .filter(models.TestProcedure.system == system)
        .order_by(models.TestProcedure.sequence_order)
        .all()
    )
    return [_serialize(p) for p in procs]


def next_test(db: Session, system: str):
    procs = get_sequence(db, system)
    for p in procs:
        if p["status"] in ("not_started", "in_progress"):
            return p
    return None


def _serialize(p: models.TestProcedure) -> dict:
    return {
        "id": p.id,
        "test_code": p.test_code,
        "system": p.system,
        "test_name": p.test_name,
        "standard_ref": p.standard_ref,
        "acceptance_criteria": p.acceptance_criteria,
        "unit": p.unit,
        "min_acceptable": p.min_acceptable,
        "max_acceptable": p.max_acceptable,
        "measured_value": p.measured_value,
        "status": p.status,
        "tested_by": p.tested_by,
        "test_date": p.test_date.isoformat() if p.test_date else None,
        "sequence_order": p.sequence_order,
        "notes": p.notes,
    }


def record_result(db: Session, test_id: int, measured_value: float, tested_by: str) -> dict:
    proc = db.query(models.TestProcedure).filter(models.TestProcedure.id == test_id).first()
    if not proc:
        return {"error": "test procedure not found"}

    passed = True
    if proc.min_acceptable is not None and measured_value < proc.min_acceptable:
        passed = False
    if proc.max_acceptable is not None and measured_value > proc.max_acceptable:
        passed = False

    proc.measured_value = measured_value
    proc.status = "pass" if passed else "fail"
    proc.tested_by = tested_by
    proc.test_date = TODAY
    db.add(proc)

    if not passed:
        nc = models.NonConformance(
            linked_task_wbs=proc.linked_task_wbs,
            source_module="commissioning",
            title=f"IST FAIL: {proc.test_name} ({proc.system})",
            description=(
                f"Measured {measured_value} {proc.unit or ''} against acceptance criteria "
                f"'{proc.acceptance_criteria}' ({proc.standard_ref}). Outside accepted range "
                f"[{proc.min_acceptable}, {proc.max_acceptable}]."
            ),
            severity="critical" if proc.standard_ref and "Tier" in proc.standard_ref else "major",
        )
        db.add(nc)

    # Manual commissioning documentation for one IST typically takes ~1.1 hrs
    # (witnessing, paperwork, filing); automated record generation takes ~0.1 hrs of review.
    db.add(models.CoordinationLog(
        module="commissioning",
        action=f"Auto-generated test record for {proc.test_code}",
        hours_saved=1.0,
    ))
    db.commit()

    result = _serialize(proc)
    result["passed"] = passed
    return result


def coverage_summary(db: Session) -> dict:
    all_tests = db.query(models.TestProcedure).all()
    total = len(all_tests)
    completed = len([t for t in all_tests if t.status in ("pass", "fail")])
    passed = len([t for t in all_tests if t.status == "pass"])
    failed = len([t for t in all_tests if t.status == "fail"])
    by_system = {}
    for t in all_tests:
        by_system.setdefault(t.system, {"total": 0, "completed": 0, "pass": 0, "fail": 0})
        by_system[t.system]["total"] += 1
        if t.status in ("pass", "fail"):
            by_system[t.system]["completed"] += 1
        if t.status == "pass":
            by_system[t.system]["pass"] += 1
        if t.status == "fail":
            by_system[t.system]["fail"] += 1

    return {
        "total_tests": total,
        "completed_tests": completed,
        "coverage_pct": round(100 * completed / total, 1) if total else 0.0,
        "passed": passed,
        "failed": failed,
        "by_system": by_system,
    }


def generate_as_commissioned_summary(db: Session, system: str) -> str:
    procs = get_sequence(db, system)
    fails = [p for p in procs if p["status"] == "fail"]
    passes = [p for p in procs if p["status"] == "pass"]
    fallback = (
        f"{system}: {len(passes)} of {len(procs)} tests passed. "
        + (f"{len(fails)} test(s) failed and require re-test after remediation: "
           + ", ".join(f['test_name'] for f in fails) + "." if fails else "All executed tests met acceptance criteria.")
    )
    llm_out = llm_service.generate(
        system_prompt=(
            "You are a commissioning manager writing the summary paragraph of an as-commissioned "
            "quality report for a data centre system. Be factual and concise, 3-4 sentences."
        ),
        user_prompt=str(procs),
        max_tokens=220,
        fallback=fallback,
    )
    return llm_out["text"]

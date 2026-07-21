from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Boolean
from datetime import datetime
from .database import Base


class SpecClause(Base):
    """A single requirement clause extracted from a spec/standard document."""
    __tablename__ = "spec_clauses"

    id = Column(Integer, primary_key=True, index=True)
    spec_code = Column(String, unique=True, index=True)          # e.g. ELEC-SPEC-014-A
    standard_ref = Column(String)                                 # e.g. TIA-942-B, IEC 62040
    discipline = Column(String)                                   # Electrical / Mechanical / IT / Fire
    equipment_category = Column(String)                           # UPS / Generator / CRAH / Switchgear ...
    parameter_name = Column(String)                                # e.g. "Redundancy Configuration"
    parameter_unit = Column(String, nullable=True)
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)
    allowed_values = Column(Text, nullable=True)                   # comma separated, for categorical params
    clause_text = Column(Text)                                     # full readable requirement text


class ProcurementItem(Base):
    """A vendor submittal / procurement order line item to be checked against spec."""
    __tablename__ = "procurement_items"

    id = Column(Integer, primary_key=True, index=True)
    po_number = Column(String, index=True)
    item_name = Column(String)
    category = Column(String)
    vendor = Column(String)
    spec_code = Column(String, index=True)                         # linked SpecClause.spec_code
    submitted_value = Column(String)                                # raw value as submitted (numeric or text)
    unit = Column(String, nullable=True)
    submittal_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="pending_review")              # pending_review / compliant / flagged
    compliance_score = Column(Float, nullable=True)


class NonConformance(Base):
    __tablename__ = "non_conformances"

    id = Column(Integer, primary_key=True, index=True)
    procurement_item_id = Column(Integer, nullable=True)
    linked_task_wbs = Column(String, nullable=True)
    source_module = Column(String)                                  # spec_compliance / commissioning
    spec_code = Column(String, nullable=True)
    title = Column(String)
    description = Column(Text)
    severity = Column(String)                                       # critical / major / minor
    status = Column(String, default="open")                         # open / under_review / closed
    detected_by = Column(String, default="AI Compliance Agent")
    created_at = Column(DateTime, default=datetime.utcnow)


class ScheduleTask(Base):
    __tablename__ = "schedule_tasks"

    id = Column(Integer, primary_key=True, index=True)
    wbs_code = Column(String, unique=True, index=True)
    name = Column(String)
    trade = Column(String)
    predecessors = Column(String, nullable=True)                    # comma separated wbs codes
    duration_days = Column(Integer)
    planned_start = Column(DateTime)
    planned_end = Column(DateTime)
    actual_start = Column(DateTime, nullable=True)
    actual_end = Column(DateTime, nullable=True)
    percent_complete = Column(Float, default=0.0)
    status = Column(String, default="not_started")                  # not_started / in_progress / complete
    linked_po_number = Column(String, nullable=True)                 # equipment this task depends on
    workforce_required = Column(Integer, default=0)
    workforce_available = Column(Integer, default=0)


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    po_number = Column(String, index=True)
    equipment_name = Column(String)
    category = Column(String)
    origin = Column(String)
    destination = Column(String)
    mode = Column(String)                                            # sea / air / road / rail
    current_stage = Column(String)                                   # manufacturing/port_out/in_transit/port_in/customs/last_mile/delivered
    stage_progress_pct = Column(Float, default=0.0)
    planned_delivery = Column(DateTime)
    revised_delivery = Column(DateTime, nullable=True)
    required_on_site_date = Column(DateTime)                         # from schedule task planned_start
    linked_task_wbs = Column(String, nullable=True)
    milestones_json = Column(Text)                                   # JSON list of {stage, date, note}
    risk_level = Column(String, default="on_track")                  # on_track / watch / at_risk / critical
    last_updated = Column(DateTime, default=datetime.utcnow)


class TestProcedure(Base):
    __tablename__ = "test_procedures"

    id = Column(Integer, primary_key=True, index=True)
    test_code = Column(String, unique=True, index=True)
    system = Column(String)                                          # e.g. "UPS System A - Integrated System Test"
    test_name = Column(String)
    standard_ref = Column(String)                                    # TIA-942 / BICSI / Uptime Tier III
    acceptance_criteria = Column(Text)
    unit = Column(String, nullable=True)
    min_acceptable = Column(Float, nullable=True)
    max_acceptable = Column(Float, nullable=True)
    measured_value = Column(Float, nullable=True)
    status = Column(String, default="not_started")                   # not_started / in_progress / pass / fail
    tested_by = Column(String, nullable=True)
    test_date = Column(DateTime, nullable=True)
    linked_task_wbs = Column(String, nullable=True)
    sequence_order = Column(Integer, default=0)
    notes = Column(Text, nullable=True)


class ProjectDocument(Base):
    """Corpus for the RFI / knowledge RAG agent: specs, submittals, minutes, change orders, past RFIs."""
    __tablename__ = "project_documents"

    id = Column(Integer, primary_key=True, index=True)
    doc_code = Column(String, unique=True, index=True)
    doc_type = Column(String)                                        # specification / submittal / rfi / minutes / change_order
    discipline = Column(String)
    title = Column(String)
    content = Column(Text)


class RFI(Base):
    __tablename__ = "rfis"

    id = Column(Integer, primary_key=True, index=True)
    rfi_number = Column(String, unique=True, index=True)
    subject = Column(String)
    question = Column(Text)
    discipline = Column(String)
    submitted_by = Column(String, nullable=True)
    status = Column(String, default="open")                          # open / answered
    answer = Column(Text, nullable=True)
    cited_doc_codes = Column(Text, nullable=True)                     # comma separated
    similar_rfi_numbers = Column(Text, nullable=True)                 # comma separated
    created_at = Column(DateTime, default=datetime.utcnow)
    answered_at = Column(DateTime, nullable=True)


class CoordinationLog(Base):
    """Tracks estimated manual-hours saved per agent action, for the dashboard KPI."""
    __tablename__ = "coordination_log"

    id = Column(Integer, primary_key=True, index=True)
    module = Column(String)
    action = Column(String)
    hours_saved = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

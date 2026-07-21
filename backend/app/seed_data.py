"""
Seeds a realistic, internally-consistent snapshot of a hyperscale data centre
EPC project as of 2026-07-10: civil/structural work complete, MEP equipment
installation underway, commissioning not yet started. Deliberately plants:
  - several spec deviations (UPS efficiency, UPS autonomy, generator fuel
    runtime, CRAH redundancy/capacity, raised floor load rating)
  - a critical-path-adjacent generator delivery slip + a CRAH delivery slip,
    each compounding with a workforce shortfall on the same task
  - one failed commissioning test (UPS rectifier efficiency)
  - three previously-answered RFIs that a new similar question should surface

Run with: python -m app.seed_data   (from the backend/ directory)
"""
from datetime import datetime
import json

from .database import Base, engine, SessionLocal
from . import models
from .services import compliance_engine, commissioning_engine, rfi_engine

TODAY = datetime(2026, 7, 10)


def d(*args):
    return datetime(*args)


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def seed_spec_clauses(db):
    clauses = [
        dict(spec_code="ELEC-SWG-001", standard_ref="IEC 62271-200", discipline="Electrical",
             equipment_category="Switchgear", parameter_name="Rated Voltage", parameter_unit="kV",
             min_value=10.8, max_value=11.2,
             clause_text="MV switchgear shall be rated 11 kV nominal (+/-2%) per IEC 62271-200."),
        dict(spec_code="ELEC-SWG-002", standard_ref="IEC 62271-200", discipline="Electrical",
             equipment_category="Switchgear", parameter_name="Rated Short-Circuit Current", parameter_unit="kA",
             min_value=25, max_value=None,
             clause_text="Switchgear shall have a minimum rated short-circuit withstand current of 25 kA for 3 seconds."),
        dict(spec_code="ELEC-UPS-001", standard_ref="TIA-942-B", discipline="Electrical",
             equipment_category="UPS", parameter_name="Redundancy Configuration", parameter_unit=None,
             allowed_values="N+1,2N",
             clause_text="UPS system shall be configured N+1 or 2N per TIA-942-B Tier III requirements; N configuration is not acceptable."),
        dict(spec_code="ELEC-UPS-002", standard_ref="IEC 62040-3", discipline="Electrical",
             equipment_category="UPS", parameter_name="Rated Efficiency", parameter_unit="%",
             min_value=95, max_value=None,
             clause_text="UPS system shall achieve a minimum 95% efficiency at full rated load per IEC 62040-3."),
        dict(spec_code="ELEC-UPS-003", standard_ref="Uptime Institute Tier III", discipline="Electrical",
             equipment_category="UPS", parameter_name="Battery Autonomy", parameter_unit="min",
             min_value=15, max_value=None,
             clause_text="Battery autonomy shall be a minimum of 15 minutes at full rated load ahead of generator assumption of load."),
        dict(spec_code="ELEC-GEN-001", standard_ref="Uptime Institute Tier III", discipline="Electrical",
             equipment_category="Generator", parameter_name="Fuel Storage Runtime", parameter_unit="hours",
             min_value=72, max_value=None,
             clause_text="On-site fuel storage shall provide a minimum of 72 hours continuous run capacity at rated load."),
        dict(spec_code="ELEC-GEN-002", standard_ref="NFPA 110", discipline="Electrical",
             equipment_category="Generator", parameter_name="Rated Capacity", parameter_unit="kVA",
             min_value=2450, max_value=2550,
             clause_text="Standby generator rated capacity shall be 2500 kVA per unit (+/-2%)."),
        dict(spec_code="MECH-CHL-001", standard_ref="ASHRAE 90.1", discipline="Mechanical",
             equipment_category="Chiller", parameter_name="Coefficient of Performance", parameter_unit="COP",
             min_value=3.2, max_value=None,
             clause_text="Chiller COP shall be a minimum of 3.2 at ARI design conditions."),
        dict(spec_code="MECH-CHL-002", standard_ref="TIA-942-B", discipline="Mechanical",
             equipment_category="Chiller", parameter_name="Redundancy Configuration", parameter_unit=None,
             allowed_values="N+1,2N",
             clause_text="Chiller plant shall be configured N+1 minimum."),
        dict(spec_code="MECH-CRAH-001", standard_ref="TIA-942-B", discipline="Mechanical",
             equipment_category="CRAH", parameter_name="Redundancy Configuration", parameter_unit=None,
             allowed_values="N+1,2N",
             clause_text="CRAH units per data hall shall be configured N+1 minimum per TIA-942-B."),
        dict(spec_code="MECH-CRAH-002", standard_ref="TIA-942-B", discipline="Mechanical",
             equipment_category="CRAH", parameter_name="Cooling Capacity per Unit", parameter_unit="kW",
             min_value=100, max_value=120,
             clause_text="Each CRAH unit shall provide 100-120 kW sensible cooling capacity."),
        dict(spec_code="FIRE-SUP-001", standard_ref="NFPA 2001", discipline="Fire Protection",
             equipment_category="Fire Suppression", parameter_name="Agent Design Concentration", parameter_unit="%",
             min_value=8, max_value=10,
             clause_text="Clean agent (Novec 1230) design concentration shall be 8-10% for the data hall hazard class per NFPA 2001."),
        dict(spec_code="IT-RACK-001", standard_ref="TIA-942-B", discipline="IT Infrastructure",
             equipment_category="IT Rack", parameter_name="Rack Power Density", parameter_unit="kW",
             min_value=8, max_value=12,
             clause_text="Standard IT racks shall support 8-12 kW power density with hot/cold aisle containment."),
        dict(spec_code="STRUCT-FLR-001", standard_ref="BICSI 002", discipline="Structural",
             equipment_category="Raised Floor", parameter_name="Live Load Rating", parameter_unit="kPa",
             min_value=12, max_value=None,
             clause_text="Raised access floor shall support a minimum 12 kPa distributed live load."),
    ]
    for c in clauses:
        db.add(models.SpecClause(**c))
    db.commit()


def seed_procurement_items(db):
    items = [
        ("PO-2201", "11kV MV Switchgear Panel - Type A", "Switchgear", "Schneider Electric India", "ELEC-SWG-001", "11", "kV"),
        ("PO-2201", "11kV MV Switchgear - Short Circuit Rating", "Switchgear", "Schneider Electric India", "ELEC-SWG-002", "25", "kA"),
        ("PO-2305", "Modular UPS System 3x500kVA - Redundancy", "UPS", "Eaton Power Quality", "ELEC-UPS-001", "N+1", None),
        ("PO-2305", "Modular UPS System - Efficiency Rating", "UPS", "Eaton Power Quality", "ELEC-UPS-002", "91.2", "%"),
        ("PO-2305", "Modular UPS System - Battery Autonomy", "UPS", "Eaton Power Quality", "ELEC-UPS-003", "12", "min"),
        ("PO-2410", "Standby Diesel Generator - Fuel Tank Runtime", "Generator", "Kirloskar Oil Engines", "ELEC-GEN-001", "48", "hours"),
        ("PO-2410", "Standby Diesel Generator - Rated Capacity", "Generator", "Kirloskar Oil Engines", "ELEC-GEN-002", "2500", "kVA"),
        ("PO-2512", "Centrifugal Chiller Unit - COP Rating", "Chiller", "Blue Star Ltd", "MECH-CHL-001", "3.35", "COP"),
        ("PO-2512", "Chiller Plant - Redundancy Configuration", "Chiller", "Blue Star Ltd", "MECH-CHL-002", "N+1", None),
        ("PO-2618", "CRAH Units - Data Hall 1 Redundancy", "CRAH", "Stulz India", "MECH-CRAH-001", "N", None),
        ("PO-2618", "CRAH Unit - Cooling Capacity", "CRAH", "Stulz India", "MECH-CRAH-002", "135", "kW"),
        ("PO-2721", "Clean Agent Suppression - Design Concentration", "Fire Suppression", "Kidde Fire Systems", "FIRE-SUP-001", "9.1", "%"),
        ("PO-2810", "IT Rack - Power Density Rating", "IT Rack", "Vertiv", "IT-RACK-001", "10.5", "kW"),
        ("PO-2905", "Raised Access Floor - Live Load Rating", "Raised Floor", "Tate Access Floors", "STRUCT-FLR-001", "11.2", "kPa"),
    ]
    for po, name, category, vendor, spec_code, value, unit in items:
        item = models.ProcurementItem(
            po_number=po, item_name=name, category=category, vendor=vendor,
            spec_code=spec_code, submitted_value=value, unit=unit,
        )
        db.add(item)
    db.commit()

    for item in db.query(models.ProcurementItem).all():
        compliance_engine.evaluate_item(db, item)


def seed_schedule_tasks(db):
    # (wbs, name, trade, predecessors, duration_days, planned_start, planned_end,
    #  status, pct_complete, linked_po, workforce_required, workforce_available)
    tasks = [
        ("SW-100", "Site Clearance & Earthworks", "Site Works", "", 20, d(2026, 1, 5), d(2026, 1, 25), "complete", 100, None, 15, 15),
        ("CV-110", "Foundation & Piling", "Civil", "SW-100", 35, d(2026, 1, 26), d(2026, 3, 1), "complete", 100, None, 20, 20),
        ("CV-120", "Basement RCC Structure", "Civil", "CV-110", 40, d(2026, 3, 2), d(2026, 4, 11), "complete", 100, None, 25, 25),
        ("ST-130", "Superstructure - Data Hall Building", "Structural", "CV-120", 55, d(2026, 4, 12), d(2026, 6, 5), "complete", 100, None, 30, 30),
        ("EL-200", "MV Switchgear Room Fit-out", "Electrical", "ST-130", 15, d(2026, 6, 6), d(2026, 6, 21), "complete", 100, None, 8, 8),
        ("EL-220", "Generator Yard Civil Works", "Civil", "CV-120", 18, d(2026, 4, 12), d(2026, 4, 30), "complete", 100, None, 10, 10),
        ("MC-300", "Chiller Plant Civil & Yard", "Civil", "CV-120", 20, d(2026, 4, 12), d(2026, 5, 2), "complete", 100, None, 10, 10),
        ("EL-240", "UPS Room Fit-out", "Electrical", "ST-130", 12, d(2026, 6, 6), d(2026, 6, 18), "complete", 100, None, 6, 6),

        ("ST-140", "Roofing & Envelope", "Roofing & Envelope", "", 25, d(2026, 6, 6), d(2026, 7, 1), "in_progress", 70, None, 12, 12),
        ("EL-210", "MV Switchgear Installation", "Electrical", "", 20, d(2026, 6, 22), d(2026, 7, 12), "in_progress", 55, "SWG-01", 8, 8),
        ("EL-230", "Standby Generator Installation", "Electrical", "", 18, d(2026, 7, 5), d(2026, 7, 23), "in_progress", 15, "GEN-01", 10, 7),
        ("EL-250", "UPS System Installation", "Electrical", "", 15, d(2026, 6, 19), d(2026, 7, 4), "in_progress", 90, "UPS-01", 6, 6),
        ("EL-260", "Busway & Power Distribution Install", "Electrical", "EL-210,EL-250", 20, d(2026, 7, 13), d(2026, 8, 2), "not_started", 0, "BUS-01", 8, 8),
        ("MC-310", "Chiller Installation", "Mechanical", "", 22, d(2026, 7, 1), d(2026, 7, 23), "in_progress", 40, "CHL-01", 6, 6),
        ("MC-320", "CRAH Unit Installation - Data Hall", "Mechanical", "ST-140", 18, d(2026, 7, 2), d(2026, 7, 20), "not_started", 0, "CRAH-01", 7, 5),
        ("MC-330", "Chilled Water Piping & BMS Integration", "Mechanical", "MC-310,MC-320", 20, d(2026, 7, 24), d(2026, 8, 13), "not_started", 0, None, 6, 6),
        ("FP-400", "Fire Suppression System Install", "Fire Protection", "ST-140", 15, d(2026, 7, 2), d(2026, 7, 17), "not_started", 0, "FPS-01", 5, 5),
        ("IT-500", "IT Rack & Containment Install", "IT Infrastructure", "ST-140", 15, d(2026, 7, 2), d(2026, 7, 17), "not_started", 0, "RACK-01", 6, 6),
        ("IT-510", "Structured Cabling", "IT Infrastructure", "IT-500", 20, d(2026, 7, 18), d(2026, 8, 7), "not_started", 0, None, 8, 8),
        ("CX-600", "Level 1 Component Testing - Electrical", "Commissioning", "EL-260", 10, d(2026, 8, 3), d(2026, 8, 13), "not_started", 0, None, 4, 4),
        ("CX-610", "Level 1 Component Testing - Mechanical", "Commissioning", "MC-330", 10, d(2026, 8, 14), d(2026, 8, 24), "not_started", 0, None, 4, 4),
        ("CX-620", "Level 2 Integrated Systems Test (IST)", "Commissioning", "CX-600,CX-610,FP-400", 15, d(2026, 8, 25), d(2026, 9, 9), "not_started", 0, None, 6, 6),
        ("CX-630", "Level 3 IST - Full Load", "Commissioning", "CX-620", 10, d(2026, 9, 10), d(2026, 9, 20), "not_started", 0, None, 6, 6),
        ("CX-640", "Tier III Certification Handover", "Commissioning", "CX-630,IT-510", 10, d(2026, 9, 21), d(2026, 10, 1), "not_started", 0, None, 3, 3),
    ]
    for wbs, name, trade, preds, dur, ps, pe, status, pct, po, wf_req, wf_avail in tasks:
        db.add(models.ScheduleTask(
            wbs_code=wbs, name=name, trade=trade, predecessors=preds, duration_days=dur,
            planned_start=ps, planned_end=pe, status=status, percent_complete=pct,
            linked_po_number=po, workforce_required=wf_req, workforce_available=wf_avail,
        ))
    db.commit()


def seed_shipments(db):
    def m(stage, date, note):
        return {"stage": stage, "date": date, "note": note}

    shipments = [
        dict(po_number="SWG-01", equipment_name="11kV MV Switchgear (3200A)", category="Switchgear",
             origin="Vadodara, India", destination="Site - Data Hall 1", mode="road",
             current_stage="delivered", stage_progress_pct=100,
             planned_delivery=d(2026, 6, 15), revised_delivery=None, required_on_site_date=d(2026, 6, 20),
             linked_task_wbs="EL-210",
             milestones=[m("manufacturing", "2026-05-20", "FAT completed at factory"),
                         m("in_transit", "2026-06-10", "Dispatched from Vadodara"),
                         m("delivered", "2026-06-14", "Received at site, offloaded to switchgear room")]),
        dict(po_number="UPS-01", equipment_name="Modular UPS System 3x500kVA", category="UPS",
             origin="Cork, Ireland", destination="Site - UPS Room", mode="sea+road",
             current_stage="delivered", stage_progress_pct=100,
             planned_delivery=d(2026, 6, 18), revised_delivery=d(2026, 6, 17), required_on_site_date=d(2026, 6, 18),
             linked_task_wbs="EL-250",
             milestones=[m("manufacturing", "2026-04-25", "Factory test complete, Cork"),
                         m("port_out", "2026-05-05", "Departed Cork on vessel MSC Anna"),
                         m("port_in", "2026-06-08", "Arrived JNPT Mumbai, customs cleared"),
                         m("delivered", "2026-06-17", "Delivered to site one day ahead of plan")]),
        dict(po_number="CHL-01", equipment_name="Centrifugal Chiller Units (x3)", category="Chiller",
             origin="Chennai, India", destination="Site - Chiller Yard", mode="road",
             current_stage="last_mile", stage_progress_pct=90,
             planned_delivery=d(2026, 6, 28), revised_delivery=d(2026, 6, 30), required_on_site_date=d(2026, 6, 30),
             linked_task_wbs="MC-310",
             milestones=[m("manufacturing", "2026-05-15", "Production complete"),
                         m("in_transit", "2026-06-20", "Dispatched from Chennai plant"),
                         m("last_mile", "2026-06-29", "On final approach to site, ETA within hours")]),
        dict(po_number="GEN-01", equipment_name="Standby Diesel Generators 2500kVA (x2)", category="Generator",
             origin="Pune, India", destination="Site - Generator Yard", mode="road",
             current_stage="in_transit", stage_progress_pct=45,
             planned_delivery=d(2026, 7, 1), revised_delivery=d(2026, 7, 18), required_on_site_date=d(2026, 7, 3),
             linked_task_wbs="EL-230",
             milestones=[m("manufacturing", "2026-05-28", "Production delayed 3 weeks - alternator sub-vendor backlog"),
                         m("manufacturing", "2026-06-25", "FAT completed, dispatch delayed further"),
                         m("in_transit", "2026-07-08", "Dispatched from Pune, revised ETA 2026-07-18")]),
        dict(po_number="CRAH-01", equipment_name="CRAH Units - Data Hall 1 (x6)", category="CRAH",
             origin="Pune, India", destination="Site - Data Hall 1", mode="road",
             current_stage="manufacturing", stage_progress_pct=60,
             planned_delivery=d(2026, 6, 28), revised_delivery=d(2026, 7, 15), required_on_site_date=d(2026, 6, 30),
             linked_task_wbs="MC-320",
             milestones=[m("manufacturing", "2026-06-01", "Production started"),
                         m("manufacturing", "2026-07-05", "Component shortage on EC fan assemblies, revised ETA issued")]),
        dict(po_number="FPS-01", equipment_name="Clean Agent Fire Suppression Package", category="Fire Suppression",
             origin="Gurugram, India", destination="Site - Data Hall 1", mode="road",
             current_stage="in_transit", stage_progress_pct=70,
             planned_delivery=d(2026, 6, 29), revised_delivery=d(2026, 6, 27), required_on_site_date=d(2026, 6, 30),
             linked_task_wbs="FP-400",
             milestones=[m("manufacturing", "2026-06-05", "Cylinders and agent charged"),
                         m("in_transit", "2026-06-24", "Dispatched, running slightly ahead of plan")]),
        dict(po_number="BUS-01", equipment_name="Busway & Switchboard Accessories", category="Electrical Distribution",
             origin="Bengaluru, India", destination="Site - Electrical Rooms", mode="road",
             current_stage="in_transit", stage_progress_pct=55,
             planned_delivery=d(2026, 7, 8), revised_delivery=None, required_on_site_date=d(2026, 7, 25),
             linked_task_wbs="EL-260",
             milestones=[m("manufacturing", "2026-06-10", "Production complete"),
                         m("in_transit", "2026-07-05", "In transit, on schedule")]),
        dict(po_number="RACK-01", equipment_name="IT Rack & Containment System", category="IT Rack",
             origin="Pune, India", destination="Site - Data Hall 1", mode="road",
             current_stage="last_mile", stage_progress_pct=85,
             planned_delivery=d(2026, 6, 25), revised_delivery=None, required_on_site_date=d(2026, 6, 28),
             linked_task_wbs="IT-500",
             milestones=[m("manufacturing", "2026-05-20", "Production complete"),
                         m("in_transit", "2026-06-18", "Dispatched from Pune"),
                         m("last_mile", "2026-06-27", "Awaiting site gate clearance slot")]),
    ]
    for s in shipments:
        milestones = s.pop("milestones")
        db.add(models.Shipment(milestones_json=json.dumps(milestones), **s))
    db.commit()


def seed_test_procedures(db):
    tests = [
        # UPS System
        ("UPS-T01", "UPS System - Level 1 Component & Functional Test", "Battery String Insulation Resistance Test",
         "IEC 62040-3", "≥ 1 MΩ at 500V DC", "MΩ", 1.0, None, 1, "pass", 1.8, "R. Menon"),
        ("UPS-T02", "UPS System - Level 1 Component & Functional Test", "Rectifier/Inverter Efficiency Test",
         "IEC 62040-3", "≥ 95% efficiency at full rated load", "%", 95, None, 2, "fail", 91.2, "R. Menon"),
        ("UPS-T03", "UPS System - Level 1 Component & Functional Test", "Static Bypass Transfer Time Test",
         "TIA-942-B", "≤ 4 ms transfer time", "ms", None, 4, 3, "not_started", None, None),
        ("UPS-T04", "UPS System - Level 1 Component & Functional Test", "Battery Autonomy Load Bank Test",
         "Uptime Institute Tier III", "≥ 15 minutes at full rated load", "min", 15, None, 4, "not_started", None, None),
        ("UPS-T05", "UPS System - Level 1 Component & Functional Test", "N+1 Module Failure Simulation",
         "Uptime Institute Tier III", "No load drop events on single module failure", "events", None, 0, 5, "not_started", None, None),
        # Generator
        ("GEN-T01", "Standby Generator System - Integrated Systems Test", "Full Load Bank Test (2-hour run)",
         "NFPA 110", "≤ 3% voltage/frequency deviation at rated load", "%", None, 3, 1, "pass", 1.4, "S. Iyer"),
        ("GEN-T02", "Standby Generator System - Integrated Systems Test", "Black Start & ATS Sequence Test",
         "NFPA 110", "Generator start + ATS transfer within 10 sec of utility loss", "sec", None, 10, 2, "pass", 8.6, "S. Iyer"),
        ("GEN-T03", "Standby Generator System - Integrated Systems Test", "Fuel System Endurance Test (72-hr capacity)",
         "Uptime Institute Tier III", "≥ 72 hours continuous run capacity on-site", "hours", 72, None, 3, "not_started", None, None),
        ("GEN-T04", "Standby Generator System - Integrated Systems Test", "Parallel Operation & Load Sharing Test (N+1)",
         "NFPA 110", "Load sharing within ±5% between units", "%", None, 5, 4, "not_started", None, None),
        # Mechanical cooling
        ("MC-T01", "Mechanical Cooling System - Integrated Systems Test", "Chiller Plant Performance Test",
         "ASHRAE 90.1", "COP ≥ 3.2 at design conditions", "COP", 3.2, None, 1, "not_started", None, None),
        ("MC-T02", "Mechanical Cooling System - Integrated Systems Test", "CRAH Airflow & Temperature Differential Test",
         "TIA-942-B", "Supply/return ΔT within 8-12°C", "°C", 8, 12, 2, "not_started", None, None),
        ("MC-T03", "Mechanical Cooling System - Integrated Systems Test", "Chilled Water Loop Pressure Test",
         "BICSI 002", "Hold ≥ 9.8 bar for 30 min", "bar", 9.8, None, 3, "not_started", None, None),
        ("MC-T04", "Mechanical Cooling System - Integrated Systems Test", "BMS Integration & Alarm Verification",
         "TIA-942-B", "100% of alarm points verified", "%", 100, None, 4, "not_started", None, None),
    ]
    for code, system, name, std, criteria, unit, mn, mx, seq, status, measured, tester in tests:
        db.add(models.TestProcedure(
            test_code=code, system=system, test_name=name, standard_ref=std, acceptance_criteria=criteria,
            unit=unit, min_acceptable=mn, max_acceptable=mx, sequence_order=seq, status=status,
            measured_value=measured, tested_by=tester, test_date=TODAY if status in ("pass", "fail") else None,
        ))
    db.commit()

    # Route the already-recorded fail through the engine too, so its
    # non-conformance + coordination-hours entries exist (idempotent on values).
    for t in db.query(models.TestProcedure).filter(models.TestProcedure.test_code == "UPS-T02").all():
        existing_nc = db.query(models.NonConformance).filter(
            models.NonConformance.title.like("%Rectifier/Inverter Efficiency%")
        ).first()
        if not existing_nc:
            db.add(models.NonConformance(
                linked_task_wbs="EL-250", source_module="commissioning",
                title="IST FAIL: Rectifier/Inverter Efficiency Test (UPS System - Level 1 Component & Functional Test)",
                description="Measured 91.2 % against acceptance criteria '≥ 95% efficiency at full rated load' (IEC 62040-3). Outside accepted range [95, None].",
                severity="critical",
            ))
            db.add(models.CoordinationLog(module="commissioning", action="Auto-generated test record for UPS-T02", hours_saved=1.0))
    db.commit()


def seed_project_documents(db):
    docs = [
        ("DOC-SPEC-ELEC-001", "specification", "Electrical", "Spec Section 26 05 00 - MV Switchgear",
         "This section governs 11kV medium-voltage switchgear for the data centre substation. Switchgear shall be "
         "metal-clad, IP4X rated, with a minimum short-circuit withstand rating of 25kA for 3 seconds per IEC 62271-200. "
         "Arc flash mitigation via arc-resistant construction is mandatory for all switchgear rooms adjacent to occupied "
         "corridors. Type tests and routine factory acceptance test (FAT) reports shall be submitted prior to shipment."),
        ("DOC-SPEC-ELEC-002", "specification", "Electrical", "Spec Section 26 33 00 - UPS Systems",
         "UPS systems serving IT load shall be modular, double-conversion topology, configured N+1 or 2N per TIA-942-B "
         "Tier III requirements. Minimum full-load efficiency is 95% per IEC 62040-3. Battery autonomy shall be a "
         "minimum of 15 minutes at full rated load, sized to bridge the gap to generator assumption of load. Static "
         "bypass transfer time shall not exceed 4 milliseconds."),
        ("DOC-SPEC-MECH-001", "specification", "Mechanical", "Spec Section 23 64 00 - Chiller Plant",
         "Centrifugal chillers shall achieve a minimum COP of 3.2 at ARI design conditions and shall be configured "
         "N+1 at plant level. Each chiller shall be equipped with variable-speed drives and BMS-integrated performance "
         "monitoring."),
        ("DOC-SPEC-MECH-002", "specification", "Mechanical", "Spec Section 23 74 00 - CRAH Units",
         "Computer room air handler (CRAH) units serving each data hall shall be configured N+1 minimum per TIA-942-B, "
         "with each unit providing 100-120 kW sensible cooling capacity. Supply/return air temperature differential "
         "shall be maintained within 8-12 degrees Celsius under design load."),
        ("DOC-SPEC-FIRE-001", "specification", "Fire Protection", "Spec Section 21 00 00 - Clean Agent Suppression",
         "Data halls and electrical rooms shall be protected by a clean agent (Novec 1230) total-flooding suppression "
         "system designed to NFPA 2001, with a design concentration of 8-10% for the Class A hazard occupancy. Agent "
         "discharge shall achieve design concentration within 10 seconds."),
        ("DOC-SUBMIT-001", "submittal", "Electrical", "Vendor Submittal - Kirloskar 2500kVA Diesel Generator Set",
         "Kirloskar Oil Engines submittal for two 2500kVA standby diesel generator sets. Integrated day tank provides "
         "48 hours of continuous run capacity at rated load. Vendor proposes a supplementary bulk fuel storage tank "
         "as an optional add-on to reach 72-hour autonomy, noting this was not included in the base tender scope and "
         "would require a variation order."),
        ("DOC-SUBMIT-002", "submittal", "Electrical", "Vendor Submittal - Eaton 9395 Modular UPS 3x500kVA",
         "Eaton Power Quality submittal for a 3x500kVA modular UPS system in N+1 configuration. Factory test data "
         "indicates 91.2% efficiency at full rated load under the current firmware revision; Eaton has committed to a "
         "firmware update targeting 96% efficiency, pending field validation post-installation."),
        ("DOC-MIN-001", "minutes", "Electrical", "MEP Coordination Workshop 12 - Meeting Minutes",
         "Workshop resolved a routing clash between UPS room cable tray and structural bracing in Data Hall 1. Action "
         "item raised on UPS battery autonomy: vendor factory test at 12 minutes is below the 15-minute spec minimum; "
         "MEP contractor to obtain a corrective proposal from Eaton within 10 working days."),
        ("DOC-MIN-002", "minutes", "Fire Protection", "Fire & Life Safety Design Review - Meeting Minutes",
         "Reviewed clean agent suppression design concentration calculations for Data Hall 1 and 2. Confirmed 9.1% "
         "design concentration meets the 8-10% specified range. No open action items on fire suppression design."),
        ("DOC-CO-001", "change_order", "Electrical", "Change Order CO-014 - Generator Yard Acoustic Enclosure Upgrade",
         "Local noise ordinance review triggered an upgrade to acoustic enclosures for both standby generators, adding "
         "an estimated 6 tonnes of enclosure material and revised foundation loading. Structural team to confirm "
         "foundation design accommodates the revised load without further variation."),
        ("DOC-CO-002", "change_order", "Mechanical", "Change Order CO-021 - CRAH Unit Capacity Upsizing",
         "IT load projections for Data Hall 1 were revised upward during design development. CRAH unit selection was "
         "upsized accordingly; current vendor submittal for CRAH-01 reflects 135 kW per unit against the original "
         "100-120 kW spec band, and redundancy configuration must be re-verified against the revised load."),
        ("DOC-SPEC-IT-001", "specification", "IT Infrastructure", "Spec Section 27 11 00 - Rack & Containment",
         "Standard IT racks shall support 8-12 kW power density with hot/cold aisle containment. Containment panels "
         "shall be fire-rated and integrated with the clean agent suppression zoning."),
        ("DOC-SPEC-STRUCT-001", "specification", "Structural", "Structural Spec - Raised Floor & Seismic Bracing",
         "Raised access floor shall support a minimum distributed live load of 12 kPa. Floor pedestals shall be "
         "seismically braced per the project's seismic design category. Floor tiles in equipment aisles shall be "
         "rated for point loads consistent with the heaviest IT rack or MEP skid to be rolled across them."),
        ("DOC-MIN-003", "minutes", "Commissioning", "Commissioning Kickoff Meeting - Minutes",
         "Agreed commissioning sequence: Level 1 component/functional testing per system, followed by Level 2 "
         "integrated systems testing (IST) across power and cooling together, then Level 3 full-load IST, then Tier "
         "III certification documentation handover. UPS and generator Level 1 testing to begin as each system reaches "
         "mechanical completion, ahead of the full IST window."),
    ]
    for code, dtype, disc, title, content in docs:
        db.add(models.ProjectDocument(doc_code=code, doc_type=dtype, discipline=disc, title=title, content=content))
    db.commit()


def seed_rfis(db):
    seed_pairs = [
        ("Generator Fuel Tank Runtime Clarification",
         "Does the 2500kVA generator's integrated fuel tank meet the 72-hour runtime requirement, or is a bulk storage tank required?",
         "Electrical", "P. Sharma (MEP Contractor)"),
        ("UPS Battery Autonomy Basis of Calculation",
         "Is UPS battery autonomy of 15 minutes calculated at full rated load or at the current provisioned IT load for Data Hall 1?",
         "Electrical", "A. Fernandes (Site Electrical Lead)"),
        ("CRAH Redundancy Configuration for Data Hall 1",
         "Following the CRAH capacity upsizing change order, what redundancy configuration is required for Data Hall 1 CRAH units?",
         "Mechanical", "N. Rao (Mechanical Contractor)"),
    ]
    for subject, question, discipline, by in seed_pairs:
        rfi_engine.submit_rfi(db, subject, question, discipline, by)


def run():
    reset_db()
    db = SessionLocal()
    try:
        print("Seeding spec clauses...")
        seed_spec_clauses(db)
        print("Seeding procurement items + running compliance agent...")
        seed_procurement_items(db)
        print("Seeding schedule tasks...")
        seed_schedule_tasks(db)
        print("Seeding shipments...")
        seed_shipments(db)
        print("Seeding commissioning test procedures...")
        seed_test_procedures(db)
        print("Seeding project document corpus...")
        seed_project_documents(db)
        print("Seeding RFIs + running RFI intelligence agent...")
        seed_rfis(db)
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    run()

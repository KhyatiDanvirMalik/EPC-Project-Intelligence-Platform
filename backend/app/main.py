from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from . import models  # noqa: F401 - ensures models are registered before create_all
from .routers import spec_compliance, schedule_risk, supply_chain, commissioning, rfi, dashboard

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="EPC Project Intelligence Platform",
    description=(
        "AI intelligence layer for data centre EPC delivery - specification & quality "
        "compliance, predictive schedule risk, supply chain visibility, commissioning QA, "
        "and RFI/knowledge retrieval, unified over a single project data model."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(spec_compliance.router)
app.include_router(schedule_risk.router)
app.include_router(supply_chain.router)
app.include_router(commissioning.router)
app.include_router(rfi.router)
app.include_router(dashboard.router)


@app.get("/")
def root():
    return {
        "platform": "EPC Project Intelligence Platform",
        "status": "online",
        "modules": [
            "spec-compliance", "schedule-risk", "supply-chain", "commissioning", "rfi", "dashboard",
        ],
        "docs": "/docs",
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}

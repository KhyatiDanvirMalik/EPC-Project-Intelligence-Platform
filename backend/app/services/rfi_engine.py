"""
Project Knowledge & RFI Intelligence Agent.

RAG-style conversational layer over the project document corpus
(specifications, submittals, meeting minutes, change orders) plus the
history of previously answered RFIs. For a new question, retrieves the
most relevant documents and prior RFIs (TF-IDF cosine similarity - swap
for a hosted embedding model at production scale without changing the
interface), then synthesizes a cited answer. Surfacing similar past RFIs
is what reduces re-work cycles per the brief.
"""
from datetime import datetime
from sqlalchemy.orm import Session
from .. import models
from .retrieval_service import build_index
from . import llm_service

TODAY = datetime(2026, 7, 10)

# Manual hours a document controller spends searching for precedent /
# relevant spec sections for one RFI (industry rule of thumb).
MANUAL_SEARCH_HOURS_PER_RFI = 1.5
AUTOMATED_SEARCH_OVERHEAD_HOURS = 0.05


def _doc_index(db: Session):
    docs = db.query(models.ProjectDocument).all()
    return build_index(docs, "id", ["title", "content"]), docs


def _rfi_index(db: Session):
    rfis = db.query(models.RFI).filter(models.RFI.status == "answered").all()
    return build_index(rfis, "id", ["subject", "question", "answer"]), rfis


def ask(db: Session, question: str, discipline: str = None, top_k: int = 4) -> dict:
    doc_idx, docs = _doc_index(db)
    doc_by_id = {d.id: d for d in docs}
    doc_hits = doc_idx.search(question, top_k=top_k)

    rfi_idx, rfis = _rfi_index(db)
    rfi_by_id = {r.id: r for r in rfis}
    rfi_hits = rfi_idx.search(question, top_k=3)

    cited_docs = [
        {"doc_code": doc_by_id[h["id"]].doc_code, "title": doc_by_id[h["id"]].title,
         "doc_type": doc_by_id[h["id"]].doc_type, "relevance": h["score"]}
        for h in doc_hits
    ]
    similar_rfis = [
        {"rfi_number": rfi_by_id[h["id"]].rfi_number, "subject": rfi_by_id[h["id"]].subject,
         "answer": rfi_by_id[h["id"]].answer, "relevance": h["score"]}
        for h in rfi_hits
    ]

    context = "\n\n".join(f"[{d['doc_code']}] {doc_by_id[h['id']].content[:600]}" for d, h in zip(cited_docs, doc_hits))
    fallback = (
        f"Based on {len(cited_docs)} matching project document(s)"
        + (f" (most relevant: {cited_docs[0]['doc_code']} - {cited_docs[0]['title']})" if cited_docs else "")
        + ". Review the linked documents for the governing requirement; no automatic synthesis available "
          "without an LLM key configured."
    )

    llm_out = llm_service.generate(
        system_prompt=(
            "You are a data centre EPC project engineer answering an RFI using only the provided "
            "project document excerpts. Cite document codes in brackets like [ELEC-SPEC-014]. If the "
            "excerpts don't fully answer the question, say what's missing. Keep it to 3-5 sentences."
        ),
        user_prompt=f"Question: {question}\n\nDocument excerpts:\n{context}",
        max_tokens=300,
        fallback=fallback,
    )

    db.add(models.CoordinationLog(
        module="rfi_intelligence",
        action=f"Automated retrieval for RFI query: {question[:60]}",
        hours_saved=round(MANUAL_SEARCH_HOURS_PER_RFI - AUTOMATED_SEARCH_OVERHEAD_HOURS, 2),
    ))
    db.commit()

    return {
        "question": question,
        "answer": llm_out["text"],
        "answer_source": llm_out["source"],
        "cited_documents": cited_docs,
        "similar_past_rfis": similar_rfis,
    }


def submit_rfi(db: Session, subject: str, question: str, discipline: str, submitted_by: str) -> dict:
    rag_result = ask(db, question, discipline)

    count = db.query(models.RFI).count()
    rfi = models.RFI(
        rfi_number=f"RFI-{1000 + count + 1}",
        subject=subject,
        question=question,
        discipline=discipline,
        submitted_by=submitted_by,
        status="answered" if rag_result["cited_documents"] else "open",
        answer=rag_result["answer"],
        cited_doc_codes=",".join(d["doc_code"] for d in rag_result["cited_documents"]),
        similar_rfi_numbers=",".join(r["rfi_number"] for r in rag_result["similar_past_rfis"]),
        answered_at=TODAY if rag_result["cited_documents"] else None,
    )
    db.add(rfi)
    db.commit()
    db.refresh(rfi)

    return {
        "rfi_number": rfi.rfi_number,
        "status": rfi.status,
        **rag_result,
    }


def list_rfis(db: Session) -> list:
    rfis = db.query(models.RFI).order_by(models.RFI.created_at.desc()).all()
    return [
        {
            "rfi_number": r.rfi_number, "subject": r.subject, "question": r.question,
            "discipline": r.discipline, "status": r.status, "answer": r.answer,
            "cited_doc_codes": r.cited_doc_codes, "similar_rfi_numbers": r.similar_rfi_numbers,
            "created_at": r.created_at.isoformat(),
        }
        for r in rfis
    ]

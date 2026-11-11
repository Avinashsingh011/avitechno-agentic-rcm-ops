from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DATABASE_PATH", str(ROOT.parent / "rcm_ops.db")))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
API_KEY = os.getenv("APP_API_KEY", "")

app = FastAPI(title="AVITECHNO Agentic RCM Ops", version="1.0.0", description="Human-approved AI workflow for RCM denial operations")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def record_audit(conn: sqlite3.Connection, case_id: str | None, actor: str, action: str, details: dict[str, Any]) -> None:
    conn.execute("INSERT INTO audit_events(case_id, actor, action, details, created_at) VALUES(?,?,?,?,?)",
                 (case_id, actor, action, json.dumps(details), now()))


def initialize() -> None:
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS cases (
          id TEXT PRIMARY KEY, claim_id TEXT NOT NULL, payer TEXT NOT NULL, denial_code TEXT NOT NULL,
          reason TEXT NOT NULL, amount REAL NOT NULL, priority TEXT NOT NULL, confidence REAL NOT NULL,
          category TEXT NOT NULL, recommendation TEXT NOT NULL, appeal_draft TEXT NOT NULL,
          status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, actor TEXT NOT NULL,
          action TEXT NOT NULL, details TEXT NOT NULL, created_at TEXT NOT NULL
        );
        """)
        if conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0] == 0:
            seed = [
              ("CLM-804219", "Northstar Health", "CO-16", "Authorization number missing from claim", 1840.00),
              ("CLM-804220", "Meridian Care", "CO-4", "Procedure code inconsistent with modifier", 625.00),
              ("CLM-804221", "Northstar Health", "CO-97", "Service included in another adjudicated service", 3110.00),
              ("CLM-804222", "Pioneer Plans", "CO-29", "Filing deadline exceeded", 450.00),
            ]
            for claim_id, payer, code, reason, amount in seed:
                case = analyze_case(claim_id, payer, code, reason, amount)
                conn.execute("""INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                  (case["id"], claim_id, payer, code, reason, amount, case["priority"], case["confidence"], case["category"],
                   case["recommendation"], case["appeal_draft"], "pending_review", now(), now()))
                record_audit(conn, case["id"], "system", "demo_case_seeded", {"category": case["category"]})


def analyze_case(claim_id: str, payer: str, denial_code: str, reason: str, amount: float) -> dict[str, Any]:
    text = f"{denial_code} {reason}".lower()
    if "authorization" in text or "co-16" in text:
        category, recommendation, confidence = "Authorization", "Check the authorization record and link the approved reference to the claim. If valid, prepare an appeal with the authorization evidence.", 0.92
    elif "modifier" in text or "co-4" in text:
        category, recommendation, confidence = "Coding", "Route to a certified coding reviewer to validate the procedure, modifier, and documentation before resubmission.", 0.88
    elif "included" in text or "co-97" in text:
        category, recommendation, confidence = "Bundling", "Compare the remittance adjustment with payer policy and clinical documentation. Escalate for coding review before appeal.", 0.83
    elif "deadline" in text or "co-29" in text:
        category, recommendation, confidence = "Timely Filing", "Verify original submission and payer receipt timestamps. Appeal only if filing evidence supports an exception.", 0.90
    else:
        category, recommendation, confidence = "Needs Review", "Gather the remittance advice, claim form, and supporting records. A human reviewer should classify the denial before action.", 0.55
    priority = "high" if amount >= 2000 or confidence < 0.7 else "normal"
    draft = (f"Subject: Request for reconsideration - claim {claim_id}\n\n"
             f"Payer: {payer}\nDenial reference: {denial_code}\n\n"
             f"Dear Claims Review Team,\n\nWe request a review of the denial for claim {claim_id}. The stated reason is: {reason}. "
             f"Our team is validating the supporting records and will attach only verified documentation relevant to this determination. "
             f"Please review the claim under the applicable payer policy and advise if additional information is required.\n\n"
             f"This draft is a starting point and must be checked against the patient record, contract, and payer rules before submission.\n\nSincerely,\nRevenue Cycle Operations")
    return {"id": str(uuid.uuid4()), "priority": priority, "confidence": confidence, "category": category,
            "recommendation": recommendation, "appeal_draft": draft}


class Intake(BaseModel):
    claim_id: str = Field(min_length=3, max_length=40)
    payer: str = Field(min_length=2, max_length=100)
    denial_code: str = Field(min_length=1, max_length=30)
    reason: str = Field(min_length=4, max_length=1000)
    amount: float = Field(gt=0, le=10000000)


class Decision(BaseModel):
    reviewer: str = Field(min_length=2, max_length=100)
    note: str = Field(default="", max_length=1000)


def authorize(x_api_key: str | None = Header(default=None)) -> None:
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Valid X-API-Key required")


@app.on_event("startup")
def startup() -> None:
    initialize()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok", "service": "agentic-rcm-ops"}


@app.get("/api/summary", dependencies=[Depends(authorize)])
def summary() -> dict[str, Any]:
    with db() as conn:
        rows = conn.execute("SELECT status, amount FROM cases").fetchall()
    return {"total": len(rows), "pending": sum(r["status"] == "pending_review" for r in rows),
            "approved": sum(r["status"] == "approved" for r in rows),
            "denied": sum(r["status"] == "rejected" for r in rows),
            "at_risk_amount": round(sum(r["amount"] for r in rows if r["status"] == "pending_review"), 2)}


@app.get("/api/cases", dependencies=[Depends(authorize)])
def list_cases(status: str | None = None) -> list[dict[str, Any]]:
    with db() as conn:
        rows = conn.execute("SELECT * FROM cases WHERE status = ? ORDER BY created_at DESC", (status,)).fetchall() if status else conn.execute("SELECT * FROM cases ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/cases/{case_id}", dependencies=[Depends(authorize)])
def get_case(case_id: str) -> dict[str, Any]:
    with db() as conn:
        row = conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Case not found")
    return dict(row)


@app.post("/api/cases/intake", dependencies=[Depends(authorize)])
def intake(payload: Intake) -> dict[str, Any]:
    result = analyze_case(payload.claim_id, payload.payer, payload.denial_code, payload.reason, payload.amount)
    with db() as conn:
        conn.execute("INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (result["id"], payload.claim_id, payload.payer, payload.denial_code, payload.reason, payload.amount,
           result["priority"], result["confidence"], result["category"], result["recommendation"], result["appeal_draft"],
           "pending_review", now(), now()))
        record_audit(conn, result["id"], "agent:triage", "case_analyzed", {"category": result["category"], "confidence": result["confidence"], "status": "pending_review"})
    return {"id": result["id"], "status": "pending_review", "category": result["category"], "confidence": result["confidence"], "recommendation": result["recommendation"], "appeal_draft": result["appeal_draft"]}


@app.post("/api/cases/{case_id}/decision", dependencies=[Depends(authorize)])
def decide(case_id: str, payload: Decision) -> dict[str, str]:
    decision = payload.note.strip().lower()
    if decision not in {"approve", "reject"}:
        raise HTTPException(status_code=400, detail="note must begin with approve or reject; use the decision endpoint body note as 'approve: ...' or 'reject: ...'")
    status = "approved" if decision.startswith("approve") else "rejected"
    with db() as conn:
        row = conn.execute("SELECT status FROM cases WHERE id=?", (case_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Case not found")
        if row["status"] != "pending_review":
            raise HTTPException(status_code=409, detail="Only pending cases can be decided")
        conn.execute("UPDATE cases SET status=?, updated_at=? WHERE id=?", (status, now(), case_id))
        record_audit(conn, case_id, payload.reviewer, "human_" + status, {"note": payload.note})
    return {"id": case_id, "status": status}


@app.post("/api/cases/{case_id}/approve", dependencies=[Depends(authorize)])
def approve(case_id: str, payload: Decision) -> dict[str, str]:
    return _set_decision(case_id, payload, "approved")


@app.post("/api/cases/{case_id}/reject", dependencies=[Depends(authorize)])
def reject(case_id: str, payload: Decision) -> dict[str, str]:
    return _set_decision(case_id, payload, "rejected")


def _set_decision(case_id: str, payload: Decision, status: str) -> dict[str, str]:
    with db() as conn:
        row = conn.execute("SELECT status FROM cases WHERE id=?", (case_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Case not found")
        if row["status"] != "pending_review":
            raise HTTPException(status_code=409, detail="Only pending cases can be decided")
        conn.execute("UPDATE cases SET status=?, updated_at=? WHERE id=?", (status, now(), case_id))
        record_audit(conn, case_id, payload.reviewer, "human_" + status, {"note": payload.note})
    return {"id": case_id, "status": status}


@app.get("/api/audit", dependencies=[Depends(authorize)])
def audit(limit: int = 100) -> list[dict[str, Any]]:
    with db() as conn:
        rows = conn.execute("SELECT * FROM audit_events ORDER BY id DESC LIMIT ?", (max(1, min(limit, 500)),)).fetchall()
    return [dict(r) for r in rows]

"""Read-only MCP companion for RCM case context and review preparation.
Run with: mcp dev mcp_server.py
This server exposes no claim submission or write tools.
"""
import json
import os
import sqlite3
from pathlib import Path
from mcp.server import MCPServer

mcp = MCPServer("AVITECHNO Agentic RCM Ops")
DB_PATH = Path(os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parent / "rcm_ops.db")))


def get_case(case_id: str) -> dict:
    if not DB_PATH.exists():
        raise ValueError("Application database is not initialized. Start the web application first.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    conn.close()
    if not row:
        raise ValueError("Case not found")
    return dict(row)


@mcp.tool()
def list_pending_cases(limit: int = 20) -> list[dict]:
    """List pending denial cases using claim identifiers and non-PHI demo fields."""
    limit = max(1, min(int(limit), 100))
    if not DB_PATH.exists():
        return []
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT id, claim_id, payer, denial_code, category, amount, priority, confidence, status FROM cases WHERE status='pending_review' ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@mcp.tool()
def prepare_case_review(case_id: str) -> str:
    """Return the recommendation and draft for a human reviewer. Does not submit or change claims."""
    case = get_case(case_id)
    return json.dumps({"claim_id": case["claim_id"], "status": case["status"], "category": case["category"],
                       "confidence": case["confidence"], "recommendation": case["recommendation"],
                       "appeal_draft": case["appeal_draft"]}, indent=2)


if __name__ == "__main__":
    mcp.run()

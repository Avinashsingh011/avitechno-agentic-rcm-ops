# Project Walkthrough

## Two-minute interview demo

**0:00–0:20 | Business problem**  
“RCM denial queues involve repeated intake, categorization, evidence gathering, drafting, and follow-up. This prototype demonstrates how to reduce manual triage while keeping financial and payer-facing decisions under reviewer control.”

**0:20–0:45 | Show the dashboard**  
Point out the queue, priority, denial category, pending review count, and illustrative amount at risk. Explain that sample data is synthetic and no real PHI should be entered.

**0:45–1:10 | Create a case**  
Add a synthetic authorization denial. Explain field validation, deterministic classification, confidence scoring, recommendation generation, and draft creation. Emphasize that the draft is an aid, not a validated appeal.

**1:10–1:35 | Review gate and audit**  
Open the case. Show the draft and recommendation. Approve or reject with a reviewer name and reason. Explain that the state change is captured in the audit table and that the application does not submit anything to a payer.

**1:35–1:50 | MCP and automation**  
Show the two read-only MCP tools and the Apps Script sample. Explain how Zapier or Make can map a trusted event into the API, while notifications contain only a case ID and reviewers take the final action.

**1:50–2:00 | What comes next**  
Describe how you would replace rules with an evaluated model: labeled set, holdout evaluation, confidence thresholds, privacy/security review, reviewer feedback, staged rollout, monitoring, and rollback.

## Architecture responsibilities

| Component | Responsibility | Control |
|---|---|---|
| Intake API | Validate and persist required fields | Pydantic validation, optional API key |
| Triage | Assign a provisional category and priority | Deterministic demo rules with confidence |
| Drafting | Prepare a template for review | No external submission |
| Reviewer UI | Record approve/reject decision | Human action required |
| Audit store | Preserve case and decision events | Actor, action, details, timestamp |
| MCP server | Expose context to MCP hosts | Read-only tool set |

## Honest scope statement

The app currently uses deterministic sample rules, local SQLite, and a shared API-key option. It does not integrate with EHR, clearinghouse, payer, production LLM, or identity provider systems. Describe it as a complete portfolio prototype and discuss these as production hardening steps rather than implying they are already implemented.

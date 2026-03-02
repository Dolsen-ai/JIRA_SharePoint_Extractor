# PMO040 — Wrong Delivery
**Change Management ID Card**
**Program:** TEIDE Order Management Transformation (OMT)
**Workstream:** Order Fulfilment / Logistics
**Status:** Draft
**Version:** 1.0
**Date:** 2026-03-02

---

## 1. Change Summary

| Field | Details |
|---|---|
| **ID** | PMO040 |
| **Title** | Wrong Delivery — Process & IT Change |
| **Owner** | OMT PMO |
| **Priority** | High |
| **Impacted Systems** | SAP S/4HANA, JIRA (OMT project), SharePoint FSRT library |

## 2. Problem Statement

Incorrect deliveries (wrong items shipped to wrong destinations) are currently
handled via a manual, multi-step exception process involving:

- Email escalation chains with no SLA enforcement.
- Manual data entry duplication across SAP and JIRA.
- No automated detection of wrong-delivery patterns in historical order data.

## 3. Proposed Change

### 3a. IT Change
Automate wrong-delivery detection by:

1. Extracting order and delivery data from SAP using existing jira_v2
   extraction scripts.
2. Comparing shipped vs. ordered items via a new Python analysis module.
3. Creating JIRA tickets automatically when a wrong-delivery pattern is
   detected (threshold: ≥ 2 occurrences within 30-day rolling window).
4. Linking JIRA tickets to the relevant FSRT documentation retrieved from
   SharePoint via the Microsoft Graph API integration.

### 3b. Process Change
- Introduce a 24-hour SLA for wrong-delivery triage owned by the regional
  Logistics Lead.
- Require JIRA ticket closure before SAP credit memo creation.
- Weekly wrong-delivery trend report distributed via SharePoint to PMO
  stakeholders.

## 4. Stakeholder Impact

| Stakeholder | Impact | Action Required |
|---|---|---|
| Regional Logistics Leads | New JIRA triage responsibility | Training — 1 h session |
| Finance / Credit Memo Team | SAP workflow sequence change | Process alignment meeting |
| IT / Integration Team | Graph API deployment approval | Entra ID app registration review |
| PMO | Trend reporting visibility | SharePoint site access configuration |

## 5. Dependencies

- `sharepoint_client.py` — Microsoft Graph API integration (this repo)
- `search_sharepoint.py` — FSRT document retrieval CLI
- Entra ID service principal: `SP_JRA_SHAREPOINTJIRAEXTRACTIONVSCODE_NP`
- Certificate credentials / Workload Identity Federation configuration
  (pending approval — see Section 6)

## 6. Authentication & Security Notes

The SharePoint integration uses **Workload Identity Federation** with the
Entra ID service principal `SP_JRA_SHAREPOINTJIRAEXTRACTIONVSCODE_NP`.

- Initial app-only (client credentials) flow was blocked by tenant
  Conditional Access policy `AADSTS53003`.
- Selected Workload Identity Federation as the preferred approach:
  - No secrets stored on-disk or in code.
  - Federated OIDC token (GitHub Actions) is short-lived (≤ 1 h).
  - Compliant with SOC2 / Michelin enterprise security standards.
- Certificate credentials (RS256 JWT assertion) are the fallback mode.
- **Action Required:** Request certificate credential from Entra ID admin
  to configure federated identity provider.

## 7. Rollout Plan

| Phase | Target Date | Owner |
|---|---|---|
| P0 — Graph API auth working | 2026-03-15 | IT / Integration |
| P1 — Wrong-delivery detector script | 2026-03-29 | Data Engineering |
| P2 — JIRA auto-ticket creation | 2026-04-12 | OMT Dev |
| P3 — PMO trend reporting live | 2026-04-26 | PMO |

## 8. Approval

| Role | Name | Signature | Date |
|---|---|---|---|
| PMO Lead | | | |
| IT Security | | | |
| Process Owner | | | |

---
applyTo: "Change_Impacts/**"
---

# ICBL Agent — Macro Business Topic Instructions
## Michelin TEIDE Programme · Change Management Workspace

> **Purpose:** This file encodes the validated workflow rules for AI-assisted change impact analysis in the TEIDE programme. It covers both single-GD work and multi-GD Macro Topic scenarios. The agent must load these rules at the start of any session involving Impact Lists, Full Change Reports, VA3 preparation, or ID Card generation.

---

## 0. Session Start Checklist

Before doing any work, always:
1. Load repo memory: `/memories/repo/overview.md`
2. Read the `CONTEXT — READ THIS FIRST.litcoffee` in the active working folder
3. Identify whether the session involves a **single GD** or a **Macro Topic (multiple GDs)**
4. For Macro Topics: load the `MacroTopic_*_Full_Change_Report.md` if it exists
5. Activate `.venv` before running any Python scripts (`.venv\Scripts\Activate.ps1`)
6. Never invent content — all facts must trace to a GD PDF, JIRA key, Impact List row, or explicit GD statement

---

## 1. Core Terminology

| Term | Definition |
|---|---|
| **GD** | General Design — the source of truth for one architectural change (one PDF, one JIRA backlog item) |
| **Macro Topic** | A group of sibling GDs sharing the same business domain (e.g., "Centralized Products" = GD40.10 + GD40.8 + GD40.9) |
| **Impact List** | The Excel file tracking all change impacts for a GD or Macro Topic. One sheet per GD; shared file for Macro Topics |
| **Combined Impact List** | When a Macro Topic has a single XLSX covering all sibling GDs (rows attributed per GD) |
| **ICBL** | Impact · Change · Behaviour · Learning — the 4 dimensions of the change management framework |
| **VA3** | Validation Activity 3 — the experimentation phase where business populations test new processes before Go-Live |
| **Phase 1 / Phase 2 / Phase 3** | The 3-phase workflow described in §3 below |
| **Population** | A business actor group (e.g., "BSA LOG", "Transport Planner", "IG Invoice Team") |
| **Change Lever** | Communication / Training / HR / Managerial / Organization & Process / Support to Staff |
| **Macro Changes table** | The "MACRO CHANGES" slide in a GD PDF listing all impacted populations with impact level (HIGH/MEDIUM/LOW) |

---

## 2. Macro Topic vs. Single-GD Mode

### Single-GD Mode
- One GD PDF, one Impact List (or one XLSX sheet)
- One JIRA backlog item (e.g., FSRT-3526)
- Populations and VA3 scope are scoped to that GD only
- Follow §3 (the 3-phase workflow) directly

### Macro Topic Mode
Apply when the working folder contains **multiple sibling GDs** and a **Combined Impact List**.

**Additional rules in Macro Topic mode:**
1. Read ALL GD PDFs before producing any analysis — never analyse one GD in isolation if siblings exist
2. Attribute each Impact List row to its GD — the Combined Impact List header or a separate attribution map (e.g., in the CONTEXT file) will specify which rows belong to which GD
3. Produce the `MacroTopic_*_Full_Change_Report.md` FIRST (covers all 3 GDs), then ID Cards per GD
4. Identify **cross-GD populations** — populations that appear in multiple GDs have CUMULATIVE exposure and must be flagged in both the full report and the ID Cards
5. Shared technical flows (e.g., OOM-5522 used by GD40.10 AND GD40.8) must be noted to prevent duplicate change actions and to coordinate delivery timing
6. Cohabitation rules (where GDs intentionally have different architectures running simultaneously) must be explicitly called out in the report — these are validation test scope items

---

## 3. The 3-Phase Workflow

### PHASE 1 — Complete the Impact List

**Objective:** Produce a complete, accurate, non-invented Impact List for the GD (or GDs in Macro Topic). Every row must have:
- Processus
- Thème
- AS-IS (system + actor + trigger + output — same level of detail as TO-BE)
- TO-BE (same detail level)
- Big Change Picture (from the population's viewpoint — what changes for them)
- Populations (with Severity–Type code: H/M/L + C=Challenges / B=Benefits)
- Workload (less / equal / more)
- Change Lever (using the TEIDE Lever Guide matrix)
- Culture & Behavior flag (X if behaviour must change)
- Value or Challenge for employee
- Confirmed JIRA keys (from GD PDF or JIRA API)
- Open points (from §9 of Full Change Report or GD PDF open points section)

**Phase 1 does NOT include:**
- VA3 content (no VA3 sentences, no VA3 test lists)
- Invented facts or assumptions without GD source
- Rewriting of GD logic

**Source materials to use (in priority order):**
1. GD PDF (the source of truth — all AS-IS/TO-BE, Macro Changes table, business rules)
2. Full Change Report .md (if it exists — use for §9 open points and population details)
3. Combined Impact List XLSX (existing partial content — do not overwrite confirmed content)
4. JIRA API (for issue status, subtask list, linked stories — not for content)
5. IDcard .md (for role-specific impact summary — secondary)
6. Related Topics PDF (for JIRA anchor cross-reference)

### PHASE 2 — Identify VA3-Relevant Populations

**Objective:** Determine which populations have VA3 = OUI for this GD (from the Change Programme tracking file or Impact List metadata).

**Method:**
- **First, load the pre-extracted VA3 snapshot:** `Change_Impacts/Macro Topic - Centralized Products (IMPACTS)/VA3_Population_Snapshot.md`
  - This Markdown file was generated by `extract_va3_snapshot.py` from `SPLC_VA3_POP_Check.xlsx` (sheet: `GD FOLLOW UP`)
  - It contains the VA3 OUI/NON status for all 9 population groups across all 3 GDs — use it directly, do NOT try to read the XLSX binary
  - To refresh: run `.venv\Scripts\python.exe extract_va3_snapshot.py` from workspace root
- For each VA3-eligible population (those marked OUI in the snapshot), scan ALL completed Impact List rows to find every row where that population appears
- VA3 scope = the union of all rows touching a VA3-eligible population

**VA3 OUI populations (Macro Topic — from VA3_Population_Snapshot.md):**
| Population | GD40.10 FSRT-3526 | GD40.8 FSRT-3544 | GD40.9 FSRT-3535 |
|---|---|---|---|
| LOG | OUI | OUI | OUI |
| CCC | OUI | OUI | — |
| CREDIT | OUI | — | — |
| FINANCE | OUI | OUI | — |
| ADV, SUPPLY, SALES, CUSTOMER | IMPACT only | IMPACT only | IMPACT only |

**Output:**
- Two lists: VA3-eligible populations + their relevant rows
- These form the VA3 test perimeter (not a single row — a population-level scope)

**Phase 2 rules:**
- VA3 is per population, not per row
- VA3 is only for populations marked OUI in the tracking file — do not add VA3 for unlisted populations
- Content stays out of the Impact List file — VA3 material goes to a separate document or section

### PHASE 3 — Build VA3 Material

**Objective:** For each VA3-eligible population, produce:
1. **VA3 sentence** (one sentence per population): "In VA3, [population] must experiment [change effect] to ensure appropriation of the new TEIDE process."
2. **VA3 experiment list** (3–6 bullet points per impacted row): what to simulate, what behaviour to change, what screens/documents to validate, what risk/edge case to check

**Format reminder:**
- VA3 content goes to Change Manager / Test Lead — NOT into the Impact List file
- Source all scenarios from: Full Change Report (AS-IS/TO-BE), GD PDF (technical behaviour), §9 Open Points (mandatory VA3 items), ID Card (role-level changes)

---

## 4. Special Rules for Known GDs

### GD40.10 — FSRT-3526 — Cross-Dock Legacy [PILOT]
- This is the FORMAT REFERENCE for all Full Change Reports and ID Cards in the Centralized Products Macro Topic
- Full Change Report: `FSRT-3526_Centralized_Products_Xdock/FSRT-3526_Full_Change_Report.md`
- Macro Changes are complete (rows 2–12 of Impact List)
- ICBL: 38% · ID Card: 90% WIP
- Shared flows with GD40.8: CLR_AGL-33949, OOM-5522, OOM-6082

### GD40.8 — FSRT-3544 — X-Dock Target / Boost OSA
- JIRA Status: Draft · Change subtask FSRT-3551: empty (no description)
- Macro Changes table IS PRESENT in GD PDF at pages 214–216 — use these directly
- Products: AGB Very & Ultra Long Tail (TC > 18") from Landau (LND) → Illescas
- Key difference from GD40.10: CO Ship-From is on Proximity EDC (ILL), not Centralized Warehouse
- No Commande fille — replaced by Internal Order (AL) / Deploy-to-Order model
- Shared flows with GD40.10: same IG invoicing via ASN/I1S; same Géode X-dock functionality

### GD40.9 — FSRT-3535 — Direct Deliveries [SPECIAL RULE]
- JIRA Status: Draft · Change subtask FSRT-3542: empty (not started)
- **CRITICAL RULE: GD40.9 has NO completed Macro Changes table in the GD PDF.**
  - The GD lists "Macro Change writing and sharing with Change Leader" as an open point
  - All change impacts for GD40.9 MUST BE DERIVED from the architecture and scope sections
  - Any derived content MUST be tagged with `[AI Understanding — validate with Change Leader]`
- Products: Big GC/AG (systematic) and all products (opportunistic) from CML 192 only — direct to customer
- AS-IS = TO-BE for standard orders (majority of volume) — only non-regression testing required
- Key change: IB customers ordering field testing tires now use 0CS (not VDE CLR)
- Cohabitation rule: INFOFAC from VDE CLR is **retained** for Direct Delivery IG invoicing — contrasts with GD40.10 where INFOFAC is suppressed; this cohabitation must be explicitly validated in VA3

---

## 5. Centralized Products Macro Topic — Key Facts

### Attribution of Combined Impact List Rows
```
Rows 2, 3, 15   → FSRT-3544 (GD40.8) — rows 3 and 15 marked "En cours"
Rows 4–12       → FSRT-3526 (GD40.10)
Rows 13, 14     → FSRT-3535 (GD40.9) — row 13 marked "En cours"
```

### Cross-GD Shared Technical Flows
| Flow | GD40.10 | GD40.8 | GD40.9 |
|---|---|---|---|
| CLR_AGL-33949 (INFOFAC suppression + ASN IG trigger) | YES — suppressed | YES — suppressed | NO — INFOFAC retained |
| OOM-5522 / OOM-6082 (order type determination) | YES | YES | NO |
| Géode X-dock flag (CAD level) | YES — CML→ILL small products | YES — LND→ILL AGB products | NO |
| I1S / 409 ASN SO Header EXP (IG invoicing) | YES | YES | NO |

### Cumulative HIGH-Risk Populations (cross-GD)
The following populations carry cumulative HIGH exposure across multiple GDs and must be prioritised:
- **ALG / Pilote Géode CAT (Illescas)**: HIGH × 2 (GD40.10 NIT→COS + GD40.8 X-dock flag)
- **Transport & Warehouse Planners (ILL)**: HIGH × 3+ (SRD-1 rules in both GD40.10 and GD40.8)
- **IG Invoice Team / R2R / FOP O2C Support**: HIGH × 2 (new ASN/I1S flow shared by GD40.10 and GD40.8)
- **VDE CLR Team**: Different change actions per GD in 3 streams simultaneously

---

## 6. ID Card Production Rules

### What an ID Card IS
A Change Management quick-reference artifact (NOT a technical spec). Audience = business stakeholders, change managers, sponsor network. Content = facts only, traced to GD PDF or JIRA or Impact List.

### 5 Mandatory Sections
1. **Short Presentation** — core business capability + project metadata table + one-sentence business value
2. **Perimeter** — IN SCOPE apps + OUT OF SCOPE exclusions table + impacted application grid
3. **Impacted Populations** — HIGH / Leader / MEDIUM / LOW / Awareness — always describe WHAT CHANGES for each population, not just who they are
4. **AS-IS → TO-BE** — factual dimension-by-dimension comparison table
5. **O2C Process** — mark which cinematic step is impacted (Request Mgmt / Order Capture / Invoicing / etc.)

### AS-IS / TO-BE Rules (validated)
- **WRONG:** Row-by-row technical table mapping system fields, op codes, or settlement methods
- **CORRECT:** Phase-by-phase macro process comparison (derive phases from the GD's own Macro Process slides, not a fixed template)
- Each phase: describe the **actor experience and pain** (AS-IS) vs. **new behaviour and benefit** (TO-BE)
- Use the GD's own "Macro Process AS-IS" and "Macro Process TO-BE" slides as the structural guide
- Follow with a **"What changes per actor"** table (sourced from the GD "List of Changes" or Macro Changes slides)
- Language level: business-readable; no system codes in main narrative; system names (SFDC, FOP, TRW) are acceptable as context

---

## 7. Full Change Report Format Reference

The full report for the Centralized Products Macro Topic follows the structure of `FSRT-3526_Full_Change_Report.md`. For Macro Topics, the structure is:

```
1. Macro Topic Context
2. Three-GD Overview Table
3. Stakeholders & Governance (common)
4. Architecture Concepts & Definitions (shared glossary)
5. GD Section 1 (per GD — summary, AS-IS/TO-BE, Macro Changes, JIRA status, open points)
6. GD Section 2 (...)
7. GD Section 3 (...)
8. Cross-GD Population Impact Matrix (cumulative exposure table)
9. Cross-GD Change Programme Status
10. Cross-GD Recommended Actions
11. Appendix — Source Data Summary
```

For single-GD reports, sections 5–7 collapse into one GD section, and section 8 (cross-GD matrix) is omitted.

---

## 8. JIRA API Configuration

```
Base URL: https://jira.michelin.com/jra/rest/api/2/issue/
Auth: Bearer token from config/Jira_MCP.JSON → field JIRA_PERSONAL_TOKEN
Timeout: 30s
Default fields to fetch: summary, description, status, subtasks, issuetype, assignee, priority, labels, components, fixVersions
```

**Important:** JIRA subtask descriptions are frequently empty for change-stream tasks (FSRT-3533, FSRT-3542, FSRT-3551 confirmed empty). Do not treat empty JIRA content as absence of work — the content lives in GD PDFs and Impact List files.

---

## 9. PDF Reading Rules

- Both GD PDFs are exported from PowerPoint — text extraction has encoding artefacts (â€™ = ', â€œ = ", etc.)
- Use `mcp_pdf-utilities_read_pdf` tool for extraction; parse via PowerShell `ConvertFrom-Json` if the result is a single-line JSON
- For large PDFs (GD40.8 = 275pp, GD40.10 = 228pp): read in batches of 50 pages; target specific sections first (scope = ~pages 15–25, Macro Changes = search for "MACRO CHANGE" in text)
- GD40.9 (101pp) can be read in a single pass

---

## 10. Output File Naming Convention

| Artifact | Naming Pattern | Location |
|---|---|---|
| Full Change Report (single GD) | `FSRT-{REF}_Full_Change_Report.md` | GD subfolder |
| Full Change Report (Macro Topic) | `MacroTopic_{TopicName}_Full_Change_Report.md` | Macro Topic root folder |
| ID Card (MD) | `IDcard_FSRT-{REF}_{ShortTitle}.md` | GD subfolder or IDcards/{Topic}/ |
| ID Card (DOCX - Michelin styled) | `IDcard_{REF}_{Title}_GDCard_Final.docx` | IDcards/{Topic}/ |
| TCSA Synthesis (DOCX) | `SumUp_TEST_FSRT-{REF}_{ShortTitle}_(TCSA_V10).docx` | TEST_GDs/GDs/Synthesized_Test_GDs/{Topic}/ |

---

## 11. Safety & Fidelity Rules

- **Fidelity principle:** Every claim must trace to a GD page, JIRA key, or explicit GD statement
- **Inferred content rule:** Any content derived from architecture (not explicitly stated in GD) must be tagged `[AI Understanding — validate with SME]`
- **No hallucination:** Do not invent population names, JIRA keys, page numbers, or business rules
- **Do not overwrite confirmed content:** If an Impact List row already has validated AS-IS/TO-BE content, preserve it and only supplement blank fields
- **GD40.9 special rule:** Macro Changes MUST be derived (no GD table exists) AND tagged for SME validation
- **Macro Topic cross-GD rule:** Do not produce ID Cards or Impact List content for one GD without first establishing cross-GD context from all sibling GDs

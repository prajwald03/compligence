# CompliSense (Compligence)

> **AI-powered regulatory compliance monitoring, RAG-based policy mapping, and redline diff analysis for Indian businesses.**
>
> CompliSense monitors government gazette notifications, filters out administrative noise using Google Gemini, retrieves relevant clauses from your uploaded internal policy PDFs via ChromaDB, generates actionable delta reports with inline redline diffs, and surfaces statutory deadlines in an industry-aware compliance calendar — all with **no login wall**.

---

## Table of Contents

- [The Problem It Solves](#the-problem-it-solves)
- [Target User](#target-user)
- [Signature Feature](#signature-feature)
- [Key Features](#key-features)
- [How It Works & Architecture](#how-it-works--architecture)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Technology Stack](#technology-stack)
- [How to Run Locally](#how-to-run-locally)
- [Demo Walkthrough](#demo-walkthrough)
- [Vibe Log](#vibe-log)
- [Security & Secrets Hygiene](#security--secrets-hygiene)
- [Current PoC Scope & Roadmap](#current-poc-scope--roadmap)

---

## The Problem It Solves

Indian organizations must stay compliant with notifications issued by dozens of regulators and ministries — including the Ministry of Labour & Employment, MCA, RBI, SEBI, CBDT, and GSTN. Whenever a new notification is published (for example, changing the quarterly overtime limit from 50 hours to 125 hours and mandating digital logging), teams manually have to:

1. **Find** the relevant notification among hundreds of daily gazette entries.
2. **Triage** whether it creates a real compliance obligation or is just administrative noise (such as a routine officer transfer).
3. **Map** the amendment to the affected sections of internal handbooks, HR policies, and SOPs.
4. **Identify** the exact clause-level gaps between old policy text and new statutory requirements.
5. **Draft** updated policy language and track effective dates before penalties apply.

**CompliSense automates this end-to-end workflow using Google Gemini + local RAG (ChromaDB + SentenceTransformers).**

---

## Target User

CompliSense is built for:

- **Primary Users:** Legal, HR, and Compliance Officers at Indian SMBs and mid-sized enterprises who manage employee handbooks, statutory registers, and regulatory filings without dedicated enterprise RegTech suites.
- **Secondary Users:**
  - **Founders & Operations Heads** seeking a quick summary of high-severity regulatory impacts and upcoming statutory deadlines.
  - **Internal Auditors & Company Secretaries** who need clause-level traceability when reviewing policy updates against government notifications.
  - **Sector-Specific Teams** across General Corporate, Manufacturing, IT & Technology, Banking & FinTech (BFSI), and Healthcare & Pharma (supported via the dynamic compliance calendar).

---

## Signature Feature

### RAG-Grounded Regulatory Redline Diff & Noise-Filtering Engine

- **What:** An automated compliance pipeline that ingests regulatory notifications, uses Gemini structured JSON extraction to discard non-actionable noise (e.g., bureaucrat transfers), retrieves semantically matching chunks from uploaded internal policy PDFs via ChromaDB, and produces both:
  1. A **status-classified Delta Impact Report** (`UPDATE_REQUIRED`, `NEW_POLICY_NEEDED`, or `NO_ACTION`) containing markdown redline diffs (old clause vs. recommended updated wording).
  2. An on-demand **Side-by-Side Amendment Comparator** where users upload any `.pdf` or `.docx` government notification and immediately see the amendment clause beside the exact policy text that must change.
- **Who:** Compliance managers, HR leads, and legal teams at Indian companies responsible for keeping internal policies aligned with evolving laws.
- **Why:** Most daily gazette publications are irrelevant noise, while manually cross-checking genuine amendments against internal documents is slow, repetitive, and error-prone. Combining LLM triage, semantic policy retrieval, and draft redlines turns hours of manual review into an instant, actionable update workflow.

---

## Key Features

The single-page web dashboard ([frontend/index.html](frontend/index.html)) runs with **zero login/signup** and is organized into four tabs:

| Tab | Capabilities |
|---|---|
| **Policy Impact Report** | Summary metric cards (Total Scanned, Updates Required, New Policies Needed, High Severity), **Run Scan Now** trigger, actionable alert feed with severity/status badges, expandable markdown redline diff reports, optional `NO_ACTION` toggle, and **PDF/DOCX Amendment Comparison** dropzone. |
| **Company Policies** | Drag-and-drop internal policy PDF upload, automatic text extraction & chunking (`pdfplumber`), persistent ChromaDB indexing, document table with clause counts, delete action (synced across SQLite and ChromaDB), and live vector chunk counter. |
| **Regulatory Sources** | Directory of Indian regulatory portals with status indicators and direct links: **e-Gazette of India** and **Ministry of Labour & Employment** (active demo sources), plus **MCA**, **RBI**, **SEBI**, and **TeamLease RegTech** (planned connectors). |
| **Compliance Calendar** | Interactive monthly calendar with **5 industry profiles** persisted in `localStorage` (`General / Corporate`, `Manufacturing`, `IT & Technology`, `Banking & FinTech (BFSI)`, `Healthcare & Pharma`), category filters (`filing`, `tax`, `audit`, `alert`), recurring statutory templates (TDS/TCS, GSTR-1, GSTR-3B, PF/ESI, Advance Tax, AOC-4, ITR-6, MGT-7, and sector-specific audits), and **automatic overlay of `effective_date` values parsed from live scanned alerts**. |

---

## How It Works & Architecture

### Pipeline Overview

```mermaid
graph LR
    A["Government Gazette / Uploaded Notice"] --> B["Gemini AI: Extract & Classify"]
    B -->|"Compliance Obligation = YES"| C["ChromaDB: Semantic RAG Search"]
    B -->|"Administrative Noise = NO"| D["Log Hash & Discard"]
    C -->|"Top Matching Policy Chunks"| E["Gemini AI: Delta Report / Comparison"]
    E --> F["SQLite Alert Store + Redline Diff UI"]
```

### System Architecture

```mermaid
flowchart TD
    UI["Frontend SPA (frontend/index.html)<br/>Alpine.js + Tailwind CSS + Marked.js"]
    API["FastAPI Backend (backend/main.py)<br/>Uvicorn on port 8000"]
    DB["SQLite via SQLAlchemy<br/>backend/data/complisense.db"]
    VDB["ChromaDB Persistent Store<br/>backend/data/chroma_db/"]
    EMB["SentenceTransformers<br/>all-MiniLM-L6-v2"]
    LLM["Google Gemini API<br/>Multi-model fallback chain"]
    PARSE["pdfplumber & python-docx"]

    UI -->|"REST /api/* calls"| API
    API --> PARSE
    API --> DB
    API --> VDB
    VDB --> EMB
    API --> LLM
```

### Gemini Multi-Model Fallback Chain

To improve reliability against rate limits or transient model errors, [backend/gemini_helper.py](backend/gemini_helper.py) tries models sequentially with a 30-second timeout per call:

1. `gemini-3.5-flash-lite`
2. `gemini-3.8-flash`
3. `gemini-3.5-flash`
4. `gemini-3.1-flash-lite`

Two generation configs are used:
- **Structured JSON output** (`temperature: 0.1`, `response_mime_type: application/json`) for amendment extraction, delta reports, and side-by-side comparisons.
- **Plain text output** (`temperature: 0.2`) helper config retained for general text generation.

### Database Schema (SQLite)

Defined in [backend/database.py](backend/database.py) (tables auto-created on startup):

- **`crawl_logs`**: Tracks scanned URLs with a unique SHA-256 `content_hash` for deduplication and `scraped_at` timestamp.
- **`policy_documents`**: Tracks uploaded internal policy filenames, indexed `clause_count`, and `uploaded_at` timestamp.
- **`alerts`**: Stores extracted regulatory fields (`authority`, `title`, `notification_no`, `category`, `effective_date`, `is_compliance_obligation`, `summary`, `obligation_impact`, `severity`), classification `status` (`UPDATE_REQUIRED` / `NEW_POLICY_NEEDED` / `NO_ACTION`), `delta_report` markdown, and `created_at`.

---

## API Reference

All endpoints are served by [backend/main.py](backend/main.py) (interactive docs available at `http://localhost:8000/docs`).

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/policies/upload` | Uploads a policy `.pdf`, extracts text with `pdfplumber`, chunks by double newline, indexes chunks in ChromaDB, and records metadata in SQLite. |
| `GET` | `/api/policies` | Lists all indexed policy documents (newest first). |
| `DELETE` | `/api/policies/{doc_id}` | Deletes a policy document from both ChromaDB and SQLite. |
| `POST` | `/api/compare_amendment` | Accepts a `.pdf` or `.docx` amendment, extracts details via Gemini, queries top 5 relevant policy chunks, and returns `{ amendment_clause, policy_update }`. |
| `POST` | `/api/crawler` | Accepts `{ url, content }`, deduplicates via SHA-256 hash, filters noise, queries top 3 policy chunks, generates a delta report, and persists alerts. |
| `POST` | `/api/scan` | Runs a simulated demo scan against two built-in gazette items (one Factories Act overtime amendment and one personnel transfer noise item). |
| `GET` | `/api/alerts` | Returns alerts (newest first). Pass `?show_zero_action=true` to include `NO_ACTION` items. |
| `GET` | `/api/metrics` | Returns dashboard counts: `total_scanned`, `updates_required`, `new_policies_needed`, `high_severity`. |
| `GET` | `/api/storage_stat` | Returns total vector chunks currently stored in ChromaDB (`{ total_chunks }`). |

Pydantic request/response models are defined in [backend/schemas.py](backend/schemas.py): `AmendmentExtraction`, `AlertResponse`, `CrawlRequest`, `PolicyDocumentResponse`, and `MetricsResponse`.

---

## Project Structure

```text
compligence/
├── backend/
│   ├── main.py                    # FastAPI app, REST endpoints, CORS, scan & RAG pipelines
│   ├── database.py                # SQLAlchemy models (CrawlLog, PolicyDocument, Alert) & SQLite setup
│   ├── schemas.py                 # Pydantic request/response schemas
│   ├── chroma_store.py            # ChromaDB persistent client + all-MiniLM-L6-v2 embeddings
│   ├── gemini_helper.py           # Google Gemini client with fallback chain & prompt functions
│   ├── start_backend.ps1          # PowerShell launcher script for uvicorn
│   ├── create_sample_pdf.py       # Generates sample_employee_handbook.pdf using ReportLab
│   ├── create_amendment_pdf.py    # Generates sample_amendment.pdf using ReportLab
│   ├── upload_sample_policy.py    # Helper upload script (note: targets /policies/upload, see below)
│   └── data/
│       ├── complisense.db         # SQLite database file (created/updated at runtime)
│       └── chroma_db/             # Persistent ChromaDB vector store
├── frontend/
│   └── index.html                 # Single-page dashboard (Tailwind CSS, Alpine.js, Marked.js)
├── .env                           # Local environment file (gitignored, never committed)
├── .gitignore                     # Ignores __pycache__, venv, .env, .env.*
├── venv/                          # Local Python virtual environment
└── README.md                      # Project documentation
```

---

## Technology Stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy, SQLite
- **AI & RAG:** Google Gemini (`google-generativeai`), ChromaDB (persistent local vector DB), SentenceTransformers (`all-MiniLM-L6-v2`)
- **Document Processing:** `pdfplumber` (PDF extraction), `python-docx` (DOCX extraction), `reportlab` (sample PDF generation)
- **Frontend:** HTML5 single-page app, Tailwind CSS (CDN), Alpine.js 3.x (CDN), Marked.js (CDN, custom redline diff renderer), Inter (Google Fonts)

---

## How to Run Locally

### Prerequisites

- Python 3.10+ (built and tested with Python 3.12)
- A Google Gemini API key

### 1. Create & Activate the Virtual Environment

From the repository root (`compligence/`):

**Windows (PowerShell):**

```powershell
# Create virtual environment (skip if venv\ already exists)
python -m venv venv

# Activate it
.\venv\Scripts\Activate.ps1

# Install backend dependencies (fresh clone)
pip install fastapi uvicorn sqlalchemy pydantic chromadb sentence-transformers pdfplumber python-docx python-multipart google-generativeai reportlab requests
```

**Windows (Command Prompt):**

```bat
python -m venv venv
venv\Scripts\activate.bat
pip install fastapi uvicorn sqlalchemy pydantic chromadb sentence-transformers pdfplumber python-docx python-multipart google-generativeai reportlab requests
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn sqlalchemy pydantic chromadb sentence-transformers pdfplumber python-docx python-multipart google-generativeai reportlab requests
```

> If PowerShell blocks script execution when running `Activate.ps1`, run: `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` once, or invoke `..\venv\Scripts\python.exe` directly without activating.

### 2. Start the Backend (Port `8000`)

Run from `backend/` because [database.py](backend/database.py) (`./data/complisense.db`) and [chroma_store.py](backend/chroma_store.py) (`./data/chroma_db`) use relative paths:

```powershell
cd backend
$env:GEMINI_API_KEY = "your-gemini-api-key"
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

*(On macOS/Linux, use `export GEMINI_API_KEY="your-gemini-api-key"` instead of `$env:GEMINI_API_KEY = ...`.)*

> **Environment variable note:** [backend/gemini_helper.py](backend/gemini_helper.py) reads `GEMINI_API_KEY` from the process environment (and does not automatically load `.env`). Ensure `GEMINI_API_KEY` is set in your terminal session — note that [backend/start_backend.ps1](backend/start_backend.ps1) and a local `.env` may reference `GOOGLE_API_KEY` instead.

Interactive API docs are available at `http://localhost:8000/docs`.

### 3. Start the Frontend (Port `8080`)

In a second terminal from the repository root (with `venv` activated, or using `python3` on macOS/Linux):

```powershell
cd frontend
python -m http.server 8080
```

### 4. Open the App

Visit `http://localhost:8080` in your browser. [frontend/index.html](frontend/index.html) connects directly to `http://localhost:8000/api/...`.

### Optional: Generate Sample Test PDFs

With the virtual environment activated:

```powershell
cd backend
python create_sample_pdf.py
python create_amendment_pdf.py
```

This generates:
- `sample_employee_handbook.pdf` — ACME Corp sample handbook with a 50-hour/quarter overtime clause and manual reception ledger requirement.
- `sample_amendment.pdf` — Sample G.S.R. 412(E) notification raising the limit to 125 hours and mandating automated digital overtime logging.

> **Upload note:** Upload `sample_employee_handbook.pdf` through the **Company Policies** tab in the UI (note that [backend/upload_sample_policy.py](backend/upload_sample_policy.py) posts to `/policies/upload` instead of `/api/policies/upload`).

---

## Demo Walkthrough

1. **Index a Policy:** Open `http://localhost:8080` → **Company Policies** tab → upload `sample_employee_handbook.pdf`. Confirm the file appears in the table and the ChromaDB chunk count increments.
2. **Run a Regulatory Scan:** Click **Run Scan Now** in the top header. The backend runs `POST /api/scan` with two gazette items:
   - *Ministry of Personnel transfer order* → classified as noise (`is_compliance_obligation: false`), logged by hash, and discarded.
   - *Ministry of Labour G.S.R. 412(E) overtime amendment* → matched against the uploaded handbook via ChromaDB RAG and converted into an alert.
3. **Review the Delta Report:** Open **Policy Impact Report** to inspect the `UPDATE_REQUIRED` / `High` severity alert, including its markdown redline diff (50 hours → 125 hours, manual ledger → automated digital logging).
4. **Compare an Amendment Document:** In the **Policy Impact Report** tab, upload `sample_amendment.pdf` (or any `.pdf`/`.docx`) to view the side-by-side comparison between the amendment clause and the required policy update.
5. **Explore the Compliance Calendar:** Open **Compliance Calendar**, switch between industry profiles (e.g., Manufacturing, IT & Technology, BFSI, Healthcare & Pharma), filter by event type (`filing`, `tax`, `audit`, `alert`), and verify that effective dates from scanned alerts appear directly on the calendar grid.

---

## Vibe Log

A concise log of how CompliSense evolved through iterative AI-assisted building and refinement:

| Stage | Focus | Outcome |
|---|---|---|
| **1. Core Backend & Storage** | FastAPI API skeleton, SQLAlchemy SQLite schema (`CrawlLog`, `PolicyDocument`, `Alert`), SHA-256 deduplication | Reliable local persistence with duplicate-scan prevention in [backend/database.py](backend/database.py) and [backend/main.py](backend/main.py). |
| **2. Local Vector RAG** | Persistent ChromaDB store with `all-MiniLM-L6-v2` embeddings and PDF chunking via `pdfplumber` | Fast, zero-external-cost semantic policy retrieval with synchronized upload/delete across SQLite and ChromaDB ([backend/chroma_store.py](backend/chroma_store.py)). |
| **3. Gemini Structured AI** | Extraction, noise filtering, delta report generation with redline diffs, and side-by-side comparison | Added strict JSON schemas and a 4-model fallback chain in [backend/gemini_helper.py](backend/gemini_helper.py) to handle model failures gracefully. |
| **4. Sample Test Assets** | Quick end-to-end demo data | Added ReportLab generators ([create_sample_pdf.py](backend/create_sample_pdf.py), [create_amendment_pdf.py](backend/create_amendment_pdf.py)) and the built-in `POST /api/scan` demo flow. |
| **5. Zero-Login Dashboard UI** | Single-file Alpine.js + Tailwind CSS + Marked.js SPA | Built glassmorphism metric cards, Policy Impact Report with custom redline diff rendering, Company Policies manager, Regulatory Sources grid, and the dynamic 5-industry Compliance Calendar with live alert date overlay ([frontend/index.html](frontend/index.html)). |
| **6. Repo Hygiene & Docs** | GitHub cleanup & submission readiness | Initial clean upload (`95e6c52`, 2026-12-19) with `.env` excluded via [.gitignore](.gitignore), followed by a full README update documenting target user, signature feature, compliance calendar, verified local run steps, and vibe log. |

> *Team tip: If your hackathon evaluates individual AI prompt transcripts, append specific prompt highlights or timestamps above before submitting.*

---

## Security & Secrets Hygiene

- `.env` and `.env.*` (except `.env.example`) are excluded in [.gitignore](.gitignore) and are **not tracked by Git**.
- No API keys are hardcoded in source files; Gemini credentials are read solely from the runtime `GEMINI_API_KEY` environment variable.
- The app intentionally has **no login wall** so evaluators can test the entire workflow immediately.

---

## Current PoC Scope & Roadmap

**Known PoC Limitations:**
- `POST /api/scan` currently processes two built-in sample gazette notifications rather than live-scraping external portals.
- [frontend/index.html](frontend/index.html) currently targets `http://localhost:8000` (configure a deployed backend URL before hosting the frontend publicly, e.g., on Vercel).
- Policy chunking uses simple double-newline splitting (`\n\n`) and PDFs must contain extractable text (scanned image PDFs need OCR).
- `backend/gemini_helper.py` currently uses `google-generativeai`, which emits a deprecation `FutureWarning` (migration to `google-genai` planned).
- `backend/start_backend.ps1` references `GOOGLE_API_KEY` instead of `GEMINI_API_KEY`, and `backend/upload_sample_policy.py` points to `/policies/upload` instead of `/api/policies/upload`.

**Next Steps:**
- Replace simulated scanning with live scheduled crawlers for e-Gazette, Ministry of Labour, MCA, RBI, and SEBI.
- Add OCR support (e.g., Tesseract / vision model) for scanned government PDFs and smarter semantic/clause-aware chunking.
- Migrate `gemini_helper.py` to the `google-genai` SDK and load `.env` automatically with `python-dotenv`.
- Make the frontend API base URL configurable via environment/config for one-click Vercel + cloud backend deployment.

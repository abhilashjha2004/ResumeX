# ResumeX — AI-Powered Resume Screening System

ResumeX is a practical, full-stack AI Resume Screening System built with **Python**, **FastAPI**, **Scikit-learn**, **SQLAlchemy**, and a clean **Bootstrap 5** web interface. It enables recruiters to upload multiple PDF or DOCX resumes, compare them against a target job description using Natural Language Processing (NLP), inspect matching and missing technical skills, and rank candidates automatically.

- **Live Production App:** https://resumex-orcin.vercel.app
- **Interactive API Docs:** https://resumex-orcin.vercel.app/api/docs
- **GitHub Repository:** https://github.com/abhilashjha2004/ResumeX

---

## Features

- **Recruitment Dashboard**
  - View total resumes screened, total unique candidates, average matching score, and shortlisted candidates (`>= 75%`).
  - Browse recent screening activity and top-matching candidates.
- **Multi-Resume Screening**
  - Enter a Job Title and Job Description (or reuse a previously saved job posting).
  - Upload single or multiple `.pdf` and `.docx` resumes via drag-and-drop or file picker with upload progress feedback.
  - Strict validation rejects unsupported file types, empty files, unreadable/scanned PDFs, and files larger than 4 MB.
- **Automated Information Extraction**
  - Extracts plain text from PDF (`pypdf`) and DOCX (`python-docx`, including tables) resumes.
  - Parses candidate name, email address, and phone number.
- **NLP Matching & Skill Gap Analysis**
  - Computes matching percentages using **TF-IDF Vectorization** and **Cosine Similarity**.
  - Identifies **matching skills**, **missing skills**, skills found in the resume, and skills required by the job.
  - Assigns clear recommendation tiers:
    - **75–100%**: Strong Match
    - **50–74%**: Moderate Match
    - **Below 50%**: Low Match
- **Candidate Ranking & Detailed View**
  - Filter screening results by job posting, recommendation tier, or search query, and sort by matching score or date.
  - Inspect full candidate details, score progress bar, skill breakdown, and extracted resume text.
  - Delete individual screening results cleanly.

---

## Technology Stack

- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Bootstrap 5, Bootstrap Icons
- **AI / NLP:** Scikit-learn (`TfidfVectorizer`, `cosine_similarity`)
- **Resume Processing:** `pypdf`, `python-docx`
- **Database:** SQLite (local development) / PostgreSQL via `DATABASE_URL` (production), SQLAlchemy ORM
- **Deployment:** Vercel Python Serverless Functions + GitHub

---

## Project Structure

```text
ResumeX/
├── api/
│   └── index.py              # Vercel Python serverless entry point
├── backend/
│   ├── __init__.py
│   ├── main.py               # FastAPI application setup & static mount
│   ├── database.py           # SQLAlchemy engine & session setup
│   ├── models.py             # Candidate, JobDescription, ScreeningResult tables
│   ├── schemas.py            # Pydantic request/response schemas
│   ├── resume_parser.py      # PDF/DOCX validation, text & contact extraction
│   ├── screening.py          # TF-IDF cosine similarity & skill dictionary engine
│   ├── requirements.txt
│   └── api/
│       ├── __init__.py
│       ├── serializers.py    # ORM-to-schema serialization helpers
│       ├── jobs.py           # /api/jobs endpoints
│       ├── screening.py      # /api/screen-resumes endpoint
│       └── results.py        # /api/dashboard & /api/results endpoints
├── frontend/
│   ├── index.html            # Recruitment Dashboard
│   ├── screening.html        # Resume Upload & Screening Form
│   ├── results.html          # Ranked Screening Results Table
│   ├── candidate.html        # Candidate Details & Extracted Text
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
├── tests/
│   └── test_app.py           # Automated API & workflow test suite
├── .env.example
├── .gitignore
├── .python-version           # Pins Python 3.12 runtime for Vercel
├── requirements.txt
├── vercel.json
└── README.md
```

---

## Installation & Running Locally

### 1. Clone the repository

```bash
git clone https://github.com/abhilashjha2004/ResumeX.git
cd ResumeX
```

### 2. Create and activate a virtual environment

```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the application

```bash
python -m uvicorn backend.main:app --reload
```

Open your browser and visit:
- **Application UI:** `http://127.0.0.1:8000`
- **Interactive API Docs (Swagger):** `http://127.0.0.1:8000/api/docs`

On first run, SQLAlchemy automatically creates `resumex.db` in the project root with `candidates`, `job_descriptions`, and `screening_results` tables.

---

## How the AI Matching Algorithm Works

ResumeX implements a transparent, deterministic NLP pipeline without external paid APIs:

1. **Text Extraction:** Raw text is extracted from each uploaded PDF (`pypdf`) or DOCX (`python-docx`) file.
2. **Preprocessing:** Both the job description and extracted resume text are normalized (lowercased and whitespace-collapsed) while keeping technical symbols such as `c++`, `c#`, `node.js`, and `tf-idf` intact.
3. **TF-IDF Vectorization:** Scikit-learn's `TfidfVectorizer` converts `[job_description, resume_text]` into numerical vectors using unigrams and bigrams (`ngram_range=(1, 2)`) while filtering common English stop words.
4. **Cosine Similarity:** `cosine_similarity` measures the angle between the job description vector and the resume vector, producing a similarity score between `0.0` and `1.0`.
5. **Percentage & Tiering:** The cosine similarity is scaled to `0–100%` (`round(similarity * 100, 2)`) and mapped to:
   - `>= 75%` → **Strong Match**
   - `50% – 74.99%` → **Moderate Match**
   - `< 50%` → **Low Match**
6. **Skill Extraction & Gap Comparison:** A predefined dictionary (`SKILL_SYNONYMS` in `backend/screening.py`) matches canonical technical skills and common aliases (e.g., `sklearn` → `Scikit-learn`, `postgres` → `PostgreSQL`) using boundary-aware regular expressions. Comparing `required_skills` against `resume_skills` produces **Matching Skills** and **Missing Skills**.

### Example

- **Job Description:** `Python, SQL, FastAPI, Machine Learning, Pandas`
- **Candidate Resume:** `Python, SQL, Pandas, HTML, CSS`
- **Output:**
  - **Matching Skills:** `Python, SQL, Pandas`
  - **Missing Skills:** `FastAPI, Machine Learning`
  - **Matching Percentage:** Calculated automatically from TF-IDF cosine similarity
  - **Recommendation:** Assigned automatically based on the percentage threshold

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check and database connectivity status |
| `GET` | `/api/dashboard` | Summary statistics, recent activity, and top candidates |
| `POST` | `/api/jobs` | Create a new job description |
| `GET` | `/api/jobs` | List saved job descriptions |
| `POST` | `/api/screen-resumes` | Upload PDF/DOCX resumes (`multipart/form-data`) and run NLP screening |
| `GET` | `/api/results` | List screening results (supports `job_id`, `recommendation`, `search`, `sort_by`) |
| `GET` | `/api/results/{id}` | Retrieve full candidate details, skill breakdown, and extracted text |
| `DELETE` | `/api/results/{id}` | Delete a screening result |

---

## Vercel Deployment Steps

ResumeX is configured for Vercel's native FastAPI runtime via `api/index.py`, `vercel.json`, and `.python-version`:
- `api/index.py` exports the FastAPI `app` from `backend/main.py`.
- FastAPI serves both all `/api/*` endpoints and the static frontend files (`frontend/`) via `StaticFiles`, which Vercel optimizes at build time.
- `.python-version` pins Python `3.12` on Vercel, and `vercel.json` configures `maxDuration` and `excludeFiles` for `api/index.py`.

### Important Note on Database Persistence on Vercel

Vercel serverless functions run on an **ephemeral, read-only deployment filesystem** (only `/tmp` is writable, and `/tmp` resets across cold starts or deployments).
- If `DATABASE_URL` is **not** configured, ResumeX automatically falls back to `/tmp/resumex.db` on Vercel for quick demos/testing, meaning uploaded screening data will not persist permanently.
- For **persistent production storage**, connect a managed PostgreSQL database (such as **Neon** or **Supabase** from the Vercel Marketplace) and set the `DATABASE_URL` environment variable in Vercel.

### Steps to Deploy

1. Push this repository to **GitHub**.
2. Go to [Vercel](https://vercel.com/) and click **Add New Project**, then import your GitHub repository.
3. Keep the root directory as `.` (Vercel detects `vercel.json`, `requirements.txt`, and `api/index.py` automatically).
4. *(Recommended for production)* Add `DATABASE_URL` in **Project Settings → Environment Variables** (e.g., `postgresql://...`).
5. Click **Deploy**.
6. Once deployed, verify `/api/health` returns `{"status": "ok", ...}` and open the app root URL.

---

## Running Tests

Run the automated test suite locally using `pytest`:

```bash
python -m pytest -v
```

---

## Limitations

1. **Keyword / Lexical Matching (No Deep Semantics):** TF-IDF relies on exact term and bigram overlap. Synonyms or differently phrased concepts not present in the skill dictionary (e.g., *"built predictive models"* vs *"Machine Learning"*) may receive a lower TF-IDF score.
2. **Sensitivity to Resume Length & Formatting:** Long resumes containing extensive non-technical text (addresses, coursework descriptions, hobbies) can dilute cosine similarity compared to concise, keyword-focused resumes.
3. **Fixed Technical Skills Dictionary:** Skill extraction only detects skills defined in `SKILL_SYNONYMS` inside `backend/screening.py`. Domain-specific or newly emerging tools must be added to that dictionary to be tracked.
4. **No OCR for Scanned PDFs:** `pypdf` extracts embedded text layers only. Image-only or scanned PDFs without selectable text are rejected.
5. **Heuristic Contact Parsing:** Candidate name, email, and phone extraction uses top-line heuristics and regular expressions, which may fall back to filename-derived names or `"Not provided"` on unconventional resume layouts.
6. **Vercel Payload & Storage Constraints:** Vercel Functions cap individual HTTP request payloads at 4.5 MB, and persistent data in production requires setting `DATABASE_URL` to an external database.

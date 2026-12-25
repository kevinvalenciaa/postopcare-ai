# PostOpCare AI

> A prototype that uses an AI model to draft post-operative recovery handouts for patients.

**No medical sources are loaded yet.** The model writes from general knowledge, nothing checks the text, and no clinician reviews it. Every handout says "Draft. Written without sources. Not reviewed." Where this page mentions evidence, citations, hybrid search or a link for every handout, it describes the plan, not what runs today.

PostOpCare AI helps clinicians produce trustworthy after-surgery instructions for their patients. A clinician picks a procedure, the system retrieves relevant evidence from PubMed and clinical guidelines, and a large language model writes a six-section recovery guide at a 6th to 8th grade reading level. Every claim is backed by an inline citation, and every handout gets a shareable public link plus a printable QR code that the front desk can hand to the patient on the way out.

The goal is discharge paperwork that patients can read and will keep.

## Highlights

- **Retrieval-augmented generation** over a curated corpus of PubMed abstracts and society guidelines, with BM25 and dense-vector hybrid search.
- **Patient page.** A published guide opens at `/h/{slug}`: advice for the day, whom to call, the full guide, and a printout with a QR code. A generated handout is an unreviewed draft, so it has no patient link. No screen publishes guides yet.
- **Ten procedures** in the picker, across Orthopedic, General Surgery, OB/GYN, and Emergency Medicine.
- **Five written sections:** Overview, Pain Management, Wound Care, Warning Signs, and Follow-Up Care. A sixth prompt, Activity Restrictions, is skipped because it needs a value the code doesn't supply.

## How it works

```
Clinician picks procedure
         │
         ▼
┌──────────────────────┐
│  Next.js front-end   │
│  (App Router, React) │
└──────────┬───────────┘
           │
           │ POST /api/generate-handout
           ▼
┌──────────────────────┐    prompt + context  ┌────────────────────┐
│  FastAPI RAG service │ ───────────────────▶ │  OpenAI (GPT-4o)   │
└──────────┬───────────┘                      └─────────┬──────────┘
           │                section text                │
           │ ◀──────────────────────────────────────────┘
           ▼ persists Handout and Sections
┌──────────────────────┐
│  SQLite (SQLAlchemy) │
└──────────┬───────────┘
           │
           ▼
   Draft on the clinician's screen, with no patient link
```

The ingestion side (under `src/backend/ingestion/`) handles PubMed scraping, guideline scraping, and PDF text extraction. Documents are chunked, embedded, and indexed. At request time, `core/rag_pipeline.py` runs the hybrid search, formats a numbered context block, fills in a prompt template from `src/backend/prompts/`, and asks the LLM for a single section. The API endpoint generates all six sections, persists everything, and returns the patient-facing payload.

Not connected yet: nothing in this repository loads documents into the search index, so a fresh setup always searches an empty one. No code calls `core/hybrid_search.py`, `core/citation_verifier.py`, `core/citation_formatter.py` or `core/readability.py`.

## Tech stack

**Frontend**
- Next.js 16 (App Router) and React 19
- TypeScript, Tailwind CSS v4, Radix UI primitives, shadcn/ui, lucide-react
- Server-rendered patient pages

**Backend**
- FastAPI and Pydantic v2
- SQLAlchemy 2.0 with SQLite for guides and drafts
- Pinecone for vector search, or an in-memory index when no key is set
- OpenAI client for embeddings and generation
- PyMuPDF and pdfplumber for PDF text extraction, in a stand-alone script
- `qrcode` for the code on the printed guide, `nanoid` for slugs

## Getting started

### Prerequisites

- Node.js 20+ and npm
- Python 3.11+
- An OpenAI API key
- Optionally, a Pinecone API key
- Optionally, an NCBI API key to lift PubMed rate limits from 3 to 10 req/sec

### 1. Clone and install

```bash
git clone https://github.com/kevinvalenciaa/postopcare-ai.git
cd postopcare-ai
npm install
```

### 2. Configure environment

Copy the backend env template and fill in real values:

```bash
cp src/backend/.env.example src/backend/.env
```

The backend reads these variables:

| Variable | Required | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | yes | Embeddings and section generation |
| `PINECONE_API_KEY` | no | Vector store auth. Without it, the API uses an in-memory index |
| `PINECONE_INDEX_NAME` | no | Defaults to `postopcare-rag`. Created if missing |
| `DATABASE_URL` | no | Defaults to `sqlite:///./postopcare.db` |
| `PUBLIC_BASE_URL` | no | Used to build the patient link on the printed guide and its QR code. Defaults to `http://localhost:3000` |
| `PUBMED_API_KEY` | no | Higher PubMed rate limit |

The frontend reads `NEXT_PUBLIC_API_URL`, which defaults to `http://localhost:8000`.

### 3. Run the backend

```bash
cd src/backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

The API will be live at `http://localhost:8000`. Hit `GET /api/health` to confirm.

### 4. Seed procedures and ingest evidence

From `src/backend` with the venv active:

```bash
python -m db.seed_procedures
python -m ingestion.pubmed_scraper --procedure total-knee-replacement
```

The scrapers populate Pinecone and the local SQLite database so the RAG pipeline has something to retrieve.

### 5. Run the frontend

In a second terminal, from the repo root:

```bash
npm run dev
```

Open `http://localhost:3000`, pick a procedure, and click Generate.

## API reference

All endpoints are JSON unless noted.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Shows that the API is running. |
| `GET` | `/api/procedures` | List procedures grouped by specialty. |
| `POST` | `/api/generate-section` | Generate a single section for a procedure. |
| `POST` | `/api/generate-handout` | Generate a draft handout, persist it, and return it. |
| `GET` | `/api/patient-guides/{slug}` | What a patient link shows: a published guide, or whom to call if it was withdrawn. |

## Project structure

```
postopcare-ai/
├── src/
│   ├── app/                       Next.js App Router
│   │   ├── page.tsx               Clinician workspace
│   │   └── h/[slug]/              Patient page and printout
│   ├── components/                React components (handout display, citations, etc.)
│   ├── data/                      Procedure catalog
│   ├── lib/                       Frontend utilities
│   ├── types/                     Shared TS types
│   └── backend/
│       ├── api/main.py            FastAPI composition root
│       ├── api/patient_guides.py  What a patient link shows
│       ├── core/                  Model client, RAG pipeline, prompt loading
│       ├── db/                    SQLAlchemy models and seed scripts
│       ├── ingestion/             PubMed, guideline, and PDF ingestion jobs
│       ├── prompts/               Section prompt templates
│       └── tests/                 Backend test suite
├── public/                        Static assets
└── package.json
```

## Design choices worth noting

- **Slugs are short and hard to guess.** Patient links use 12 random letters and digits. There is no login, so anyone with the link can open the guide.
- **The frontend and backend are separate.** The Next.js app talks to FastAPI over JSON. The API accepts browser calls from port 3000 on the same machine only.

## Roadmap

- Optional translation pass (Spanish first) once the English pipeline is stable
- Clinician edit-and-republish flow with version history
- Procedure-specific evidence freshness checks and re-ingestion jobs
- Optional Postgres deployment recipe for production use

## License

This project is released under the MIT License. See [LICENSE](LICENSE) for details.

The patient advice in [`src/backend/ingestion/source_packets/`](src/backend/ingestion/source_packets/) belongs to its publishers and keeps their terms.

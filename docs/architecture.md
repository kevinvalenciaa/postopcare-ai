# Architecture

## Tech stack

**Frontend**
- Next.js 16 (App Router) and React 19
- TypeScript, Tailwind CSS v4, shadcn/ui, lucide-react
- Server-rendered patient page

**Backend**
- FastAPI and Pydantic v2
- SQLAlchemy 2.0 with SQLite for guides, and Alembic for migrations
- OpenAI client to recognize and sort a pasted sheet, to draft from published pages and to check a guide
- `qrcode` for the code on the printed guide, `nanoid` for slugs

## Project structure

```
postopcare-ai/
├── src/
│   ├── app/                       Next.js App Router
│   │   ├── page.tsx               Start page
│   │   ├── guides/new/            Source page
│   │   ├── guides/[id]/review/    Review page
│   │   ├── guides/[id]/fit/       Fit an approved guide to one patient
│   │   ├── guides/[id]/hand-over/ Print it, show its QR code or copy its link
│   │   ├── h/[slug]/              Patient page and printout
│   │   └── how-we-tested/         What was tested, and what was missed
│   ├── components/
│   │   ├── clinic/start/          Start page
│   │   ├── clinic/source/         Source page
│   │   ├── clinic/review/         Review page
│   │   ├── clinic/copy/           Fitting a guide and handing it over
│   │   ├── clinic/guided/         The bar that leads through the sample sheet
│   │   ├── clinic/tested/         The page "How we tested"
│   │   ├── patient/               Patient page and printout
│   │   └── ui/                    Shared buttons and cards
│   ├── data/testResults.json      What that page shows, written by a command
│   ├── lib/                       Frontend utilities
│   ├── types/                     Shared TS types
│   └── backend/
│       ├── api/main.py            FastAPI composition root
│       ├── api/request_queue.py   Lets in as many requests at once as it can work on
│       ├── api/whole_requests.py  Reads all of a request before it gets in line
│       ├── api/guides.py          Makes a guide from a sheet, a draft or the sample
│       ├── api/reviews.py         Review page and approval
│       ├── api/patient_guides.py  What a patient link shows
│       ├── api/patient_copies.py  Fits an approved guide to one patient
│       ├── api/live_ai.py         Keeps the public demo within its daily limit
│       ├── api/surgeries.py       List of surgeries, the search in it, and the pages on each
│       ├── core/                  Model client, patient details, wording rules
│       │   ├── sheets/            Recognizes a pasted sheet and sorts it into lines
│       │   ├── drafting/          Drafts a guide from published pages
│       │   ├── surgeries/         The one list of surgeries, and how a name is found
│       │   ├── review/            Changes, decisions and what is left to settle
│       │   ├── ai_check/          Lets a model compare the lines with what they are based on
│       │   └── checks/            Rules that find gaps in a guide before approval, without AI
│       ├── db/                    SQLAlchemy models and migrations
│       ├── demo/                  The sample sheet and the three example guides
│       ├── ingestion/             Licensed source packets, sheet and draft importers, PubMed search
│       ├── prompts/               What the model is told for each of its tasks
│       └── tests/                 Backend test suite, and in evals/ the tests with real models
├── e2e/                           Browser tests
├── docs/                          How each part works
└── package.json
```

## Design choices worth noting

- **Addresses are hard to guess.** Patient links and review pages use 12 random letters and digits. Only the three example guides have fixed addresses, and nobody can change them. There is no login, so anyone with the address can open the page. The browser that made a guide lists it on the start page. Any other needs the address.
- **Each answer about a guide shows one state of it.** The API reads the guide in one transaction. So what someone else saves in the meantime is in all of the answer or in none of it.
- **When many people come at once, they wait in a queue.** The API works on 40 requests at a time, one for each of its threads and database connections. The others wait for up to 7 seconds. After that, they get a 503, and the page asks them to try again. Without the queue, 60 requests at once could block each other until some failed. A request gets in line once all of it has arrived, so a phone that loses its connection takes no place. The health check never waits.
- **The public demo counts before it asks.** A live guide is stored in a short transaction of its own, before the model gets the request. So neither requests at the same moment nor a crash can go over the daily limit.
- **The frontend and backend are separate.** The Next.js app talks to FastAPI over JSON. The API accepts browser calls from port 3000 on the same machine only, and in the public demo also from the address in `PUBLIC_BASE_URL`.
- **The rules run once for each state of a guide.** They take the longest of all that a click on the review page needs, so the API keeps what they found for the last few states, in memory only. They read a copy of the guide's rows, and a result is found again by everything in that copy, the day and the published pages. A rule that reads anything else fails, so an old result can't be shown for a guide that has changed. See [`kept_checks.py`](../src/backend/core/review/kept_checks.py).

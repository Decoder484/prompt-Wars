# EventForge AI — Agent Trio Event Planner

EventForge AI turns an event brief into a structured run-of-show, INR budget, readiness checklist and risk register. Three specialist roles collaborate: **Mastermind** decomposes the brief, **Workhorse** creates the plan, and **Devil's Advocate** audits it. Deterministic Python checks independently verify budget arithmetic and schedule overlaps.

> EventForge is a planning assistant. It does not obtain permits, confirm vendors, guarantee safety, or replace venue/legal/professional review. Verify all real-world requirements with the relevant authorities and providers.

## Features

- Responsive studio interface with dark/light themes.
- Gemini-powered planning when `GEMINI_API_KEY` is configured.
- Offline demo mode without an API key.
- Live Server-Sent Events (SSE) agent activity at `/plan/stream`.
- Independent budget-total and schedule-overlap checks.
- Schedule, budget, checklist and risk/mitigation outputs.
- What-if refinement endpoint at `/refine/stream` (live Gemini required for meaningful AI changes).
- Interactive checklist, priority filters and custom tasks.
- Markdown, CSV, JSON and print/PDF export.
- Health endpoint and automated tests.

## Project structure

```text
Promptwarss/
├── app.py
├── agents.py
├── requirements.txt
├── Dockerfile
├── .env.example
├── .gitignore
├── README.md
├── static/
│   ├── index.html
│   ├── styles.css
│   └── app.js
└── tests/
    └── test_agents.py
```

## Run locally (Windows PowerShell)\n\nOpen a terminal in the `Promptwarss` project folder (the folder containing `app.py` and `requirements.txt`). If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate the environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Optional live Gemini mode:

```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
$env:GEMINI_MODEL="gemini-2.5-flash"
```

If no key is set, the application runs in **Demo Mode** with deterministic sample data. This is useful for rehearsals and judging when connectivity or API quota is unavailable. Demo mode does not call Gemini and its sample plan should be treated as an illustrative template, not a personalized AI result.

Start the app:

```powershell
uvicorn app:app --reload --port 8000
```

Open http://127.0.0.1:8000 and API docs at http://127.0.0.1:8000/docs.

## Test

```powershell
python -m unittest discover -s tests -v
```

Tests cover homepage/health endpoints, demo planning, budget totals, schedule overlap detection and request validation. Live Gemini calls are not part of the automated test suite; test those separately with your own key.

## Docker

```bash
docker build -t eventforge-ai .
docker run --rm -p 8080:8080 -e GEMINI_API_KEY="YOUR_GEMINI_API_KEY" eventforge-ai
```

Then open http://127.0.0.1:8080.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Web application |
| GET | `/health` | Service and API-key status (does not reveal the key) |
| POST | `/plan` | Synchronous plan generation |
| POST | `/plan/stream` | Live SSE planning events |
| POST | `/refine` | Synchronous plan refinement |
| POST | `/refine/stream` | Live SSE refinement events |

Optional request header: `X-Gemini-Api-Key`. Prefer a server-side environment variable in deployments. Never commit real API keys or `.env` files to GitHub. If a key has ever been committed publicly, revoke it in Google AI Studio and create a replacement.

## Suggested judging/demo flow (2–3 minutes)

1. Explain the problem: event plans can contain budget arithmetic mistakes, overlapping sessions and overlooked logistics.
2. Show the three agent roles and enter a realistic college event brief.
3. Launch the plan and point out the live activity stream.
4. Demonstrate the budget total and schedule checks. Explain that these are deterministic checks separate from the language model.
5. Mark checklist tasks complete and add one custom task.
6. Try a what-if request in live mode, then export Markdown/CSV/JSON or print to PDF.
7. Mention limitations honestly: demo mode is sample data; venue capacity, permits, vendor quotes, medical coverage and safety plans must be confirmed by humans.

## Before public deployment

- Configure `GEMINI_API_KEY` as a secret in the hosting provider; do not place it in frontend JavaScript.
- Set request limits, authentication/rate limiting and logging appropriate to your deployment.
- Review Gemini API quotas, billing and data handling.
- Test with representative event sizes and edge cases.
- Obtain human review of safety, legal, accessibility and financial assumptions.

# EventTrio Studio — The Agent Trio (AI Event Planner)

Built for **PromptWars x Syntax Squad (Hack2skill)** — *Problem Statement: The Agent Trio (AI Event Planner)*.

> **Live Deployed URL:** `https://your-deployed-app-url.example.com` *(Replace with your live URL after deploying via Docker/Render/Railway)*

---

## What It Solves

Planning an event manually—whether a family birthday, a college fest, or a corporate launch—often leads to overspending, back-to-back timing clashes, or forgotten logistics. A single AI pass can draft a list quickly, but it often misses its own mistakes.

**EventTrio Studio** puts **three specialized AI agents** to work as a collaborative team—and adapts the **entire website interface, tone, and planning priorities** to match the user:

1. **🏡 Family Event Mode** — Warm, comforting, jargon-free guidance with elder/kid comfort checks and relaxed breathing room.
2. **⚡ College Fest Mode** — Youth-trendy, high-energy campus planning with stage soundchecks, dual-lane QR check-in, and 360 reel-booth zones.
3. **💼 Business Event Mode** — Executive, ROI-focused runbooks with AV redundancy checks, check-in throughput math, and a protected 10% PMO contingency reserve.

---

## How the Agent Trio Works

1. **🧠 Mastermind (Strategist & Task Assigner)**
   Breaks the user's event type, date, budget, and guest count into structured planning tracks and assigns execution tasks to Workhorse.
2. **⚙️ Workhorse (Builder — Draft v1)**
   Produces an initial schedule, budget split, and checklist.
3. **😈 Devil's Advocate (Auditor & Risk Critic)**
   Audits Draft v1 against real constraints (0% contingency reserve, zero-minute transition clashes, high guest count queue bottlenecks, tight per-guest budget, or short lead time) and **sends specific fixes back to Workhorse**.
4. **⚙️ Workhorse (Revision v2) → 😈 Final Sign-Off**
   Rebuilds the timeline with soundcheck/changeover buffers, carves out a protected 10% contingency reserve, prioritizes urgent tasks, and earns Devil's Advocate approval.

Users can also chat directly with the Trio (**Ask the Agent Trio**) to adjust music/DJ blocks, dietary constraints, rain backups, or budget targets in real time.

---

## Repository Structure

```text
├── app.py              # Flask backend + 3-agent orchestration & /api/plan, /api/refine
├── index.html          # Adaptive persona UI (Family / College / Business) + SVG budget chart
├── Dockerfile          # Production container using Gunicorn
├── requirements.txt    # Python dependencies (Flask, gunicorn)
├── .gitignore          # Excludes local caches and .env secrets
└── README.md           # Documentation & key prompts
```

---

## Key Prompts Used

### 1. Adaptive Persona System Prompts (Built into `app.py` & viewable in-app)

- **Family Mode — Mastermind:**
  > *"You are Mastermind, a warm and thoughtful family event strategist. Break the celebration into clear, easy-to-follow tracks so any family member feels confident and relaxed. Assign concrete sub-tasks for Venue & Comfort, Food & Dietary Care, Activities & Memories, and Day-of Coordination."*
- **College Mode — Workhorse:**
  > *"You are Workhorse, a fast-moving fest coordinator. Turn every task into a tight run-of-show with tech soundchecks, a student-budget-smart cost split, and a crew checklist with clear team leads."*
- **Business Mode — Devil's Advocate:**
  > *"You are Devil's Advocate, a strict corporate risk & PMO reviewer. Flag missing AV backup/rehearsal time, insufficient registration throughput, unallocated contingency funds, or unrealistic per-attendee catering allocations."*

### 2. Build & Architecture Prompts Used During Development

1. **System & UX Prompt:** *"Design an adaptive AI Event Planner web app where the intro screen lets users choose Family Event, College Fest, or Business Event—transforming both the visual theme and the AI Trio's tone—while executing Mastermind -> Workhorse -> Devil's Advocate -> Revision Loop."*
2. **Audit Loop Prompt:** *"Ensure Devil's Advocate inspects real user parameters (budget per guest, guest crowd size, lead-time days, and zero-buffer transitions), flags concrete risks, and verifies Workhorse's revised 100%-balanced budget and clash-free schedule."*

---

## How to Run Locally

```bash
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000` in your browser.

### Optional: Enable Live Gemini LLM Mode

The app runs **100% out-of-the-box** using its built-in Smart Trio Engine. To also enable live Gemini orchestration, set an environment variable (never commit keys to GitHub):

```bash
export GEMINI_API_KEY="your-key-here"
python app.py
```

---

## Run with Docker

```bash
docker build -t eventtrio-studio .
docker run -p 5000:5000 eventtrio-studio
```

Then visit `http://localhost:5000`.

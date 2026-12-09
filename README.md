# InterviewMate AI

<div align="center">

![InterviewMate AI Banner](frontend/public/favicon.svg)

### **Practice. Understand. Answer Better.**

A full-stack, privacy-first AI interview coaching platform engineered for preparation, deep comprehension, and structured reflection.

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19.0-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-6.1-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

[**Explore on GitHub**](https://github.com/vishal6387447174-oss/InterviewMate-AI) • [**Report Bug**](https://github.com/vishal6387447174-oss/InterviewMate-AI/issues) • [**Request Feature**](https://github.com/vishal6387447174-oss/InterviewMate-AI/issues)

</div>

---

## 📌 Table of Contents

- [Overview](#-overview)
- [The Problem We Solve](#-the-problem-we-solve)
- [Key Features](#-key-features)
- [How It Works & Architecture](#-how-it-works--architecture)
- [Curriculum & Question Bank](#-curriculum--question-bank)
- [Technology Stack](#-technology-stack)
- [Repository Structure](#-repository-structure)
- [Quick Start Guide](#-quick-start-guide)
  - [Automated Setup (Windows)](#automated-setup-windows)
  - [Manual Setup (Cross-Platform)](#manual-setup-cross-platform)
- [Configuration & Environment Variables](#-configuration--environment-variables)
  - [AI Providers (Optional)](#ai-providers-optional)
- [API Reference](#-api-reference)
- [Testing & Quality Assurance](#-testing--quality-assurance)
- [Privacy, Ethics & Security](#-privacy-ethics--security)
- [Contributing & License](#-contributing--license)
- [Author](#-author)

---

## 📖 Overview

**InterviewMate AI** is designed for genuine interview growth. Unlike question-dump portals that encourage rote memorization, InterviewMate simulates authentic, conversational practice. It asks questions one at a time, listens via the browser Web Speech API (or accepts typed input), evaluates the substance of each response against transparent rubrics, creates grounded follow-up challenges, offers progressive hints, and generates comprehensive coaching reports with actionable 7-day roadmaps.

> **Important Coaching Principle:**
> InterviewMate AI is intended strictly for pre-interview training and post-interview reflection. It is **not** a covert live-interview prompter or cheating aid. Its readiness score is a **coaching progress indicator**, not a deterministic hiring prediction.

---

## 💡 The Problem We Solve

1. **Rote Memorization vs. Real Articulation:** Most candidates know concepts in theory but struggle to articulate trade-offs, personal contributions, and structured answers (STAR method) under pressure.
2. **API Fragility & Costs:** Typical AI tools break when remote LLM APIs encounter rate limits, network outages, or expired keys. InterviewMate bundles an **authored 531-question curriculum** and an **offline rubric engine** that works 100% locally with zero external credentials.
3. **Privacy Concerns:** Interviewees hesitate to upload sensitive resumes or speech data to third-party cloud servers. InterviewMate processes audio directly in the client browser and retains resumes only in memory for temporary sessions unless explicitly saved.

---

## ✨ Key Features

### 🎯 5 Dedicated Interview Modes
- **HR & Behavioral:** Motivation, strengths, interpersonal conflict resolution, failure ownership, and future goals.
- **Technical Deep-Dive:** Core computer science and software development topics tailored across Beginner, Intermediate, and Advanced difficulty tiers.
- **Coding & Algorithms:** Problem-solving logic, algorithmic trade-offs, invariant explanations, time/space complexity, and edge-case handling.
- **Resume Deep-Dive:** Fully grounded questions generated strictly from your uploaded PDF resume (skills, projects, and work experience).
- **Full Mock Interview:** A comprehensive multi-round simulation combining introductions, project breakdowns, technical inquiries, and situational questions.

### 🧠 Adaptive Coaching & Progressive Hints
- **"Help Me Understand":** Explains the underlying intent of a question (what the interviewer is testing) and suggests a structured framework (STAR, Problem-Solution-Result, etc.).
- **3-Tier Progressive Hints:**
  - *Level 1 (Direction):* Conceptual nudge to spark thought.
  - *Level 2 (Key Concepts):* Highlighted terms and connections.
  - *Level 3 (Explanation):* In-depth explanation revealed only as a last resort.
- **Dynamic Follow-Ups:** Generates context-aware follow-up questions probing claims made in your answer (e.g., asking how you measured latency improvements or managed team conflicts).
- **Instant Retry & Comparison:** Practice mode lets you retry an answer immediately and visualizes the delta across communication, technical depth, clarity, and relevance.

### 🎙️ Speech Recognition & Voice Narration
- In-browser **SpeechRecognition** with active visual waveform states (*Listening*, *Thinking*, *Speaking*, *Ready*).
- Spoken questions using `SpeechSynthesis` with replay, toggle, and volume control.
- Seamless fallback to keyboard input if microphone access is denied or unavailable.

### 📄 Safe Resume Analysis
- Text-based PDF extraction via `pypdf`.
- Explicit user consent controls: temporary in-memory mode (auto-purged after 24 hours / server restart) vs. saved account mode.
- Strict anti-hallucination boundary: question prompts reference **only** extracted resume facts.

### 📊 Reports & 7-Day Improvement Roadmaps
- Detailed per-question feedback breakdowns: *What worked well* and *What to improve next*.
- Radar metrics evaluating **Technical Accuracy**, **Relevance**, **Clarity**, **Structure**, **Completeness**, and **Communication**.
- Tailored 7-day daily action plan addressing identified weaker dimensions.
- Persistent performance trend charts via Recharts.

---

## 🏗️ How It Works & Architecture

```mermaid
flowchart TD
    subgraph Client ["Frontend (React 19 + TypeScript + Vite)"]
        UI[User Interface & Dashboard]
        Speech[Web Speech API: STT / TTS]
        Router[React Router & AppContext]
    end

    subgraph Server ["Backend (FastAPI + SQLAlchemy 2.0)"]
        Auth[Auth & Session Engine (scrypt)]
        Engine[Interview & Facade Engine]
        Bank[(Local 531-Question Bank)]
        Evaluator[Hybrid Evaluator]
        PDF[Resume Parser (pypdf)]
    end

    subgraph Evaluation ["Evaluation & Coaching Engine"]
        OfflineRubric[Local Rubric & Keyword Analyzer]
        OptionalAI[Remote / Local LLM Provider: OpenAI / Gemini / Ollama]
    end

    UI --> Router
    Router --> Speech
    UI <-->|HTTP / JSON with HttpOnly Cookie| Server
    Engine --> Bank
    Engine --> PDF
    Engine --> Evaluator
    Evaluator --> OfflineRubric
    Evaluator -.->|If configured| OptionalAI
```

---

## 📚 Curriculum & Question Bank

The local question bank (`backend/data/questions.json`) includes **531 authored curriculum questions** and drill variations across **14 core technical topics**:

| Domain | Topics Covered | Difficulties |
| :--- | :--- | :--- |
| **Languages & Fundamentals** | C, C++, Python, Java, JavaScript | Beginner, Intermediate, Advanced |
| **Core Computer Science** | OOP, Data Structures & Algorithms (DSA), Operating Systems (OS), Computer Networks (CN), DBMS | Beginner, Intermediate, Advanced |
| **Modern Development** | Web Development, React, SQL, AI/ML Concepts | Beginner, Intermediate, Advanced |
| **Interpersonal & Experiential** | HR / Behavioral, Real-World Projects, Resume Drill-Downs | Beginner, Intermediate, Advanced |

---

## 💻 Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend Framework** | [React 19](https://react.dev/), [TypeScript 5.7](https://www.typescriptlang.org/), [Vite 6](https://vitejs.dev/) |
| **UI & Styling** | [Tailwind CSS](https://tailwindcss.com/), [Framer Motion 12](https://www.framer.com/motion/), [Lucide React](https://lucide.dev/) |
| **Data Visualization** | [Recharts 2.15](https://recharts.org/) |
| **Backend Framework** | [Python 3.12](https://www.python.org/), [FastAPI](https://fastapi.tiangolo.com/), [Uvicorn](https://www.uvicorn.org/) |
| **Data Validation & ORM** | [Pydantic v2](https://docs.pydantic.dev/), [SQLAlchemy 2.0](https://www.sqlalchemy.org/) |
| **Database** | SQLite (Default, zero configuration) / PostgreSQL ready |
| **Audio & Speech** | Browser Web Speech API (`SpeechRecognition`, `SpeechSynthesisUtterance`) |
| **Document Processing**| [pypdf](https://pypdf.readthedocs.io/) (clean text and section extraction) |
| **Testing** | [pytest](https://docs.pytest.org/), [httpx](https://www.python-httpx.org/) |

---

## 📁 Repository Structure

```text
InterviewMate-AI/
├── api/
│   └── index.py            # Vercel serverless FastAPI entrypoint
├── backend/
│   ├── ai/                 # Evaluation rubrics, LLM provider adapters, hints, follow-ups
│   ├── api/                # FastAPI routes (auth, interview, resume, settings, progress)
│   ├── data/               # Bundled questions.json (531 authored questions)
│   ├── database/           # SQLAlchemy database setup, models, and schemas
│   ├── interview/          # Core interview engine, scoring, seed generator, bank loader
│   ├── resume/             # PDF parser and skill/experience extractor
│   ├── speech/             # Voice capability helpers
│   ├── tests/              # Comprehensive pytest test suite
│   ├── config.py           # Application settings and environment variables
│   ├── domain.py           # Pydantic schemas crossing service boundaries
│   ├── main.py             # FastAPI entry point & CORS configuration
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── public/             # Static assets (favicons, manifest)
│   ├── src/
│   │   ├── components/     # Reusable UI widgets and charts (ScoreChart, Modal, etc.)
│   │   ├── context/        # React context (Auth, theme, user state)
│   │   ├── hooks/          # Custom hooks (useSpeech, useResource)
│   │   ├── layouts/        # AppLayout and responsive navigation
│   │   ├── pages/          # Landing, Auth, Dashboard, Live, Report, Setup, Resume, etc.
│   │   ├── services/       # Typed API client wrapper
│   │   ├── main.tsx        # React entrypoint
│   │   ├── styles.css      # Design tokens, themes, and Tailwind styles
│   │   └── types.ts        # Shared TypeScript interfaces
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── scripts/
│   └── start.ps1           # Automated initialization & health-probe script
├── .env.example            # Environment template
├── .gitignore
├── requirements.txt        # Root Python dependencies for Vercel
├── start.bat               # Windows one-click launcher
├── vercel.json             # Vercel build & SPA/API rewrite config
└── README.md
```

---

## 🚀 Quick Start Guide

### Prerequisites
- **Python**: `3.11` or newer (`3.12` recommended)
- **Node.js**: `20.19+` or `22.12+` and `npm`
- Modern browser (Google Chrome, Microsoft Edge, Brave, or Safari)

---

### Automated Setup (Windows)

Simply double-click `start.bat` or run:

```powershell
.\start.bat
```

What the script handles automatically:
1. Creates the Python virtual environment (`.venv`).
2. Installs backend dependencies (`pip install -r backend/requirements.txt`).
3. Installs frontend packages (`npm install`).
4. Generates `.env` from `.env.example` if not present.
5. Launches backend on `127.0.0.1:8000` and frontend on `127.0.0.1:5173`.
6. Probes server health and opens your default browser automatically.

To launch with existing dependencies without re-opening the browser:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/start.ps1 -SkipInstall -NoBrowser
```

---

### Manual Setup (Cross-Platform)

#### 1. Backend Setup
```bash
# Clone the repository
git clone https://github.com/vishal6387447174-oss/InterviewMate-AI.git
cd InterviewMate-AI

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# (Optional) Rebuild / Seed the question bank
python -m backend.interview.seed_questions

# Copy environment variables
cp .env.example .env

# Run FastAPI backend server
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

#### 2. Frontend Setup
In a new terminal window:
```bash
cd frontend

# Install node dependencies
npm install

# Start Vite dev server
npm run dev
```

Visit **[http://127.0.0.1:5173](http://127.0.0.1:5173)** in your browser.  
Interactive Swagger API documentation is available at **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)**.

---

## ☁️ Deploy on Vercel (Frontend + Backend)

This repository is pre-configured to deploy **both** the React/Vite frontend (`frontend/dist`) and the FastAPI backend (`api/index.py`) as a single Vercel project using `vercel.json`:

1. Go to the [Vercel Dashboard](https://vercel.com/new) and import `vishal6387447174-oss/InterviewMate-AI`.
2. Leave **Root Directory** as `./` (`vercel.json` builds `frontend/` and routes `/api/*` to `api/index.py`).
3. *(Recommended for persistent accounts & history)* Install **Neon** (or another PostgreSQL provider) from the Vercel Marketplace and connect it to your project so `DATABASE_URL` / `POSTGRES_URL` is injected automatically. Without a Postgres connection string, Vercel falls back to ephemeral `/tmp/interviewmate.db` SQLite storage.
4. *(Optional)* Run `python -m backend.database.init_db` locally against `.env.local` (pulled via `vercel env pull .env.local --yes`) to verify table initialization and check `/api/health`.
5. *(Optional)* Add `AI_PROVIDER`, `AI_API_KEY`, and `AI_MODEL` if you want LLM-enriched evaluation instead of the default `offline` rubric.
6. Click **Deploy**.

---

## ⚙️ Configuration & Environment Variables

Copy `.env.example` to `.env`:

```ini
# Application configuration
DATABASE_URL=sqlite:///./interviewmate.db
COOKIE_SECURE=false
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ENABLE_VOICE=true
SAVE_TRANSCRIPTS=false

# AI Provider (offline by default - no API key required)
AI_PROVIDER=offline
AI_API_KEY=
AI_MODEL=
AI_BASE_URL=
AI_TIMEOUT_SECONDS=20
```

### AI Providers (Optional)

InterviewMate AI works out-of-the-box offline. If you wish to enrich feedback with an external LLM:

#### OpenAI
```ini
AI_PROVIDER=openai
AI_API_KEY=sk-...
AI_MODEL=gpt-4o-mini
AI_BASE_URL=https://api.openai.com/v1
```

#### Google Gemini
```ini
AI_PROVIDER=gemini
AI_API_KEY=AIzaSy...
AI_MODEL=gemini-2.0-flash
AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta
```

#### Local LLM (Ollama / vLLM / LocalAI)
```ini
AI_PROVIDER=local
AI_MODEL=llama3.2
AI_BASE_URL=http://localhost:11434/v1
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Create a new user profile |
| `POST` | `/api/auth/login` | Authenticate and receive HttpOnly cookie |
| `POST` | `/api/auth/demo` | Instant zero-setup demo login |
| `POST` | `/api/auth/logout` | Terminate session |
| `GET` | `/api/config` | Retrieve supported roles, topics, and difficulties |
| `GET` | `/api/dashboard` | Aggregated user metrics, readiness, and recent sessions |
| `POST` | `/api/interview/create` | Instantiate a new interview session |
| `GET` | `/api/interview/{id}` | Retrieve session state & current question |
| `POST` | `/api/interview/{id}/answer` | Submit typed or spoken answer for evaluation |
| `POST` | `/api/interview/{id}/retry` | Submit an improved retry for score comparison |
| `POST` | `/api/interview/{id}/skip` | Skip current question |
| `POST` | `/api/interview/{id}/hint` | Request next level progressive hint (1-3) |
| `GET` | `/api/interview/{id}/understand` | Retrieve testing objectives and answer framework |
| `POST` | `/api/interview/{id}/finish` | Finalize session and trigger report generation |
| `GET` | `/api/interview/{id}/report` | Retrieve comprehensive coaching report & 7-day plan |
| `POST` | `/api/resume/upload` | Upload PDF resume for section/skill extraction |
| `GET` | `/api/resume` | List parsed resumes |
| `GET` | `/api/progress` | Performance metrics over time and radar chart data |
| `GET` | `/api/history` | Historical interviews with filters |
| `GET` | `/api/questions/saved` | List bookmarked practice questions |
| `POST` | `/api/questions/save` | Bookmark question to collection |

---

## 🧪 Testing & Quality Assurance

### Run Backend Tests
From the root directory:
```bash
python -m pytest backend/tests -v
```
*Tests cover end-to-end interview lifecycle, authorization isolation, rubric validation, prompt injection safeguards, and topic coverage.*

### Build Frontend for Production
```bash
npm --prefix frontend run build
```
*Runs `tsc -b` type checking followed by Vite production bundling.*

---

## 🛡️ Privacy, Ethics & Security

- **Strict User Scoping:** Every interview session, resume extract, report, and bookmark is isolated to the authenticated user ID.
- **Secure Authentication:** Password hashing utilizes Python's built-in `hashlib.scrypt` with cryptographic salts; session tokens are random 256-bit keys served exclusively via HttpOnly cookies.
- **Zero Audio Storage:** Microphone audio is converted into text directly within the user's browser via the native Web Speech API. Audio streams are **never** recorded or stored on the server.
- **Fairness & Focus:** Evaluation focuses purely on communication structure, clarity, and concept coverage. The platform does not analyze video feeds, facial expressions, accents, or background environments.

---

## 🤝 Contributing

Contributions, feedback, and suggestions are welcome!
1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more information.

---

## 👤 Author

**Vishal Maurya**
- GitHub: [@vishal6387447174-oss](https://github.com/vishal6387447174-oss)
- Project Repository: [InterviewMate-AI](https://github.com/vishal6387447174-oss/InterviewMate-AI)

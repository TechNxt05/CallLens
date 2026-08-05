# 🎙️ CallLens — CS Conversation & STT Evaluation Platform
### Full-Stack Open-Source Stack: Next.js (TypeScript) + FastAPI + MongoDB Atlas + RAG Engine

CallLens is an enterprise-grade Customer Service Call Quality Scoring, PII Redaction, Customer Interaction History Tracking, RAG Analytics Chatbot, and Multi-Engine STT Benchmarking platform.

---

## 🏗️ Deployment Architecture (Vercel + Render + MongoDB Atlas)

```
                       ┌─────────────────────────┐
                       │   Vercel Cloud (Web)    │
                       │ Next.js 14+ TypeScript  │
                       └────────────┬────────────┘
                                    │ NEXT_PUBLIC_API_URL
                                    ▼
                       ┌─────────────────────────┐
                       │  Render Cloud (Backend) │
                       │ FastAPI + PyMongo + RAG │
                       └────────────┬────────────┘
                                    │
                         ┌──────────┴──────────┐
                         ▼                     ▼
                [MongoDB Atlas]          [Groq / Gemini]
```

---

## 🚀 Quick Deployment Guide

### 1. Backend Deployment on Render
1. Create a new **Web Service** on [Render](https://render.com).
2. Connect your GitHub repository.
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
5. Set Environment Variables on Render:
   - `GROQ_API_KEY`: Key from Groq Console (`llama-3.3-70b-versatile`)
   - `GEMINI_API_KEY`: Key from Google AI Studio (`gemini-2.0-flash`)
   - `MONGODB_URI`: Connection string from MongoDB Atlas
   - `HF_TOKEN`: HuggingFace token for `pyannote/speaker-diarization-3.1`

### 2. Frontend Deployment on Vercel
1. Import your GitHub repository to [Vercel](https://vercel.com).
2. Root Directory: `web`
3. Framework Preset: **Next.js**
4. Environment Variables:
   - `NEXT_PUBLIC_API_URL`: Your deployed Render API URL (e.g. `https://calllens-api.onrender.com`)

---

## 💻 Local Development Setup

### Backend (FastAPI):
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start FastAPI server
uvicorn backend.main:app --reload --port 8000
```

### Frontend (Next.js TypeScript):
```bash
# 1. Navigate to web directory
cd web

# 2. Install Node.js packages
npm install

# 3. Start Next.js development server
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 🛠️ Feature Modules

1. **📊 Conversation Evaluation Dashboard (`/`)**:
   - Audio upload (.wav / .mp3) or text transcript ingestion.
   - PII Redaction Pass (Masks Credit Cards, OTPs, Phones, Emails, SSNs).
   - Multi-Provider LLM Judge (`Groq`, `Gemini`, `Ollama`).
   - Interactive role-tagged transcript and weighted scorecards.

2. **👤 Customer Call History Inspector (`/history`)**:
   - Customer profile search by Phone, Name, or Order ID.
   - Call-by-call timeline and historical satisfaction tracking.

3. **💬 RAG Call Intelligence Chatbot (`/chat`)**:
   - Semantic Vector Search (`BAAI/bge-small-en-v1.5`) & LLM RAG Synthesis.
   - Natural language queries over calls with clickable source call citations.

4. **📋 Custom QA Rubric Builder (`/rubrics`)**:
   - Dynamic weight sliders with 100% total weight validation.
   - Domain-specific custom metric creation.

5. **⚡ Multi-Engine STT Benchmarking (`/benchmark`)**:
   - Compare `faster-whisper` and `whisper.cpp` engines across WER, CER, RTF, and Semantic Similarity.

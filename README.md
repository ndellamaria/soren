# Soren

Interactive storytelling app for learning the history of philosophy with AI agents.

- `backend/`: FastAPI API that runs narrator + character agents (`Sophie`, `Alberto`) with dynamic philosopher interjections.
- `frontend/`: React app where the learner chooses story directions, asks custom questions, views scene images, and browses a quote book.

## Quick Start

### 1) Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Backend URL: `http://localhost:8000`

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173`

## Story API

- `POST /api/story/start`
  - body: `{ "theme": "...", "era": "...", "learner_age": 14 }`
  - returns scene, image URL, transcript, choices, featured quote, and session id.
- `POST /api/story/step`
  - body: `{ "session_id": "...", "choice": "...", "user_input": "..." }`
  - advances dialogue with unscripted turns and possible guest philosopher interjection.
- `GET /api/story/{session_id}`
  - returns current state of the running session.
- `GET /api/quotes`
  - returns the quote book entries.

## Notes

- Set `OPENAI_API_KEY` in `backend/.env` for full AI-agent mode and OpenAI image generation.
- Optional: set `OPENAI_MODEL` and `OPENAI_IMAGE_MODEL`.
- If AI/image calls fail or key is missing, backend falls back to local deterministic dialogue and generated SVG scene images so the app remains usable.

# Backend (FastAPI)

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

## Endpoints

- `GET /` health message
- `GET /api/quotes` quote book entries
- `POST /api/story/start` create a new interactive story session
- `POST /api/story/step` advance one story step using a choice or user question
- `GET /api/story/{session_id}` get current session state

## Environment

- `OPENAI_API_KEY`: enables AI-agent mode and OpenAI image generation
- `OPENAI_MODEL`: optional, defaults to `gpt-4`
- `OPENAI_IMAGE_MODEL`: optional, defaults to `gpt-image-1`

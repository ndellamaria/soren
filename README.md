# Soren

Based on the Father of Existentialism, Søren Kierkegaard.

Full-stack application with Python (FastAPI) backend and React frontend.

## Project Structure

```
soren/
├── backend/          # FastAPI Python backend
│   ├── main.py      # Main application file
│   └── requirements.txt
├── frontend/         # React + Vite frontend
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

## Quick Start

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the server:
```bash
uvicorn main:app --reload --port 8000
```

API will be available at `http://localhost:8000`

Interactive API docs at `http://localhost:8000/docs`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Run the development server:
```bash
npm run dev
```

App will be available at `http://localhost:5173`

## Development

- Backend runs on port 8000
- Frontend runs on port 5173
- Frontend proxy is configured to forward `/api` requests to the backend
- CORS is configured for local development

## Next Steps

- Add database integration (SQLAlchemy, PostgreSQL)
- Implement authentication
- Add more API endpoints
- Enhance the UI with a component library
- Add testing (pytest for backend, Vitest for frontend)

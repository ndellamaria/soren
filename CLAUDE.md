This repository builds an interactive philosophy storytelling app inspired by Sophie's World.

Current architecture:
* `backend/main.py` provides a FastAPI API that runs narrator + character agents (`Sophie`, `Alberto`) with optional guest philosopher interjections.
* `frontend/` provides the learner UI for story setup, branching choices, custom questions, scene images, and a quote book.
* The backend can run in AI mode (OpenAI key configured) or deterministic fallback mode.

Focus areas:
* Keep story quality and learner readability high for a teen audience.
* Ensure fallback behavior remains robust when external model calls fail.
* Improve observability around model/image call failures and story turn progression.

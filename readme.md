# FastAPI Auth + Posts Backend

This is a FastAPI backend equivalent of your original Express.js app with JWT authentication, SQLite persistence, and role-based access control.

## 🧰 Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # or manually create one
uvicorn app.main:app --reload

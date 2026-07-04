# A-Share Stock Monitor

Web application for monitoring A-share stock changes, visualizing quote/history data, and creating rule-based trading assistance alerts.

## Stack

- Backend: FastAPI, SQLite, AKShare
- Frontend: React, Vite, TypeScript, Recharts

## Run

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open http://127.0.0.1:5173.

## Notes

This app is for analysis assistance only and does not provide investment advice or trading execution.

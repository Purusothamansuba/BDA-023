# Installation Guide — BDA-023

## Prerequisites
- **Python**: 3.10+ (Anaconda or venv)
- **Node.js**: 18+ and `npm`

## 1. Python Environment
```bash
pip install -r requirements.txt
```

## 2. Backend Startup
From the repository root:
```bash
uvicorn main:app --reload --app-dir main/app/backend --port 8000
```
Verify at `http://127.0.0.1:8000/api/health`.

## 3. Frontend Setup & Startup
```bash
cd main/app/frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## 4. Production Build
```bash
cd main/app/frontend
npm run build
```

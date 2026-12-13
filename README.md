# BDA Project

## Run Commands

### Backend (FastAPI + Uvicorn)

```bash
pip3 install -r requiements.txt
uvicorn main:app --app-dir main/app/backend --host 0.0.0.0 --port 8000 --reload
```

### Frontend (Vite + React)

```bash
cd main/app/frontend
npm install
npm run dev
```

## Docker

Build and run locally:

```bash
docker build -t bda-app .
docker run -p 8000:8000 bda-app
```

### Docker Repository

- Docker Hub / Registry: `<your-docker-repo-link>`

Pull and run from the repository:

```bash
docker pull <your-docker-repo-link>
docker run -p 8000:8000 <your-docker-repo-link>
```

# Web Application Architecture — BDA-023

```mermaid
flowchart LR
    A[React + Vite Frontend :5173] -->|/api/* proxy| B[FastAPI Backend :8000]
    B --> C[Parquet / CSV / GeoJSON in main/]
```

- **Frontend**: `main/app/frontend/` (React 18, Vite 6, Tailwind CSS 4, Recharts, React-Leaflet)
- **Backend**: `main/app/backend/main.py` (FastAPI, Uvicorn, Pandas)

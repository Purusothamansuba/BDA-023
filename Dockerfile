# Stage 1: Frontend build
FROM node:22-alpine AS frontend

WORKDIR /app/main/app/frontend

COPY main/app/frontend/package*.json ./
RUN npm ci

COPY main/app/frontend/ ./
RUN npm run build


# Stage 2: Application runtime
FROM python:3.12-slim

WORKDIR /app

COPY requiements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY main/ ./main/

COPY --from=frontend /app/main/app/frontend/dist ./main/app/frontend/dist

EXPOSE 8000

CMD ["uvicorn", "main:app", "--app-dir", "main/app/backend", "--host", "0.0.0.0", "--port", "8000"]
# CMIS Frontend

Simple React + Vite console for the Conversational Memory Intelligence System.

## Prerequisites

- Node.js 18+
- CMIS API running on `http://127.0.0.1:8000` (see `implementation/README.md`)
- Postgres running via Docker

## Setup

```bash
cd frontend
npm install
```

## Run (development)

In one terminal, start the API:

```bash
cd implementation
pip install -e ".[dev,api]"
python scripts/serve_api.py
```

In another terminal, start the UI:

```bash
cd frontend
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

The Vite dev server proxies `/api` and `/health` to the FastAPI backend.

## Features

- Set tenant/user scope
- Paste Bearer JWT (M6) or use `CMIS_AUTH_DISABLED=1` legacy mode
- Admit new memories (with rejection feedback)
- Build ranked context for a query
- List active memories
- GDPR hard-delete memories

## Build for production

```bash
npm run build
npm run preview
```

Serve the `dist/` folder behind your API host or configure `CMIS_CORS_ORIGINS` on the API for your deployment origin.

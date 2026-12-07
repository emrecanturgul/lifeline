# lifeline frontend

next.js + tailwind. talks only to the fastapi backend through `/api` (proxied in `next.config.ts`).

```bash
# backend (repo root). LLM_PROVIDER=fake works without an api key
uv run fastapi dev

# frontend
cd frontend && npm install && npm run dev   # http://localhost:3000
```

`BACKEND_URL` overrides the backend address (default `http://127.0.0.1:8000`).

Deployed on Vercel (project `lifeline-web`, root directory `frontend`). Every push to `main` that touches `frontend/` redeploys it.

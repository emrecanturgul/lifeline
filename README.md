# lifeline

A story-driven English speaking game for Turkish learners, with a hidden curriculum.

You build your own life (city, job, home, interests), then live it chapter by chapter, talking to characters in English. Behind the scenes every message is analysed: which language patterns you used, which mistakes you made. The story is written to make you use the patterns you are weak at, and characters correct you implicitly, the way people do in real conversations.

**Status:** demo MVP (B1, 5 chapters, 14 patterns).

## How it works

```
browser (next.js) ──/api──▶ fastapi ──▶ llm gateway ──▶ claude
                              │            ├─ character reply  (strong model) ┐ in parallel
                              │            └─ sentence analysis (cheap model) ┘
                              ▼
                     supabase postgres: profiles · chapters · scenes · messages
                                        message_analyses · pattern_mastery
```

- **Dressing:** each chapter is a life-independent skeleton (target patterns, beats, one choice point). The llm dresses it for the learner's own life as a structured output.
- **Scene engine:** a small pure state machine moves through beats, forces the choice before the ending and always ends within a turn limit.
- **Analysis:** every learner message gets a structured analysis (patterns used, correct or not, error types common for Turkish speakers). It runs in parallel with the character's reply, so it never adds latency.
- **Pattern map:** per-pattern mastery with a Laplace-smoothed score.
- **Cost awareness:** every llm call's tokens and USD cost are stored per message. A dev cost guard routes everything to the cheapest model.
- **Evals:** a labelled golden set measures the analyser (pattern precision/recall, error-type precision/recall).

## Stack

FastAPI · SQLAlchemy 2 (async) · Alembic · Supabase Postgres · Anthropic Claude · Next.js · Tailwind · pytest · ruff · GitHub Actions

## Run it

```bash
cp .env.example .env              # fill in supabase values
uv sync
uv run alembic upgrade head
uv run python -m app.scripts.seed # 14 patterns, 5 chapters
uv run fastapi dev                # http://127.0.0.1:8000/docs

cd frontend && npm install && npm run dev   # http://localhost:3000
```

No API key yet? Set `LLM_PROVIDER=fake` in `.env`: the whole game runs offline with canned replies and a regex analyser.

```bash
uv run pytest                                 # tests (no db, no llm)
uv run python -m evals.run_evals --limit 5    # analyser eval
uv run python -m app.scripts.llm_smoke        # first real llm call
uv run python -m app.scripts.verify_demo --yes # full real-llm demo check, one report
```

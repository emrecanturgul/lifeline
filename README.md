# lifeline

A story-driven English speaking game for Turkish learners, with a hidden curriculum.

You build your own life (city, job, home, interests), then live it chapter by chapter, talking to characters in English. Behind the scenes every message is analysed: which language patterns you used, which mistakes you made. The story is written to make you use the patterns you are weak at, and characters correct you implicitly, the way people do in real conversations.

**Status:** demo MVP (B1, 5 chapters, 14 patterns), live on Vercel behind an access code. Walkthrough and numbers: [docs/demo.md](docs/demo.md).

## How it works

```
browser (next.js) ──/api──▶ fastapi ──▶ llm gateway ──▶ claude | ollama | fake
                              │            ├─ character reply   ┐ in parallel
                              │            └─ sentence analysis ┘
                              ▼
                     supabase postgres: profiles · chapters · scenes · messages
                                        message_analyses · pattern_mastery
```

- **Dressing:** each chapter is a life-independent skeleton (target patterns, beats, one choice point). The llm dresses it for the learner's own life as a structured output.
- **Scene engine:** a small pure state machine moves through beats, forces the choice before the ending and always ends within a turn limit.
- **Analysis:** every learner message gets a structured analysis (patterns used, correct or not, error types common for Turkish speakers). It runs in parallel with the character's reply, so it never adds latency.
- **Pattern map:** per-pattern mastery with a Laplace-smoothed score.
- **Hidden curriculum:** the next chapter is recommended by the learner's weakest patterns, and the character is told to create chances to use them.
- **Characters:** versioned prompts in `app/ai/prompts/` (`character_v2` keeps the roles straight: the learner's choices and profile are never taken over by the character).
- **Cost awareness:** every llm call's tokens and USD cost are stored per message. Everything runs on the cheapest model by default, and a hard budget cap stops paid calls (a local ledger in dev, the `messages` table in prod).
- **Evals:** a labelled golden set measures the analyser (pattern recall, correct/incorrect accuracy, error-type recall); Haiku reaches 89.5% / 100% / 90.9%. A second eval plays every choice of every chapter and has an llm judge check the character's reply (reacts to the choice, no role swap, no borrowing the learner's life); the judge agrees with hand labels on 89–90 of 90 replies.

## Stack

FastAPI · SQLAlchemy 2 (async) · Alembic · Supabase Postgres · Anthropic Claude · Next.js · Tailwind · pytest · ruff · GitHub Actions · Vercel

## Run it

```bash
cp .env.example .env              # fill in supabase values
uv sync
uv run alembic upgrade head
uv run python -m app.scripts.seed # 14 patterns, 5 chapters
uv run fastapi dev                # http://127.0.0.1:8000/docs

cd frontend && npm install && npm run dev   # http://localhost:3000
```

Pick the llm with `LLM_PROVIDER` in `.env`:

| value | needs | use it for |
|---|---|---|
| `fake` | nothing | offline runs: canned replies and a regex analyser |
| `ollama` | a local [ollama](https://ollama.com) with `llama3` | free dev runs |
| `anthropic` | `ANTHROPIC_API_KEY` | the real game; capped by `LLM_BUDGET_USD` |

```bash
uv run pytest                                  # tests (no db, no llm)
uv run python -m evals.run_evals --limit 5     # analyser eval
uv run python -m evals.run_choice_evals --reps 1 # character choice eval (~$0.01)
uv run python -m app.scripts.llm_smoke         # first real llm call
uv run python -m app.scripts.verify_demo --yes # full real-llm demo check, one report
```

## Deploy

Two Vercel projects deploy automatically from `main`: `lifeline-api` (repo root, FastAPI) and `lifeline-web` (`frontend/`). Every API route except `/` and `/health` needs the `x-access-code` header, set from `DEMO_ACCESS_CODE`.
